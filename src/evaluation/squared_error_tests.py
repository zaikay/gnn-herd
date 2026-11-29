"""Exploratory squared-error DM tests on the Task 10 comparison roster."""
from dataclasses import replace
import argparse
import os
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evaluation.final_test import context
from evaluation.final_test_metrics import hac_interval
from evaluation.gate_c_metrics import evaluate
from evaluation.test_exploratory_hybrids import PERIODS
from evaluation.test_exploratory_offsets import confirmatory_hashes, forecasts, verified_calendar
from evaluation.v7_chain_evidence import candidate_test
from features.sealed_panel import load_prefix
from models.final_test_runtime import PANEL, ROOT, sha
from evaluation.reproduce_final import authorize

FINAL = ROOT / 'evaluation'
OUT = Path('data/explore/t03/test_exploratory')
ROSTER = OUT / 'exploratory_t10_main_dm.csv'
HALF_SCORES = OUT / 'exploratory_t04_robustness_scores.csv'
RESULT = OUT / 'exploratory_t16_squared_error_dm.csv'
REPORT = Path('reports/experiments/squared_error_tests.md')
SCOPE = 'Exploratory, defined after the test results'
KEYS = ['period', 'candidate', 'reference', 'group', 'outcome']
GROUPS = ['low', 'medium', 'high']
CANDIDATES = ['combination', 'B2_real']
BASELINES = ['gradient_boosting_own', 'gradient_boosting_neighbours']


def read(path):
    return pd.read_csv(path, dtype={'outcome': str}, float_precision='round_trip')


def rmse_gain(reference_mse, difference):
    """Convert reference-minus-candidate MSE differences into RMSE gains."""
    return 100 * (1 - np.sqrt(np.maximum(0, (reference_mse - difference) / reference_mse)))


def comparison(candidate, reference, h, confidence):
    difference = reference - candidate
    mse = reference.mean()
    statistic, p, lo, hi = [np.nan] * 4
    status = 'undefined: DM_h must be below origins'
    if h < len(candidate):
        test = candidate_test(reference, candidate, h)
        _, lo, hi = hac_interval(difference, h, confidence)
        statistic, p, status = test['dm_statistic'], test['p_two_sided'], test['status']
    gain, gain_lo, gain_hi = rmse_gain(mse, np.array([difference.mean(), lo, hi]))
    return dict(candidate_mse=candidate.mean(), reference_mse=mse, mean_MSE_gain=difference.mean(),
                mse_gain_lower95=lo, mse_gain_upper95=hi, gain_percent=gain,
                gain_lower95_percent=gain_lo, gain_upper95_percent=gain_hi, p_two_sided=p,
                p_below_0_05=p < .05 if np.isfinite(p) else pd.NA, dm_statistic=statistic, status=status,
                gain_bound_truncated_to_100=bool(np.isfinite(hi) and hi > mse))


def assemble(roster, origin, scores, confidence):
    period_bounds = {period: (start, end) for period, start, end in PERIODS}
    saved = scores.set_index(['period', 'group', 'outcome', 'model'], verify_integrity=True).rmse
    rows = []
    for key, part in roster.groupby(['period', 'group', 'outcome'], sort=False):
        period, group, outcome = key
        start, end = period_bounds[period]
        cells = origin.loc[origin.group.eq(group) & origin.outcome.eq(outcome) & origin.origin.between(start, end)]
        wide = cells.pivot(index='origin', columns='model', values='mse').sort_index()
        expected = pd.period_range(start, end, freq='M').astype(str).tolist()
        if wide.index.tolist() != expected or not np.isfinite(wide.to_numpy()).all():
            raise ValueError(f'Invalid origin series for {key}')
        h = 12 if outcome == 'total_12' else int(outcome)
        for cell in part.itertuples(index=False):
            if cell.origins != len(wide) or cell.DM_h != h:
                raise ValueError(f'Origin count or horizon disagrees with Task 10 for {key}')
            calculated = comparison(wide[cell.candidate].to_numpy(), wide[cell.reference].to_numpy(), h, confidence)
            a, b = saved.loc[(*key, cell.candidate)], saved.loc[(*key, cell.reference)]
            saved_gain = 100 * (1 - a / b)
            rows.append(dict(scope=SCOPE, **{k: getattr(cell, k) for k in KEYS}, origins=len(wide), DM_h=h,
                             HAC_max_lag=h-1, **calculated, saved_gain_percent=saved_gain,
                             absolute_check_difference_pp=abs(calculated['gain_percent'] - saved_gain)))
    result = pd.DataFrame(rows).set_index(KEYS, verify_integrity=True)
    return result.loc[pd.MultiIndex.from_frame(roster[KEYS])].reset_index()


