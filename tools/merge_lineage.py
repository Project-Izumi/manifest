#!/usr/bin/env python3
"""Merge a reviewed Lineage 18.1 source into a clean checkout, recording provenance.

Stops at conflicts; never selects an automatic conflict resolution strategy.
An integration record is not proof of compilation or security completeness.
"""
import argparse
import json
from pathlib import Path
import subprocess
from datetime import datetime, timezone

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('checkout', type=Path)
p.add_argument('upstream_repository')
p.add_argument('--baseline-branch', default='kasumi-v1')
p.add_argument('--baseline-remote', default='kasumi')
p.add_argument('--workspace', type=Path, default=Path.cwd(),
               help='Workspace containing the checkout and records directory')
a = p.parse_args()
root = a.workspace.resolve()
checkout = a.checkout.resolve()
def git(*args, capture=False):
    return subprocess.run(['git', '-C', str(checkout), *args], check=True,
                          text=True, stdout=subprocess.PIPE if capture else None).stdout

if git('status', '--porcelain', capture=True).strip():
    raise SystemExit('Refusing to merge into a dirty checkout')
before = git('rev-parse', 'HEAD', capture=True).strip()
label = str(checkout.relative_to(root)).replace('/', '_')
git('fetch', '--no-tags', '--filter=blob:none', a.upstream_repository,
    'refs/heads/lineage-18.1:refs/remotes/izumi-audit/lineage-18.1')
upstream = git('rev-parse', 'refs/remotes/izumi-audit/lineage-18.1', capture=True).strip()
record = root / 'records' / (label + '-' + upstream[:12] + '-upstream-merge.json')
record.parent.mkdir(parents=True, exist_ok=True)
if git('rev-parse', '--is-shallow-repository', capture=True).strip() == 'true':
    git('fetch', '--no-tags', '--unshallow', a.baseline_remote, a.baseline_branch)
ancestor = git('merge-base', before, upstream, capture=True).strip()
commits = git('log', '--format=%H %s', before + '..' + upstream, capture=True).splitlines()
data = dict(checkout=str(checkout.relative_to(root)), baseline=before,
            upstream_repository=a.upstream_repository, upstream_revision=upstream,
            merge_base=ancestor, imported_commits=commits, status='merge-pending',
            checked_at=datetime.now(timezone.utc).isoformat(),
            validation='Android build and runtime tests pending')
record.write_text(json.dumps(data, indent=2) + '\n')
if commits:
    # Keep prior integration branches and their audit history intact.
    git('switch', '-c', 'izumi/security-' + upstream[:12])
try:
    git('-c', 'user.name=Project Izumi', '-c', 'user.email=izumi@localhost',
        'merge', '--ff', upstream, '-m',
        'Merge maintained LineageOS 18.1 updates while retaining Kasumi changes')
    git('diff', '--check', before, 'HEAD')
except subprocess.CalledProcessError:
    data['status'] = 'needs-manual-review'
    record.write_text(json.dumps(data, indent=2) + '\n')
    raise
data.update(status='source-integrated', izumi_revision=git('rev-parse', 'HEAD', capture=True).strip())
record.write_text(json.dumps(data, indent=2) + '\n')
