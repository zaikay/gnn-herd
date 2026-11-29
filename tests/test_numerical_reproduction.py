from pathlib import Path

import numpy as np
import pandas as pd

from evaluation import national_monthly
from evaluation.reproduce_final import TABLES, write_outputs


def test_national_totals_include_unmatched_cer_postcodes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('data/interim').mkdir(parents=True)
    Path('reports/audit').mkdir(parents=True)
    Path('data/interim/cer_panel.csv').write_text(
        'postcode,month,count\n0800,2025-09,2\n0800,2025-10,3\n0801,2025-09,7\n')
    Path('reports/audit/graph_nodes.csv').write_text('postcode\n0800\n0802\n')
    monkeypatch.setattr(national_monthly, 'config', lambda: {
        'data': {'start': '2025-09', 'last_month': '2025-10', 'evaluation_cutoff': '2025-09'}})

    result = national_monthly.totals()

    np.testing.assert_array_equal(result.national_all_cer_systems, [9, 3])
    np.testing.assert_array_equal(result.matched_panel_systems, [2, 3])
    np.testing.assert_array_equal(result.evaluation_targets_allowed, [True, False])


def test_final_writer_lists_all_frozen_numerical_tables(tmp_path):
    frame = pd.DataFrame({'value': [1]})
    bundle = {
        kind: {name: frame for name in ('scores', 'seed', 'origin', 'areas')}
        for kind in ('individual', 'ensemble')
    }
    bundle.update({filename[:-4]: frame for filename in TABLES[8:]})

    files, report = write_outputs(bundle, None, None, tmp_path, 'final_test')

    assert tuple(path.name for path in files[:-1]) == TABLES
    assert all(path.exists() for path in files)
    assert '[chains.csv](chains.csv)' in report.read_text()
