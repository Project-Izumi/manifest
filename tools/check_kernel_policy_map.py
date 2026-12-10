#!/usr/bin/env python3
"""Check kernel SELinux class/permission names against the compiled ROM policy."""
import argparse,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--kernel',type=Path,default=Path('sources/kernel-d2'))
p.add_argument('--policy',type=Path,default=Path('android/out/target/product/d2vzw/root/sepolicy'))
a=p.parse_args()
code=r'''
#include <stdio.h>
#include <stdlib.h>
#include <sepol/policydb/policydb.h>
#include <sepol/policydb/hashtab.h>
struct security_class_mapping { const char *name; const char *perms[33]; };
#include "classmap.h"
int main(int argc,char **argv){
 if(argc!=2)return 2;
 policydb_t p;policy_file_t f;policydb_init(&p);policy_file_init(&f);
 f.type=PF_USE_STDIO;f.fp=fopen(argv[1],"rb");if(!f.fp)return 2;
 if(policydb_read(&p,&f,0))return 2;fclose(f.fp);
 int missing=0,n=0;
 for(unsigned i=0;secclass_map[i].name;i++){
  class_datum_t *c=hashtab_search(p.p_classes.table,secclass_map[i].name);n++;
  if(!c){printf("MISSING class %s\n",secclass_map[i].name);missing++;continue;}
  for(unsigned j=0;j<32 && secclass_map[i].perms[j];j++){
   const char *perm=secclass_map[i].perms[j];
   if(!hashtab_search(c->permissions.table,perm) && (!c->comdatum || !hashtab_search(c->comdatum->permissions.table,perm))){printf("MISSING permission %s:%s\n",secclass_map[i].name,perm);missing++;}
  }
 }
 printf("Kernel classes: %d; missing class/permission names: %d; binary policy version: %u\n",n,missing,p.policyvers);
 if(p.policyvers>30){puts("Policy newer than d2 maximum 30");missing++;}
 policydb_destroy(&p);return missing?1:0;
}
'''
with tempfile.TemporaryDirectory(prefix='izumi-policy-') as d:
 d=Path(d);(d/'check.c').write_text(code)
 subprocess.run(['cc','-Wall','-Werror','-Wno-misleading-indentation','-I'+str((a.kernel/'security/selinux/include').resolve()),str(d/'check.c'),'/usr/lib/x86_64-linux-gnu/libsepol.a','-o',str(d/'check')],check=True)
 subprocess.run([str(d/'check'),str(a.policy)],check=True)
print('Static policy name/version compatibility only; policy load and enforcement require target validation.')
