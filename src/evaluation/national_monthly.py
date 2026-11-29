"""National CER totals and matched Postal Area totals without rendering."""
from pathlib import Path

import pandas as pd

from evaluation.protocol import config

OUTPUT = Path('data/explore/t02/national_monthly.csv')


def totals():
    cfg = config()['data']
    counts = pd.read_csv('data/interim/cer_panel.csv', dtype={'postcode': str, 'month': str})
    nodes = pd.read_csv('reports/audit/graph_nodes.csv', dtype={'postcode': str})
    months = pd.period_range(cfg['start'], cfg['last_month'], freq='M').astype(str)
    national = counts.groupby('month')['count'].sum().reindex(months)
    matched = counts.loc[counts.postcode.isin(nodes.postcode)].groupby('month')['count'].sum().reindex(months)
    if national.isna().any() or matched.isna().any():
        raise ValueError('Incomplete monthly totals')
    return pd.DataFrame({
        'month': months,
        'national_all_cer_systems': national.to_numpy(dtype=float),
        'matched_panel_systems': matched.to_numpy(dtype=float),
        'evaluation_targets_allowed': months <= cfg['evaluation_cutoff'],
    })


def write(output=OUTPUT, frame=None):
    if frame is None:
        frame = totals()
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)


if __name__ == '__main__':
    write()
