"""Rendering is an opt-in for experiment commands."""
import os
import hashlib
import subprocess


def enabled():
    return os.environ.get('BE_GNN_RENDER') == '1'


def matches_campaign_manifest(saved, current, presentation_sources):
    """Recognise archived report versions in completed development receipts."""
    if saved == current:
        return True
    expected = dict(current, sources=current['sources'].copy())
    for path in presentation_sources:
        archived = subprocess.run(['git', 'show', f'147fb5e:{path}'],
                                  check=True, capture_output=True).stdout.replace(b'\r\n', b'\n')
        known = {hashlib.sha256(data).hexdigest() for data in (archived, archived.replace(b'\n', b'\r\n'))}
        if saved.get('sources', {}).get(path) in known:
            expected['sources'][path] = saved['sources'][path]
    return saved == expected
