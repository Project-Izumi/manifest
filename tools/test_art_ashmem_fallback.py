#!/usr/bin/env python3
"""Exercise ART's actual JIT allocation branch with controlled syscall outcomes.
Host test only: simulated ashmem allocation, not Android runtime validation.
"""
from pathlib import Path
import subprocess,tempfile
source=Path('android/art/runtime/jit/jit_memory_region.cc').read_text()
start=source.index('    // Bionic supports memfd_create')
end=source.index('\n  std::string data_cache_name',start)
branch=source[start:end].rstrip()
assert branch.endswith('}')
branch=branch[:-1]
code=r'''
#include <cassert>
#include <cerrno>
#include <cstring>
#include <sstream>
#include <string>
#include <iostream>
#define __BIONIC__ 1
#define CHECK_EQ(a,b) assert((a)==(b))
#define VLOG(x) std::cerr
struct unique_fd { int fd; explicit unique_fd(int n=-1):fd(n){} int get()const{return fd;} void reset(int n){fd=n;} operator int()const{return fd;} };
enum class PaletteStatus { kOkay, kCheckErrno };
int syscall_error=0, palette_error=0, trunc_error=0, palette_calls=0,trunc_calls=0,selected_fd=-1;
namespace art { int memfd_create(const char*,int) { if(syscall_error){errno=syscall_error;return -1;}return 10;} }
PaletteStatus PaletteAshmemCreateRegion(const char* n,size_t size,int* fd){
 assert(std::string(n)=="jit-cache" && size==8192);palette_calls++;
 if(palette_error){errno=palette_error;return PaletteStatus::kCheckErrno;}
 *fd=11;return PaletteStatus::kOkay;
}
int ftruncate(int fd,size_t size){assert(fd==10 && size==8192);trunc_calls++;if(trunc_error){errno=trunc_error;return -1;}return 0;}
bool allocate(bool rwx_memory_allowed,std::string* error_msg){
 const size_t capacity=8192;unique_fd mem_fd;
'''+branch+r'''
 selected_fd=mem_fd.get();return true;
}
void reset(int e=0){syscall_error=e;palette_error=trunc_error=palette_calls=trunc_calls=0;selected_fd=-1;}
int main(){std::string error;
 reset();assert(allocate(false,&error));assert(selected_fd==10 && trunc_calls==1 && palette_calls==0);
 reset(ENOSYS);assert(allocate(false,&error));assert(selected_fd==11 && trunc_calls==0 && palette_calls==1);
 reset(ENOSYS);palette_error=ENOMEM;assert(!allocate(false,&error));assert(trunc_calls==0 && selected_fd==-1);
 reset(EACCES);assert(!allocate(false,&error));assert(palette_calls==0);
 reset(ENOMEM);assert(!allocate(false,&error));assert(palette_calls==0);
 reset();trunc_error=ENOSPC;assert(!allocate(false,&error));assert(palette_calls==0);
 std::cout<<"PASS: memfd success, ENOSYS-only ashmem, no ashmem ftruncate, allocation/permission/space failures\n";
}
'''
with tempfile.TemporaryDirectory(prefix='izumi-art-test-') as d:
 p=Path(d);(p/'test.cpp').write_text(code)
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
