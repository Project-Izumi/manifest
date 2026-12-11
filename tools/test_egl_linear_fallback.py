#!/usr/bin/env python3
"""Exercise the actual HWUI legacy linear-surface fallback with mocked EGL failures."""
from pathlib import Path
import subprocess, tempfile
s=Path('android/frameworks/base/libs/hwui/renderthread/EglManager.cpp').read_text()
a=s.index('    // Izumi: legacy EGL drivers')
b=s.index('    if (mSwapBehavior != SwapBehavior::Preserved)',a)
block=s[a:b]
code=r'''
#include <cassert>
#define ALOGW(...) ((void)0)
using EGLint=int;
constexpr int EGL_NO_SURFACE=0,EGL_BAD_ATTRIBUTE=1,EGL_BAD_ALLOC=2,EGL_GL_COLORSPACE_KHR=3,EGL_GL_COLORSPACE_LINEAR_KHR=4,EGL_NONE=5;
template<class T> struct Error { T value; operator int() const { return -value; } };
int calls, failure, secondError;
EGLint eglGetError() { return calls ? secondError : failure; }
int eglCreateWindowSurface(int,int,int,const EGLint* attrs) {
    ++calls; assert(attrs[0]==EGL_NONE); return secondError ? 0 : 42;
}
int test(int surface, bool wideColorGamut, bool explicitLinear) {
    int mEglDisplay=0,mEglConfig=0,window=0;
    EGLint attribs[]={explicitLinear?EGL_GL_COLORSPACE_KHR:EGL_NONE,EGL_GL_COLORSPACE_LINEAR_KHR,EGL_NONE};
BLOCK
    return surface;
}
int main() {
    calls=0;failure=EGL_BAD_ATTRIBUTE;secondError=0;
    assert(test(8,false,true)==8 && calls==0);
    assert(test(0,false,true)==42 && calls==1);
    calls=0; assert(test(0,true,true)==-EGL_BAD_ATTRIBUTE && calls==0);
    assert(test(0,false,false)==-EGL_BAD_ATTRIBUTE && calls==0);
    failure=EGL_BAD_ALLOC; assert(test(0,false,true)==-EGL_BAD_ALLOC && calls==0);
    failure=EGL_BAD_ATTRIBUTE;secondError=EGL_BAD_ALLOC;
    assert(test(0,false,true)==-EGL_BAD_ALLOC && calls==1);
}
'''.replace('BLOCK',block)
with tempfile.TemporaryDirectory(prefix='izumi-egl-') as d:
    p=Path(d)/'test.cpp';p.write_text(code)
    exe=Path(d)/'test'
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(p),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print('PASS: actual fallback block; success, legacy retry, wide-color exclusion, no-attribute exclusion, other error, retry failure; ASan/UBSan.')
