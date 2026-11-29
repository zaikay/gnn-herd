"""Generate manuscript table inputs and descriptive summaries without rendering."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evaluation.area_size_percentiles import area_means
from evaluation.protocol import maturity_groups
from evaluation.reproduce_final import authorize
from evaluation.test_exploratory import FINAL, NEIGH, OWN, OUTCOMES, gains
from evaluation.test_exploratory_offsets import confirmatory_hashes
from features.sealed_panel import load_prefix
from models.final_test_runtime import PANEL

MODELS = (OWN, NEIGH, 'B2_real', 'combination')
METRICS = ['mae', 'rmse', 'mase']


def accuracy_tables(scores, individual):
    selected = scores.loc[scores.group.eq('all') & scores.model.isin(MODELS)]
    table = selected.pivot(index='outcome', columns='model', values=METRICS)
    table = table.loc[list(OUTCOMES), pd.MultiIndex.from_product([METRICS, MODELS])]
    table.columns = [f'{metric}_{model}' for metric, model in table.columns]
    comparisons = gains(scores, ('combination',), (OWN, NEIGH))
    wins = comparisons.groupby(['candidate', 'reference', 'metric', 'group'], as_index=False).agg(
        comparisons=('not_lower', 'size'), lower=('not_lower', lambda flags: (~flags).sum()))
    seed_gains = []
    for seed, part in individual.loc[individual.group.eq('all')].groupby('seed'):
        seed_gains.append(gains(part, ('B2_real',), (OWN, NEIGH)).assign(seed=seed))
    return table.reset_index(), wins, pd.concat(seed_gains, ignore_index=True)


def geographic_tables(panel, spec, validation_origin):
    codes = panel.codes[panel.observed]
    last_origin = spec['last_origin']
    months = [validation_origin, last_origin, spec['last_target']]
    cumulative = np.cumsum(panel.targets[panel.observed], axis=1, dtype=np.float64)
    rows = []
    for month in months:
        counts = cumulative[:, panel.index(month)]
        groups = np.full(len(codes), '', dtype=object)
        if month != spec['last_target']:
            groups = np.asarray(['Low', 'Medium', 'High'])[maturity_groups(counts, codes)]
        rows.append(pd.DataFrame({'postcode': codes, 'month': month, 'group': groups, 'systems': counts}))
    means, _ = area_means(panel, spec['training_first_target'], last_origin)
    sizes = rows[1].assign(mean_monthly_systems=means).groupby('group').mean_monthly_systems.agg(
        areas='size', minimum='min', median='median', maximum='max').reset_index()
    return pd.concat(rows, ignore_index=True), sizes


def run(output):
    permit = authorize()
    locked = json.loads((FINAL / 'complete.json').read_text())
    if locked['signature'] != permit.signature:
        raise ValueError('Final evaluation signature mismatch')
    before = confirmatory_hashes(locked)
    scores, individual = (pd.read_csv(FINAL / name, dtype={'outcome': str})
                          for name in ('ensemble_scores.csv', 'individual_seed.csv'))
    tables = accuracy_tables(scores, individual)
    last = permit.spec['last_target']
    panel = load_prefix(PANEL, last, replace(permit, max_month=last))
    tables += geographic_tables(panel, permit.spec, permit.cfg['splits']['validation']['first_origin'])
    if before != confirmatory_hashes(locked):
        raise ValueError('Locked evaluation changed')
    output.mkdir(parents=True, exist_ok=True)
    names = ('appendix_test_errors', 'hybrid_comparison_counts', 'matched_seed_gains',
             'cumulative_installations_and_groups', 'group_area_sizes')
    for name, data in zip(names, tables):
        data.to_csv(output / f'{name}.csv', index=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--output-root', type=Path, default=Path('data/reproduction/paper_tables'))
    run(parser.parse_args().output_root)