def write_report(result, forecast_hashes, locked_hashes, output=RESULT, report_path=REPORT):
    full = result.query("period == 'full_test' and candidate in @CANDIDATES and reference in @BASELINES")
    columns = ['candidate', 'reference', 'outcome', 'gain_percent', 'gain_lower95_percent',
               'gain_upper95_percent', 'p_two_sided']
    detail = full.loc[full.group.eq('all'), columns]
    groups = full.loc[full.group.isin(GROUPS) & full.outcome.ne('total_12')]
    counts = (groups.groupby(['candidate', 'reference', 'group']).p_below_0_05.sum()
              .unstack().reindex(columns=GROUPS))
    count_table = '\n'.join(line.rstrip() for line in counts.to_string().splitlines())
    max_row = result.loc[result.absolute_check_difference_pp.idxmax()]
    total = detail.query("candidate == 'combination' and reference == 'gradient_boosting_own' and outcome == 'total_12'").iloc[0]
    report = (
        f'# Squared-error Diebold–Mariano tests\n\n**{SCOPE}.**\n\n'
        'RMSE is reported alongside MAE in this exploratory comparison. The roster matches Task 10. '
        'The full test has 24 origins. The two Task 10 half-periods each have 12. Per origin, losses are '
        'means over observed Postal Areas in the same origin-specific groups. The three seed forecasts '
        'were averaged before scoring. The hybrid uses frozen weights. For the 12-month total, the signed '
        'error of the summed forecast is squared.\n\n'
        'The differential is reference minus candidate squared loss. Positive gains favour the candidate. '
        'Bartlett HAC uses lags 0 through h−1, with h equal to the monthly horizon and h=12 for the total. '
        'The Harvey–Leybourne–Newbold correction uses a Student t reference with n−1 degrees of freedom. '
        'The p values are two-sided and unadjusted. Intervals are pointwise 95%. Half-period inference is '
        'undefined for h=12 and the total because h equals the number of origins.\n\n'
        'The RMSE gain is 100 × [1 − sqrt((reference MSE − differential) / reference MSE)]. '
        'The reference MSE is held fixed when transforming the interval. '
        f'{result.gain_bound_truncated_to_100.sum()} upper bounds reached the feasible 100% limit.\n\n'
        f'All {len(result):,} gains matched the saved RMSE scores. The maximum absolute difference was '
        f'{max_row.absolute_check_difference_pp:.6g} percentage points '
        f'({max_row.period}, {max_row.group}, {max_row.candidate} versus {max_row.reference}, '
        f'{max_row.outcome}). The all-area hybrid 12-month total gain over own-lag boosting was '
        f'{total.gain_percent:.2f}%. All {len(locked_hashes)} locked evaluation artifacts and '
        f'{len(forecast_hashes)} saved forecast archives matched before and after. No models were refitted.\n\n'
        f'## Full test, all areas\n\n```text\n{detail.to_string(index=False, float_format=lambda x: f"{x:.6g}")}\n```\n\n'
        f'## Monthly horizons with p < 0.05, by group\n\n```text\n{count_table}\n```\n\n'
        f'[Full comparison CSV]({Path(os.path.relpath(output, report_path.parent)).as_posix()}). '
        'Generator `evaluation.squared_error_tests`.\n')
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding='utf-8')


def run(output=RESULT, report_path=REPORT):
    for path in [output, report_path]:
        if path.exists():
            raise FileExistsError(path)
    permit = authorize(check_host=False)
    locked = json.loads((FINAL / 'complete.json').read_text())
    if locked['signature'] != permit.signature:
        raise ValueError('Final evaluation signature mismatch')
    before = confirmatory_hashes(locked)
    calendar = verified_calendar(permit.spec)
    cutoff = permit.spec['last_target']
    panel = load_prefix(PANEL, cutoff, replace(permit, max_month=cutoff))
    ctx = context(panel, calendar, permit.cfg)
    point, forecast_hashes = forecasts(permit, locked, ctx)
    origin = evaluate({name: {'ensemble': pred} for name, pred in point.items()},
                      ctx, seeds=('ensemble',))['origin']
    roster = read(ROSTER)
    if len(roster) != 1404 or roster.duplicated(KEYS).any():
        raise ValueError('Unexpected Task 10 comparison roster')
    scores = pd.concat([read(FINAL/'ensemble_scores.csv').assign(period='full_test'),
                        read(HALF_SCORES).query("period != 'full_test'")], ignore_index=True)
    result = assemble(roster, origin, scores, permit.spec['interval_confidence'])
    np.testing.assert_allclose(result.gain_percent, result.saved_gain_percent, rtol=0, atol=1e-10)
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False)
    if confirmatory_hashes(locked) != before or any(sha(path) != digest for path, digest in forecast_hashes.items()):
        raise ValueError('Locked artifacts changed')
    write_report(result, forecast_hashes, before, output, report_path)
    print(f'{len(result)} rows. Maximum gain difference {result.absolute_check_difference_pp.max():.6g} pp.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--output', type=Path, default=RESULT)
    parser.add_argument('--report', type=Path, default=REPORT)
    args = parser.parse_args()
    run(args.output, args.report)
