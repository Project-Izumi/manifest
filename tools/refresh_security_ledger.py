#!/usr/bin/env python3
"""Collect successful source integrations without upgrading validation claims."""
import json
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workspace', type=Path, default=Path.cwd())
args = parser.parse_args()
root = args.workspace.resolve()
path = root / 'records/security-integration.json'
ledger = json.loads(path.read_text())
comparisons = [json.loads(f.read_text()) for f in sorted((root / 'records').glob('*-upstream-merge.json'))]
complete = {d['checkout'] for d in comparisons if d['status'] == 'source-integrated'}
patches = {(p['repository'], p['upstream_commit']): p
           for p in ledger['integrated_patches']}
for d in comparisons:
    if d['status'] != 'source-integrated':
        continue
    for entry in d['imported_commits']:
        sha, description = entry.split(' ', 1)
        key = (d['checkout'], sha)
        # A later update must not erase earlier patches or their original
        # integration/validation evidence.
        if key in patches:
            continue
        patches[key] = dict(
            repository=d['checkout'], baseline=d['baseline'],
            upstream_repository=d['upstream_repository'], upstream_commit=sha,
            izumi_commit=d['izumi_revision'], description=description,
            validation=d['validation'], integration=d.get('conflict_resolution',
                d.get('integration', 'Merge preserving customizations; range includes non-security maintenance commits')))
ledger['integrated_patches'] = list(patches.values())
history = {(d['checkout'], d['baseline'], d['upstream_revision']): d
           for d in ledger.get('comparisons', [])}
history.update({(d['checkout'], d['baseline'], d['upstream_revision']): d
                for d in comparisons})
ledger['comparisons'] = list(history.values())
path.write_text(json.dumps(ledger, indent=2) + '\n')
manifest_ledger = root / 'sources/izumi-manifest/docs/security/security-integration.json'
if manifest_ledger.parent.is_dir():
    manifest_ledger.write_text(path.read_text())
print(f'{len(complete)} recorded repository comparisons completed; validation remains as recorded')
