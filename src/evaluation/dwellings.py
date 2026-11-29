"""Exploratory dwelling analysis. Run from the primary data workspace."""
from dataclasses import replace
import argparse
from pathlib import Path
from zipfile import ZipFile
import json
import sqlite3

import numpy as np
import pandas as pd
import yaml

from evaluation.final_test_metrics import forecast_ensembles
from evaluation.protocol import maturity_groups
from features.sealed_panel import load_prefix
from models.final_test_runtime import PANEL, ROOT, calendar, sha
from evaluation.reproduce_final import authorize

SCOPE = 'Exploratory, defined after the test results'
ARCHIVE = Path('data/raw/2021_GCP_POA_for_AUS_short-header.zip')
MEMBER = '2021 Census GCP Postal Areas for AUS/2021Census_G36_AUST_POA.csv'
BOUNDARIES = Path('data/interim/ASGS_Ed3_Non_ABS_Structures_GDA2020_updated_2025.gpkg')
ORIGIN = '2024-09'
QUANTITIES = ['private_dwellings', 'land_km2', 'dwellings_per_km2', 'installations_per_100_dwellings']
GROUPS = ['low', 'medium', 'high']
MODELS = ['gradient_boosting_own', 'gradient_boosting_neighbours']


def area_values(panel):
    with ZipFile(ARCHIVE) as archive, archive.open(MEMBER) as handle:
        dwellings = pd.read_csv(handle, usecols=['POA_CODE_2021', 'Total_PDs_Dwellings'],
                                dtype={'POA_CODE_2021': str}, na_values=['..'])
    dwellings.columns = ['postcode', 'private_dwellings']
    dwellings = dwellings.loc[dwellings.postcode.str.fullmatch(r'POA\d{4}', na=False)].copy()
    dwellings['postcode'] = dwellings.postcode.str.removeprefix('POA')
    with sqlite3.connect(BOUNDARIES.resolve().as_uri() + '?mode=ro', uri=True) as db:
        land = pd.read_sql_query('SELECT POA_CODE_2021 AS postcode, AREA_ALBERS_SQKM AS land_km2 '
                                 'FROM POA_2021_AUST_GDA2020', db)
    at_origin = panel.index(ORIGIN)
    totals = panel.targets[panel.observed, panel.index('2001-04'):at_origin + 1].sum(axis=1, dtype=float)
    codes = panel.codes[panel.observed]
    data = pd.DataFrame({'postcode': panel.codes})
    data.loc[panel.observed, 'maturity'] = np.asarray(GROUPS)[maturity_groups(totals, codes)]
    data.loc[panel.observed, 'installations'] = totals
    data = data.merge(dwellings, on='postcode', how='left', validate='one_to_one')
    data = data.merge(land, on='postcode', how='left', validate='one_to_one')
    data['dwellings_per_km2'] = data.private_dwellings / data.land_km2.where(data.land_km2.gt(0))
    data['installations_per_100_dwellings'] = 100 * data.installations / data.private_dwellings.where(data.private_dwellings.gt(0))
    return data


def mae_rows(errors, selected):
    if not selected.any():
        raise ValueError('Density split has an empty group')
    by_horizon = np.abs(errors[:, selected]).mean(axis=(0, 1))
    total = np.abs(errors[:, selected].sum(axis=2)).mean()
    return np.r_[by_horizon, total]


