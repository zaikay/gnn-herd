"""Recreate the Section 4.2 Postal Area size percentiles."""
import argparse
import csv
from pathlib import Path

import numpy as np

from evaluation.reproduce_final import authorize
from features.sealed_panel import load_prefix
from models.final_test_runtime import PANEL

OUTPUT = Path('reports/figures/paper/area_size_percentiles.csv')
LEVELS = (10, 25, 50, 75, 90)


def area_means(panel, start, end):
    counts = panel.targets[panel.observed, panel.index(start):panel.index(end) + 1]
    if counts.shape != (2634, 165) or not np.isfinite(counts).all():
        raise ValueError('Expected 2,634 complete observed Postal Areas across 165 months')
    return counts.mean(axis=1, dtype=np.float64), counts.shape[1]


def write(output):
    permit = authorize(check_host=False)
    start, end = permit.spec['training_first_target'], permit.spec['last_origin']
    means, months = area_means(load_prefix(PANEL, end, permit), start, end)
    values = np.percentile(means, LEVELS, method='linear')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['percentile', 'systems_per_area_per_month', 'areas', 'first_month', 'last_month',
                         'months', 'percentile_method', 'source'])
        writer.writerows((level, value, len(means), start, end, months, 'linear', PANEL.as_posix())
                         for level, value in zip(LEVELS, values))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    write(parser.parse_args().output)
