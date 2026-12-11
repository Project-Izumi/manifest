#!/usr/bin/env python3
"""Audit a rebuilt d2vzw OTA against its previous installer and built images."""
import argparse, hashlib, json, lzma, re, struct, subprocess, tempfile, zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('package',type=Path)
p.add_argument('--previous',type=Path,required=True)
p.add_argument('--record',type=Path,required=True)
a=p.parse_args()
def sha(b): return hashlib.sha256(b).hexdigest()
product=Path('android/out/target/product/d2vzw')
with zipfile.ZipFile(a.package) as z,zipfile.ZipFile(a.previous) as old:
    assert z.testzip() is None
    assert set(z.namelist())==set(old.namelist())
    script='META-INF/com/google/android/updater-script'
    # Permit only the generated build timestamp in the informational fingerprint.
    def normalized_script(data):
        return re.sub(rb'(?m)^(ui_print\("Target: samsung/izumi_d2vzw/d2vzw:11/RQ3A\.211001\.001/eng\.perido\.)[0-9]{8}\.[0-9]{6}(:userdebug/test-keys"\);)$', rb'\1<build-time>\2', data)
    assert normalized_script(z.read(script)) == normalized_script(old.read(script)), 'Installer actions changed' 
    partitions=sorted(set(re.findall(r'/dev/block/platform/msm_sdcc\.1/by-name/([A-Za-z0-9_]+)',z.read(script).decode())))
    assert partitions==['boot','system']
    assert not any('recovery' in n.lower() for n in z.namelist())
    updater=z.read('META-INF/com/google/android/update-binary')
    assert updater==Path('out/entropy-compat/update-binary-after').read_bytes(), 'Packaged updater differs from tested binary'
    b=z.read('boot.img');assert b[:8]==b'ANDROID!' and len(b)<=10485760
    k,ka,r,ra,s,sa,t,page=struct.unpack_from('<8I',b,8)
    assert page==2048 and not s and ka==0x80208000 and ra==0x81700000
    off=page+(k+page-1)//page*page
    assert b[page:page+k]==(product/'obj/KERNEL_OBJ/arch/arm/boot/zImage').read_bytes()
    cpio=lzma.decompress(b[off:off+r]);offset=0;entries={}
    while offset<len(cpio):
        assert cpio[offset:offset+6] in (b'070701',b'070702')
        f=[int(cpio[offset+6+i*8:offset+14+i*8],16) for i in range(13)]
        offset+=110;name=cpio[offset:offset+f[11]-1].decode();offset=(offset+f[11]+3)//4*4
        payload=cpio[offset:offset+f[6]];offset=(offset+f[6]+3)//4*4
        if name=='TRAILER!!!':break
        entries[name.lstrip('./')]=payload
    assert entries['init'].startswith(b'\x7fELF')
    fstabs={n:v.decode() for n,v in entries.items() if n.endswith('fstab.qcom')}
    assert any('first_stage_mount' in v for v in fstabs.values())
# Examine the ext4 superblock through the sparse-image encoding.
system=product/'obj/PACKAGING/target_files_intermediates/izumi_d2vzw-target_files-eng.peridot/IMAGES/system.img'
with system.open('rb') as f:
    magic,major,minor,hs,cs,bs,blocks,chunks,checksum=struct.unpack('<I4H4I',f.read(28))
    assert magic==0xed26ff3a and major==1 and blocks*bs<=1572864000
    f.seek(hs);prefix=bytearray()
    for _ in range(chunks):
        typ,res,n,total=struct.unpack('<2H2I',f.read(12));f.seek(cs-12,1)
        count=n*bs
        take=min(count,4096-len(prefix))
        if typ==0xcac1:
            prefix+=f.read(take);f.seek(total-cs-take,1)
        elif typ==0xcac2:
            pattern=f.read(4);prefix+=(pattern*((take+3)//4))[:take]
        elif typ==0xcac3:prefix+=bytes(take)
        elif typ==0xcac4:f.seek(total-cs,1)
        else:raise AssertionError(hex(typ))
        if len(prefix)>=4096:break
    sb=prefix[1024:2048];assert struct.unpack_from('<H',sb,56)[0]==0xef53
    fs_bs=1024<<struct.unpack_from('<I',sb,24)[0]
    free=struct.unpack_from('<I',sb,12)[0]*fs_bs
    features=struct.unpack_from('<3I',sb,92)
    assert features==(0x28,0x42,0x7b),features
# Verify Android whole-file signature against the intended development certificate.
with a.package.open('rb') as f:
    f.seek(-6,2);sig_start,magic,comment=struct.unpack('<3H',f.read());size=f.tell()
    assert magic==65535 and 6<sig_start<=comment
    f.seek(size-sig_start);der=f.read(sig_start-6);f.seek(0)
    with tempfile.TemporaryDirectory(prefix='izumi-ota-verify-') as td:
        sig=Path(td)/'ota.der';sig.write_bytes(der)
        proc=subprocess.Popen(['openssl','cms','-verify','-binary','-inform','DER','-in',str(sig),'-content','/dev/stdin','-nointern','-certfile','android/build/make/target/product/security/testkey.x509.pem','-noverify','-out','/dev/null'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        remaining=size-comment-2
        while remaining:
            part=f.read(min(1048576,remaining));assert part;proc.stdin.write(part);remaining-=len(part)
        proc.stdin.close();proc.stdin=None
        out,err=proc.communicate();assert proc.returncode==0,err.decode()
with a.package.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
record={'package':str(a.package),'bytes':a.package.stat().st_size,'sha256':digest,'zip_crc_verified':True,'development_signature_verified':True,'installer_actions_unchanged':True,'partition_references':partitions,'no_recovery_or_firmware_payload':True,'packaged_updater_matches_enosys_test':True,'updater_sha256':sha(updater),'boot_bytes':len(b),'boot_sha256':sha(b),'boot_capacity_bytes':10485760,'first_stage_init_elf':True,'first_stage_fstabs':fstabs,'system_sparse_bytes':system.stat().st_size,'system_expanded_bytes':blocks*bs,'system_capacity_bytes':1572864000,'filesystem_free_bytes':free,'ext4_features':[hex(v) for v in features],'kernel_getrandom_symbol_present':' T sys_getrandom\n' in (product/'obj/KERNEL_OBJ/System.map').read_text(),'hardware_install_validated':False}
assert record['kernel_getrandom_symbol_present']
a.record.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