def boosting_gains(data, panel, permit, locked):
    seeds = permit.spec['seeds']
    paths = {model: {seed: ROOT/model/f'predictions_seed{seed}.npz' for seed in seeds} for model in MODELS}
    missing = [str(path) for runs in paths.values() for path in runs.values() if not path.is_file()]
    if missing:
        return None, 'Saved test forecasts missing for ' + ', '.join(missing)
    rows = calendar(permit.spec['first_origin'], permit.spec['last_origin'])
    codes = panel.codes[panel.observed]
    hashes = {key.replace('\\', '/'): value for key, value in locked['forecast_sha256'].items()}
    forecasts = {}
    for model, runs in paths.items():
        forecasts[model] = {}
        for seed, path in runs.items():
            if sha(path) != hashes[path.as_posix()]:
                raise ValueError(f'Forecast hash differs from saved evaluation for {path}')
            with np.load(path, allow_pickle=False) as saved:
                np.testing.assert_array_equal(saved['origins'], rows.origin)
                np.testing.assert_array_equal(saved['codes'], codes)
                forecasts[model][seed] = saved['prediction']
    point = forecast_ensembles(forecasts, seeds)
    truth = np.stack([panel.targets[panel.observed, panel.index(o)+1:panel.index(o)+13]
                      for o in rows.origin])
    density = data.set_index('postcode').reindex(codes).query("maturity == 'low'").dwellings_per_km2.dropna()
    median = density.median()
    results = []
    for label, part in [('At or below median', density[density.le(median)]),
                        ('Above median', density[density.gt(median)])]:
        selected = np.isin(codes, part.index)
        own, neighbour = [mae_rows(point[model] - truth, selected) for model in MODELS]
        results.append(pd.DataFrame({'density_group': label, 'areas': len(part), 'origins': len(rows),
                                     'median_dwellings_per_km2': median, 'outcome': [*range(1, 13), 'total_12'],
                                     'own_mae': own, 'neighbour_mae': neighbour, 'mae_gain': own - neighbour,
                                     'mae_gain_percent': 100 * (own - neighbour) / own}))
    return pd.concat(results, ignore_index=True), (
        f'All six saved forecasts verified against the final evaluation, covering {len(rows)} origins '
        f'and {len(codes):,} observed areas. Median split at {median:.6f} dwellings/km². '
        f'{len(density)} low-maturity areas have defined density. The median goes in the lower group. '
        'Positive gain favours neighbour lags. Monthly units are systems per area per month. '
        'Total units are systems per area per 12-month window. The total takes the absolute error after summing months.')


def scatter_figure(plotted, legend_title='Maturity'):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    pairs = QUANTITIES[2:]
    colours = yaml.safe_load(Path('configs/style.yaml').read_text(encoding='utf-8'))['data']
    fig, ax = plt.subplots(figsize=(7, 4.7), layout='constrained')
    fig.get_layout_engine().set(rect=(0, .04, 1, .96))
    for group in GROUPS:
        points = plotted.loc[plotted.maturity.eq(group)]
        ax.scatter(points[pairs[0]], points[pairs[1]], c=colours[f'{group}_maturity'],
                   label=group.capitalize(), s=10, alpha=.55, linewidths=0)
    ax.set(xscale='log', yscale='log', xlabel='Private dwellings per km²',
           ylabel='Cumulative installations per 100 private dwellings')
    ax.legend(title=legend_title, frameon=False)
    fig.text(.5, .005, SCOPE, ha='center', fontsize=8, in_layout=False)
    return fig


