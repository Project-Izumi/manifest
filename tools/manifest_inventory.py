#!/usr/bin/env python3
"""Compare repo manifests without executing their shell helpers.

Output is an audit queue, never evidence that patches have been integrated.
"""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def projects(root):
    root = Path(root).resolve()
    nodes = []
    active = set()

    def read(name):
        path = (root / name).resolve()
        if not path.is_relative_to(root) or path in active:
            raise ValueError(f"Unsafe or recursive include: {name}")
        active.add(path)
        for node in ET.parse(path).getroot():
            if node.tag == 'include':
                read(node.attrib['name'])
            else:
                nodes.append(node)
        active.remove(path)

    read('default.xml')
    remotes = {n.attrib['name']: n.attrib for n in nodes if n.tag == 'remote'}
    defaults = [n.attrib for n in nodes if n.tag == 'default']
    if len(defaults) != 1:
        raise ValueError('Expected one default')
    default = defaults[0]
    result = {}
    for node in nodes:
        if node.tag == 'remove-project':
            matches = [p for p, v in result.items() if v['name'] == node.attrib['name']
                       and ('path' not in node.attrib or p == node.attrib['path'])]
            if not matches and node.attrib.get('optional') != 'true':
                raise ValueError(f'Cannot remove missing project: {node.attrib}')
            for p in matches:
                del result[p]
            continue
        if node.tag in ('extend-project', 'submanifest'):
            raise ValueError(f'Unsupported manifest operation: {node.tag}')
        if node.tag != 'project':
            continue
        a = node.attrib
        remote = remotes[a.get('remote', default['remote'])]
        path = a.get('path', a['name'])
        if path in result:
            raise ValueError(f'Duplicate path: {path}')
        result[path] = {
            'name': a['name'], 'fetch': remote['fetch'],
            'revision': a.get('revision', remote.get('revision', default.get('revision'))),
            'declared_upstream': a.get('upstream'),
        }
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('kasumi')
    p.add_argument('lineage')
    args = p.parse_args()
    baseline, upstream = projects(args.kasumi), projects(args.lineage)
    rows = []
    for path in sorted(baseline.keys() | upstream.keys()):
        old, new = baseline.get(path), upstream.get(path)
        rows.append({'path': path, 'kasumi': old, 'lineage': new,
                     'status': 'not-integrated',
                     'action': 'compare-history' if old and new else 'review-path-presence'})
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
