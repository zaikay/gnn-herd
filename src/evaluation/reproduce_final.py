"""Run the frozen v7 numerical workflow without private rendering sources."""
import argparse
from dataclasses import replace
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess
import sys
from unittest.mock import patch

import numpy as np
import pandas as pd
import yaml

from models import final_test_runtime as frozen

TABLES = (
    *(f'{kind}_{name}{".csv.gz" if name in ("origin", "areas") else ".csv"}'
      for kind in ('individual', 'ensemble') for name in ('scores', 'seed', 'origin', 'areas')),
    'chains.csv', 'intervals.csv', 'target_periods.csv', 'target_coverage.csv', 'target_period_cells.csv',
)


def authorize(check_host=False):
    """Reconstruct the v7 signature from the tagged numerical inputs."""
    tagged_hashes = {}
    for name in (str(frozen.SPEC), str(frozen.NOTE), str(frozen.INVENTORY), *frozen.CODE):
        path = Path(name)
        tagged = subprocess.run(['git', 'show', f'{frozen.TAG}:{path.as_posix()}'],
                                capture_output=True, check=True).stdout.replace(b'\r\n', b'\n')
        if path.read_bytes().replace(b'\r\n', b'\n') != tagged:
            raise RuntimeError(f'Working file differs from {frozen.TAG}: {path}')
        tagged_hashes[name] = hashlib.sha256(tagged).hexdigest()
    spec = json.loads(frozen.SPEC.read_text())
    frozen.validate_spec(spec)
    if 'Status: FINAL' not in frozen.NOTE.read_text(encoding='utf-8'):
        raise RuntimeError('The tagged protocol is not marked FINAL')
    inventory = json.loads(frozen.INVENTORY.read_text())
    if check_host:
        hardware = inventory['hardware']
        if (platform.system(), platform.node(), platform.platform()) != ('Windows', hardware['computer'], hardware['os']):
            raise RuntimeError('Final fits/evaluation require the approved original Windows laptop')
        if platform.python_version() != inventory['python']:
            raise RuntimeError('Python inventory differs')
        for name, pinned in inventory['packages'].items():
            if version(name) != pinned:
                raise RuntimeError(f'Software inventory differs: {name}')
    panel_hash = frozen.sha(frozen.PANEL)
    panel_manifest = json.loads(frozen.PANEL.with_name('t02_panel_manifest.json').read_text())
    if panel_hash != panel_manifest['panel_sha256'] or panel_hash != inventory['panel_sha256']:
        raise RuntimeError('Frozen panel bytes changed')
    graphs = inventory['shuffled_graph_sha256']
    for name, expected in graphs.items():
        if frozen.sha(Path(name.replace('\\', '/'))) != expected:
            raise RuntimeError(f'Frozen shuffled graph changed: {name}')
    # Retain the tagged private-renderer digests as signature metadata. No renderer is executed.
    manifest = dict(tag=frozen.TAG, tagged_file_sha256=tagged_hashes, panel_sha256=panel_hash,
                    graphs=graphs, inventory=inventory, spec=spec)
    signature = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    cfg = yaml.safe_load(Path('configs/experiments.yaml').read_text())
    return frozen.Permit(spec, cfg, signature, manifest)


def numerical_frames(bundle):
    for name in TABLES:
        stem = name.split('.')[0]
        kind, _, part = stem.partition('_')
        yield name, bundle[kind][part] if kind in ('individual', 'ensemble') else bundle[stem]


def write_outputs(bundle, ctx, spec, root, scope):
    if scope != 'final_test':
        raise ValueError('Unexpected scope for the numerical v7 workflow')
    paths = []
    for name, frame in numerical_frames(bundle):
        path = root / name
        frame.to_csv(path, index=False)
        paths.append(path)
    report = root / 'numerical_report.md'
    report.write_text('# Protocol v7 final test numerical outputs\n\n'
                      'The CSV files were computed using the frozen v7 evaluation.\n\n'
                      + '\n'.join(f'- [{path.name}]({path.name})' for path in paths) + '\n', encoding='utf-8')
    return [*paths, report], report


def verify_saved(permit):
    from evaluation.final_test import context
    from evaluation.final_test_metrics import analyse
    from features.sealed_panel import load_prefix
    from threadpoolctl import threadpool_limits

    root = frozen.ROOT / 'evaluation'
    saved = json.loads((root / 'complete.json').read_text())
    if saved['signature'] != permit.signature:
        raise ValueError('Final evaluation signature mismatch')
    spec = permit.spec
    calendar = frozen.calendar(spec['first_origin'], spec['last_origin'])
    forecast_hashes = {name.replace('\\', '/'): digest for name, digest in saved['forecast_sha256'].items()}
    with np.load(frozen.PANEL, allow_pickle=False) as metadata:
        codes = metadata['codes'][metadata['observed']]
    runs = {}
    for model in frozen.all_models(spec):
        runs[model] = {}
        for seed in spec['seeds']:
            path = frozen.ROOT / model / f'predictions_seed{seed}.npz'
            if frozen.sha(path) != forecast_hashes[path.as_posix()]:
                raise ValueError(f'Forecast hash changed: {path}')
            with np.load(path, allow_pickle=False) as archive:
                np.testing.assert_array_equal(archive['codes'], codes)
                np.testing.assert_array_equal(archive['origins'], calendar.origin)
                runs[model][seed] = archive['prediction']
    with threadpool_limits(limits=1):
        panel = load_prefix(frozen.PANEL, spec['last_target'], replace(permit, max_month=spec['last_target']))
        bundle, _ = analyse(runs, context(panel, calendar, permit.cfg), spec)
    from io import StringIO
    for name, frame in numerical_frames(bundle):
        # Compare decompressed CSV contents, independent of gzip container timestamps.
        expected = pd.read_csv(root / name, float_precision='round_trip')
        actual = pd.read_csv(StringIO(frame.to_csv(index=False)), float_precision='round_trip')
        pd.testing.assert_frame_equal(actual, expected, check_exact=True)
        print(f'{name}: {len(actual):,} rows match exactly')


def main():
    parser = argparse.ArgumentParser(__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--fit', choices=('boosting', 'real', 'shuffled', 'no_graph', 'without_base'),
                       help='Use boosting or one GNN condition with the frozen fitting command')
    modes.add_argument('--evaluate', action='store_true')
    modes.add_argument('--verify', action='store_true', help='Compare recomputed tables to saved CSVs on CPU')
    args = parser.parse_args()
    if args.fit:
        from models import final_test
        condition = args.fit
        cli = ['--boosting'] if condition == 'boosting' else ['--condition', condition]
        with patch.object(final_test, 'authorize', lambda: authorize(check_host=True)), \
                patch.object(sys, 'argv', [sys.argv[0], *cli]):
            final_test.main()
    elif args.evaluate:
        from evaluation import final_test, final_test_report
        with patch.object(final_test_report, 'write_outputs', write_outputs):
            final_test.run(authorize(check_host=True))
    else:
        verify_saved(authorize())


if __name__ == '__main__':
    main()
