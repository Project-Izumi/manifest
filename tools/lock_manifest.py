#!/usr/bin/env python3
"""Combine a repo -r snapshot with Izumi's explicitly selected source commits."""
import argparse
import copy
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workspace', type=Path, default=Path.cwd())
parser.add_argument('--snapshot', default='records/android-current-resolved.xml')
args = parser.parse_args()
root = args.workspace.resolve()
manifest = root / 'sources/izumi-manifest'
snapshot = ET.parse(root / args.snapshot).getroot()
overrides = ET.parse(manifest / 'snippets/izumi.xml').getroot()
canonical = {
    'device/samsung/d2vzw': 'sources/d2vzw',
    'device/samsung/d2-common': 'sources/d2-common',
    'device/samsung/msm8960-common': 'sources/msm8960-common',
    'device/qcom/sepolicy-legacy': 'sources/qcom-sepolicy',
    'kernel/samsung/d2': 'sources/kernel-d2',
    'vendor/samsung': 'sources/vendor-samsung',
    'vendor/kasumi': 'sources/vendor-kasumi',
    'vendor/izumi': 'sources/vendor-izumi',
    'external/stlport': 'sources/stlport',
}
# Unchecked-out IDE projects are not ROM build dependencies. The extra manifest
# checkout under android/ was Kasumi tooling metadata, not a platform component.
excluded = {
    'android', 'external/adt-infra', 'tools/adt/idea', 'tools/base',
    'tools/build', 'tools/idea', 'tools/motodev', 'tools/studio/cloud', 'tools/swt',
}
projects = {p.get('path', p.get('name')): p for p in snapshot.findall('project')}
for override in overrides.findall('project'):
    path = override.get('path', override.get('name'))
    checkout = root / canonical.get(path, 'android/' + path)
    revision = subprocess.check_output(
        ['git', '-C', str(checkout), 'rev-parse', 'HEAD'], text=True).strip()
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError(f'Invalid revision for {path}: {revision}')
    override.set('revision', revision)
    selected = copy.deepcopy(override)
    if not list(selected) and path in projects:
        selected.extend(copy.deepcopy(list(projects[path])))
    if path in projects:
        snapshot.remove(projects[path])
    snapshot.append(selected)
    projects[path] = selected
for project in list(snapshot.findall('project')):
    path = project.get('path', project.get('name'))
    if path in excluded:
        snapshot.remove(project)
        continue
    if not re.fullmatch('[0-9a-f]{40}', project.get('revision', '')):
        raise ValueError(f'Unpinned project: {path}')
    # Kasumi's pipe-delimited upstream metadata is not a valid repo ref.
    project.attrib.pop('upstream', None)
    project.attrib.pop('dest-branch', None)
for remote in snapshot.findall('remote'):
    if remote.get('name') == 'kasumi':
        remote.set('fetch', 'https://github.com/ProjectKasumi')
for tree, destination in [(snapshot, manifest / 'baseline.xml'),
                          (overrides, manifest / 'snippets/izumi.xml')]:
    ET.indent(tree, space='  ')
    ET.ElementTree(tree).write(destination, encoding='utf-8', xml_declaration=True)
print(f'Pinned {len(snapshot.findall("project"))} projects in {manifest / "baseline.xml"}')
