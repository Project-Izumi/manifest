#!/usr/bin/env python3
"""Install a hash-pinned, self-contained host Python 2 for the TWRP 9 build."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import urllib.request

REVISION = '4ccb71c99a09ab343b9a17b36fd07f16c027e618'
SHA256 = '5630a485d7c597d137fa462626213007e8865cf549677e1f727d131695ec830c'
LIBCXX_SHA256 = '394ec1ec8cf3bc120cb0d11cb8e88c94053b831a0db138166e797b0ed3fb2b66'
URL = ('https://raw.githubusercontent.com/LineageOS/android_prebuilts_build-tools/'
       + REVISION + '/linux-x86/bin/py2-cmd')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, help='Use an existing identical py2-cmd instead of downloading')
parser.add_argument('--destination', type=Path, default=Path('.izumi-host-bin'))
args = parser.parse_args()
if args.source:
    data = args.source.read_bytes()
    libcxx = (args.source.resolve().parent.parent / 'lib64/libc++.so').read_bytes()
else:
    with urllib.request.urlopen(URL, timeout=120) as response:
        data = response.read()
    with urllib.request.urlopen(URL.replace('/bin/py2-cmd', '/lib64/libc++.so'), timeout=120) as response:
        libcxx = response.read()
if hashlib.sha256(data).hexdigest() != SHA256:
    raise SystemExit('Python runtime hash mismatch; refusing to execute it')
if hashlib.sha256(libcxx).hexdigest() != LIBCXX_SHA256:
    raise SystemExit('Python C++ library hash mismatch; refusing to execute it')
destination = args.destination.resolve()
destination.mkdir(parents=True, exist_ok=True)
(destination / 'lib64').mkdir(exist_ok=True)
(destination / 'lib64/libc++.so').write_bytes(libcxx)
runtime = destination / 'py2-cmd'
runtime.write_bytes(data)
runtime.chmod(0o755)
for name in ['python', 'python2', 'python2.7']:
    alias = destination / name
    if alias.is_symlink() and alias.readlink() == Path('py2-cmd'):
        continue
    if alias.exists() or alias.is_symlink():
        raise SystemExit('Refusing to replace existing host tool: ' + str(alias))
    alias.symlink_to('py2-cmd')
subprocess.run([str(runtime), '-c',
                'import sys,zlib; assert sys.version_info[:2] == (2,7); print(sys.version)'], check=True)
print('Prepend to PATH: ' + str(destination))
