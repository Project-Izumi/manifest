#!/usr/bin/env python3
"""Package an Izumi d2vzw boot image for Odin; never adds firmware or recovery."""
import argparse,hashlib,io,json,struct,tarfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('image',type=Path)
p.add_argument('tar',type=Path)
p.add_argument('--record',type=Path,required=True)
a=p.parse_args()
data=a.image.read_bytes();assert data[:8]==b'ANDROID!'
k,ka,r,ra,s,sa,t,page=struct.unpack_from('<8I',data,8)
assert page==2048 and ka==0x80208000 and ra==0x81700000 and not s
assert 0<len(data)<=10485760
end=page+(k+page-1)//page*page+r;assert end<=len(data)
assert data[page:page+k]==Path('android/out/target/product/d2vzw/obj/KERNEL_OBJ/arch/arm/boot/zImage').read_bytes()
assert a.tar.suffix=='.tar' and not a.tar.exists()
with tarfile.open(a.tar,'w',format=tarfile.USTAR_FORMAT) as z:
 info=tarfile.TarInfo('boot.img');info.size=len(data);info.mode=0o644;info.mtime=0
 z.addfile(info,io.BytesIO(data))
with tarfile.open(a.tar,'r:') as z:
 assert z.getnames()==['boot.img'] and z.extractfile('boot.img').read()==data
sha=hashlib.sha256(a.tar.read_bytes()).hexdigest()
Path(str(a.tar)+'.sha256sum').write_text(f'{sha}  {a.tar.name}\n')
r={'odin_tar':str(a.tar),'tar_sha256':sha,'tar_bytes':a.tar.stat().st_size,'members':['boot.img'],'boot_bytes':len(data),'boot_sha256':hashlib.sha256(data).hexdigest(),'boot_partition_capacity_bytes':10485760,'headroom_bytes':10485760-len(data),'hardware_validated':False}
a.record.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
