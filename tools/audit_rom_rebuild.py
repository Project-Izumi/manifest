#!/usr/bin/env python3
"""Check a kernel-only Izumi OTA rebuild against the previous package."""
import argparse, hashlib, json, re, struct, subprocess, tempfile, zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('previous',type=Path)
p.add_argument('rebuilt',type=Path)
p.add_argument('--record',type=Path,required=True)
a=p.parse_args()
def sha(data): return hashlib.sha256(data).hexdigest()
def boot(b):
    assert b[:8]==b'ANDROID!'
    k,ka,r,ra,s,sa,t,page=struct.unpack_from('<8I',b,8)
    assert page==2048 and not s
    off=page+(k+page-1)//page*page
    assert off+r<=len(b)<=10485760
    return b[page:page+k],b[off:off+r],{'kernel_bytes':k,'ramdisk_bytes':r,'boot_bytes':len(b),'boot_sha256':sha(b),'kernel_address':hex(ka),'ramdisk_address':hex(ra)}
with zipfile.ZipFile(a.previous) as old,zipfile.ZipFile(a.rebuilt) as new:
    assert new.testzip() is None
    assert set(old.namelist())==set(new.namelist())
    changed=[]
    for name in new.namelist():
        if sha(old.read(name))!=sha(new.read(name)): changed.append(name)
    assert set(changed)=={'boot.img'}, changed
    k,r,details=boot(new.read('boot.img'))
    oldk,oldr,_=boot(old.read('boot.img'))
    assert k!=oldk and r==oldr
    assert k==Path('android/out/target/product/d2vzw/obj/KERNEL_OBJ/arch/arm/boot/zImage').read_bytes()
    installer=new.read('META-INF/com/google/android/updater-script').decode()
    partitions=sorted(set(re.findall(r'/dev/block/platform/msm_sdcc\.1/by-name/([A-Za-z0-9_]+)',installer)))
    assert partitions==['boot','system'],partitions
    assert not any('recovery' in n.lower() for n in new.namelist())
# Android OTA whole-file signature: footer gives signature and ZIP comment sizes.
with a.rebuilt.open('rb') as f:
    f.seek(-6,2); footer=f.read()
    sig_start,magic,comment_size=struct.unpack('<HHH',footer)
    assert magic==65535 and 6<sig_start<=comment_size
    size=f.tell(); f.seek(size-sig_start); der=f.read(sig_start-6)
    signed_bytes=size-comment_size-2
    f.seek(0)
    with tempfile.TemporaryDirectory(prefix='izumi-ota-check-') as td:
        sig=Path(td)/'ota.der'; sig.write_bytes(der)
        proc=subprocess.Popen(['openssl','cms','-verify','-binary','-inform','DER','-in',str(sig),'-content','/dev/stdin','-nointern','-certfile','android/build/make/target/product/security/testkey.x509.pem','-noverify','-out','/dev/null'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        remaining=signed_bytes
        while remaining:
            b=f.read(min(1048576,remaining)); assert b
            proc.stdin.write(b); remaining-=len(b)
        proc.stdin.close(); proc.stdin=None
        stdout,stderr=proc.communicate()
        assert proc.returncode==0,stderr.decode()
        print(stderr.decode().strip())
with a.rebuilt.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
report={'image':str(a.rebuilt),'bytes':a.rebuilt.stat().st_size,'sha256':digest,'zip_crc_verified':True,'whole_file_signature_verified_against_android_development_testkey':True,'changed_zip_entries':changed,'boot_ramdisk_unchanged':True,'all_other_payloads_byte_identical':True,'partition_references':partitions,'automatic_recovery_install':False,'firmware_payloads':False,'kernel_fix_commit':subprocess.check_output(['git','-C','sources/kernel-d2','rev-parse','HEAD'],text=True).strip(),'hardware_validated':False,**details}
a.record.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
