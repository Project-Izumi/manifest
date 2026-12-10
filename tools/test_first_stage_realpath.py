#!/usr/bin/env python3
"""Reproduce Android 11 platform discovery with the legacy O_PATH fstat behavior.
Compiles actual bionic realpath and init FindPlatformDevice code. The host fstat
shim emulates the old kernel rejection; this is not an ARM kernel runtime test.
"""
from pathlib import Path
import argparse,subprocess,tempfile
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workspace',type=Path,default=Path.cwd())
root=parser.parse_args().workspace.resolve()
dev=(root/'android/system/core/init/devices.cpp').read_text()
start=dev.index('bool DeviceHandler::FindPlatformDevice(')
end=dev.index('\nvoid DeviceHandler::FixupSysPermissions',start)
method=dev[start:end]
header=r'''
#define _GNU_SOURCE 1
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <climits>
#include <cerrno>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <cassert>
#include <string>
#include <filesystem>
static bool reject_opath;
static int compat_fstat(int fd,struct stat* sb) {
 int flags=fcntl(fd,F_GETFL);
 if(flags==-1) return -1;
 if(reject_opath && (flags&O_PATH)) { errno=EBADF; return -1; }
 return fstat(fd,sb);
}
#define fstat compat_fstat
#define realpath bionic_realpath
#include "BIONIC_SOURCE"
#undef realpath
#undef fstat
static std::string Dirname(const std::string& p) {
 auto parent=std::filesystem::path(p).parent_path();
 return parent.empty()?".":parent.string();
}
static bool Realpath(const std::string& p,std::string* out) {
 char* resolved=bionic_realpath(p.c_str(),nullptr);
 if(!resolved) return false;
 *out=resolved;free(resolved);return true;
}
class DeviceHandler {
 public:
 std::string sysfs_mount_point_;
 bool FindPlatformDevice(std::string path,std::string* result) const;
};
'''.replace('BIONIC_SOURCE',str(root/'android/bionic/libc/bionic/realpath.cpp'))
main=r'''
int main() {
 char tmp[]="/tmp/izumi-realpath-XXXXXX";
 assert(mkdtemp(tmp));std::string root=tmp;
 const std::string platform="/devices/platform/msm_sdcc.1";
 const std::string event=platform+"/mmc_host/mmc0/mmc0:0001/block/mmcblk0/mmcblk0p14";
 std::filesystem::create_directories(root+event);
 std::filesystem::create_directories(root+"/bus/platform");
 assert(symlink("../../../bus/platform",(root+platform+"/subsystem").c_str())==0);
 DeviceHandler handler;handler.sysfs_mount_point_=root;
 std::string resolved;
 reject_opath=true;
 errno=0;
 assert(bionic_realpath((root+platform+"/subsystem").c_str(),nullptr)==nullptr);
 assert(errno==EBADF);
 assert(!handler.FindPlatformDevice(event,&resolved));
 puts("REPRODUCED: legacy fstat(O_PATH) -> EBADF -> realpath fails -> platform not found");
 reject_opath=false;
 assert(handler.FindPlatformDevice(event,&resolved));assert(resolved==platform);
 puts("PASS: accepting fstat(O_PATH) resolves /devices/platform/msm_sdcc.1");
 assert(!handler.FindPlatformDevice("/devices/virtual/block/missing",&resolved));
 assert(!handler.FindPlatformDevice("/devices/platform/nonexistent/block/mmcblk0p14",&resolved));
 std::filesystem::remove_all(root);
}
'''
with tempfile.TemporaryDirectory(prefix='izumi-realpath-build-') as td:
 src=Path(td)/'test.cpp';binary=Path(td)/'test';src.write_text(header+method+main)
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(root/'android/bionic/libc'),str(src),'-o',str(binary)],check=True)
 subprocess.run([str(binary)],check=True)
