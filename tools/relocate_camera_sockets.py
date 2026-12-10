#!/usr/bin/env python3
"""Relocate the known d2 camera socket strings without changing ELF layout/code."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workspace', type=Path, default=Path.cwd())
args = parser.parse_args()
vendor = args.workspace.resolve() / 'sources/vendor-samsung/d2-common'
donors = {
    'bin/mm-qcamera-daemon': 'a81fbcaf6302f3ea45c78b0bfa83625362e766fc5ed25b1f4761bc94adf68a0d',
    'lib/hw/camera.vendor.msm8960.so': '786030e697464331fc8126e92546879839e7a38745ae055694e65ac141c83303',
    'lib/liboemcamera.so': '64cf733f177fad3335d6eb2b77171d83e3e83f450ee700315b57d382061ab689',
}
old = b'/data/cam_socket%d\0'
new = b'/data/cam/sock%d\0'.ljust(len(old), b'\0')


def sections(data):
    header = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    if header[0][:5] != b'\x7fELF\x01' or header[2] != 40:
        raise ValueError('Expected ARM ELF32')
    rows = [struct.unpack_from('<10I', data, header[6] + i * header[11])
            for i in range(header[12])]
    names = rows[header[13]]
    strings = data[names[4]:names[4] + names[5]]
    return {strings[r[0]:].split(b'\0', 1)[0].decode(): data[r[4]:r[4] + r[5]]
            for r in rows if r[1] != 8}


pending, audit = [], []
for name, expected in donors.items():
    path = vendor / 'proprietary' / name
    original = path.read_bytes()
    if original.count(new) == 1 and old not in original:
        original = original.replace(new, old)
    if hashlib.sha256(original).hexdigest() != expected or original.count(old) != 1:
        raise ValueError('Unexpected camera donor: ' + name)
    patched = original.replace(old, new)
    before, after = sections(original), sections(patched)
    changed = [name for name in before if before[name] != after[name]]
    if changed != ['.rodata'] or len(patched) != len(original):
        raise ValueError('Camera adaptation changed more than .rodata: ' + name)
    audit.append({'file': name, 'upstream_sha256': expected,
                  'izumi_sha256': hashlib.sha256(patched).hexdigest(),
                  'changed_sections': changed, 'code_unchanged': True})
    pending.append((path, patched))
for path, data in pending:
    path.write_bytes(data)
(vendor / 'camera-socket-relocation.json').write_text(json.dumps({
    'old_path': old.rstrip(b'\0').decode(),
    'new_path': new.rstrip(b'\0').decode(),
    'reason': 'Keep camera socket creation out of the Android 11 /data root',
    'hardware_validated': False, 'files': audit,
}, indent=2) + '\n')
print('Relocated three camera socket strings; ELF layout and executable code unchanged')
