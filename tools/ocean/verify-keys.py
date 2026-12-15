#!/usr/bin/env python3
"""Match local Ocean signing identities to the public release fingerprints."""
import hashlib, pathlib, subprocess, sys
root = pathlib.Path(sys.argv[1])
checks = pathlib.Path(__file__).with_name('IZUMI-PUBLIC-FINGERPRINTS.txt')
def der(*args):
    return subprocess.check_output(['openssl', *args], stdin=subprocess.DEVNULL)
count = 0
for row in checks.read_text().splitlines():
    if not row or row.startswith('#'):
        continue
    expected, name = row.split()
    path = root / name
    if name.startswith('payload/'):
        encoded = der('pkey','-in',path,'-pubout','-outform','DER')
    else:
        encoded = der('x509','-in',path,'-outform','DER')
        pub = der('x509','-in',path,'-pubkey','-noout')
        private = root / name.replace('.x509.pem','.pk8')
        if pub != der('pkey','-inform','DER','-in',private,'-pubout'):
            sys.exit('Certificate mismatch for '+name)
    if hashlib.sha256(encoded).hexdigest() != expected:
        sys.exit('Signing identity mismatch for '+name)
    count += 1
if count != 47:
    sys.exit('Incomplete fingerprint list')
print('Verified 27 signing certificates and 20 APEX payload keys')
