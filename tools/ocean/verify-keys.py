#!/usr/bin/env python3
"""Check Ocean public release pins and their local signing pairs."""
import hashlib, pathlib, subprocess, sys, zipfile
root = pathlib.Path(sys.argv[1])
tools = pathlib.Path(__file__).resolve().parent
checks = tools / 'IZUMI-PUBLIC-FINGERPRINTS.txt'
names = (tools / 'apex-packages.txt').read_text().splitlines()
if len(set(names)) != 20 or len(names) != 20:
    sys.exit('Review Ocean APEX inventory')
if len(sys.argv) == 3:
    with zipfile.ZipFile(sys.argv[2]) as z:
        entries = [pathlib.Path(n).name for n in z.namelist() if n.endswith(('.apex','.capex'))]
        if sorted(entries) != sorted(names + ['com.android.apex.cts.shim.apex']):
            sys.exit('Review changed APEX inventory before signing')
def der(*args):
    return subprocess.check_output(['openssl', *args], stdin=subprocess.DEVNULL)
def fingerprint(data):
    return hashlib.sha256(data).hexdigest()
certs = ['releasekey','platform','shared','media','networkstack',
         'com.android.hotspot2.osulogin','com.android.wifi.resources']
certs += ['apex/'+n[:-5] for n in names]
observed = {}
public = set()
for name in certs:
    cert = name+'.x509.pem'
    pub = der('x509','-in',root/cert,'-pubkey','-noout')
    if pub != der('pkey','-inform','DER','-in',root/(name+'.pk8'),'-pubout'):
        sys.exit('Certificate mismatch for '+name)
    public.add(pub)
    observed[cert] = fingerprint(der('x509','-in',root/cert,'-outform','DER'))
for name in names:
    path = 'apex/'+name[:-5]+'.pem'
    public.add(der('pkey','-in',root/path,'-pubout'))
    observed[path] = fingerprint(der('pkey','-in',root/path,'-pubout','-outform','DER'))
if len(public) != 47 or len(observed) != 47:
    sys.exit('Incomplete or repeated signing identity')
expected = {}
for row in checks.read_text().splitlines():
    if row and not row.startswith('#'):
        digest,name = row.split()
        if name in expected:
            sys.exit('Duplicate signing pin')
        expected[name] = digest
if observed != expected:
    sys.exit('Signing identity mismatch: '+', '.join(sorted(set(observed)^set(expected) | {k for k in observed if observed[k]!=expected.get(k)})))
print('Verified 27 signing certificates and 20 APEX payload keys')