def run(branch=Path('.')):
    out = branch / 'reports/figures/paper'
    out.mkdir(parents=True, exist_ok=True)
    report = branch / 'reports/experiments/dwellings_exploratory_v2.md'
    report.parent.mkdir(parents=True, exist_ok=True)
    names = ['areas', 'quartiles', 'spearman', 'boosting_gains', 'scatter']
    paths = {name: out/f'dwellings_exploratory_{name}_v2.csv' for name in names}
    scatter = paths['scatter']
    if any(path.exists() for path in [*paths.values(), report, scatter.with_suffix('.png'), scatter.with_suffix('.pdf')]):
        raise FileExistsError('Dwelling analysis v2 outputs already exist')
    permit = authorize(check_host=False)
    locked = json.loads((ROOT/'evaluation/complete.json').read_text())
    if locked['signature'] != permit.signature:
        raise ValueError('Final evaluation signature differs from the tagged protocol')
    last = permit.spec['last_target']
    panel = load_prefix(PANEL, last, replace(permit, max_month=last))
    data = area_values(panel)
    if len(data) != 2641 or data.land_km2.isna().any():
        raise ValueError('Unexpected study-area coverage')
    gains, forecast_note = boosting_gains(data, panel, permit, locked)
    pairs = QUANTITIES[2:]
    quartiles = []
    correlations = []
    for group in ['all', *GROUPS]:
        part = data if group == 'all' else data.loc[data.maturity.eq(group)]
        complete = part[pairs].dropna()
        correlations.append({'maturity': group, 'n': len(complete),
                             'spearman_rho': complete.corr(method='spearman').iloc[0, 1]})
        if group != 'all':
            for variable in QUANTITIES:
                values = part[variable]
                q1, median, q3 = values.quantile([.25, .5, .75])
                quartiles.append(dict(maturity=group, variable=variable, n=values.count(),
                                      q1=q1, median=median, q3=q3))
    summaries = pd.DataFrame(quartiles)
    ranks = pd.DataFrame(correlations)
    plotted = data.loc[data.maturity.notna() & data[pairs].gt(0).all(axis=1),
                       ['postcode', 'maturity', *pairs]]
    unmatched = data.loc[data.private_dwellings.isna(), 'postcode'].tolist()
    exclusions = data.loc[~data.postcode.isin(plotted.postcode), ['postcode']].copy()
    reasons = [
        (data.private_dwellings.isna(), 'No Census dwelling match'),
        (data.private_dwellings.eq(0), 'Zero Census private dwellings'),
        (data.land_km2.le(0), 'Nonpositive land area'),
        (data.maturity.isna(), 'No CER records or maturity group'),
        (data.installations.eq(0), 'Zero installations excluded from log scatter only'),
    ]
    for condition, reason in reasons:
        exclusions.loc[data.index[condition].intersection(exclusions.index), reason] = True
    audit = branch/'reports/audit/dwellings_exploratory_exclusions_v2.csv'
    audit.parent.mkdir(parents=True, exist_ok=True)
    if audit.exists():
        raise FileExistsError(audit)
    tables = {'areas': data, 'quartiles': summaries, 'spearman': ranks, 'scatter': plotted}
    if gains is not None:
        tables['boosting_gains'] = gains
    from evaluation.rendering import enabled
    links = f'[CSV]({scatter.name})'
    if enabled():
        import matplotlib.pyplot as plt
        fig = scatter_figure(plotted)
        for suffix in ['.png', '.pdf']:
            fig.savefig(scatter.with_suffix(suffix), dpi=250)
            links += f' / [{suffix[1:].upper()}]({scatter.with_suffix(suffix).name})'
        plt.close(fig)
    for path, table in [(paths[name], table) for name, table in tables.items()] + [(audit, exclusions)]:
        table.assign(scope=SCOPE).to_csv(path, index=False)
    index = out/'index.md'
    with index.open('a', encoding='utf-8') as handle:
        handle.write(f'\n- **Dwelling density and installations · {SCOPE}.** '
                     f'September 2024 maturity groups. Both axes use log scales. {links}. '
                     '[Methods and results](../../experiments/dwellings_exploratory_v2.md).\n')
    url = 'https://www.abs.gov.au/census/find-census-data/datapacks/download/2021_GCP_POA_for_AUS_short-header.zip'
    note = (
        f'# Dwelling analysis\n\n**{SCOPE}.**\n\n'
        f'ABS 2021 Census General Community Profile, Postal Areas, downloaded 26 November 2026. '
        f'[National DataPack]({url}). Table G36, Dwelling Structure. Member `{MEMBER}`, '
        'column `Total_PDs_Dwellings` (occupied and unoccupied private dwellings). '
        'Land area is `AREA_ALBERS_SQKM` from the ASGS Edition 3 `POA_2021_AUST_GDA2020` layer.\n\n'
        f'Matched {len(data)-len(unmatched):,} of {len(data):,}. Unmatched codes: {", ".join(unmatched) or "none"}. '
        f'{data.maturity.isna().sum()} areas lack a CER maturity group. '
        f'{data.private_dwellings.eq(0).sum()} areas have zero private dwellings. '
        f'The scatter contains {len(plotted):,} positive pairs. Spearman uses all defined pairs, including zeros. '
        'Maturity uses September 2024 origin terciles of cumulative installations, with Postal Area code breaking ties. '
        'Installations cover April 2001 through September 2024 inclusive and include upgrades and off-grid systems. '
        'Installations per 100 dwellings can exceed 100 and do not measure the share of homes with installations.\n\n'
        f'## Quartiles\n\n```text\n{summaries.to_string(index=False)}\n```\n\n'
        f'## Spearman correlations\n\n```text\n{ranks.to_string(index=False)}\n```\n\n'
        f'## Boosting comparison\n\n{forecast_note}\n\n')
    if gains is not None:
        note += f'```text\n{gains.to_string(index=False)}\n```\n'
    note += '\nGenerated by `src/evaluation/dwellings.py`. See the [figure index](../figures/paper/index.md).\n'
    report.write_text(note, encoding='utf-8')
    print(note)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--output-root', type=Path, default=Path('.'))
    run(parser.parse_args().output_root)
