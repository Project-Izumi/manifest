#!/usr/bin/env python3
"""Exercise the real ColorFade.prepare body with an EGL-rejecting color-layer stub."""
from pathlib import Path
import subprocess
import tempfile
source = Path('android/frameworks/base/services/core/java/com/android/server/display/ColorFade.java').read_text()
start = source.index('    public boolean prepare(Context context, int mode) {')
end = source.index('\n    private String readFile', start)
method = source[start:end]
prefix = '''
public class ColorFadePrepareTest {
 static final boolean DEBUG=false;
 static final String TAG="test";
 static final int MODE_COOL_DOWN=1, MODE_FADE=2, DEJANK_FRAMES=3;
 int mMode,mDisplayId,mDisplayLayerStack,mDisplayWidth,mDisplayHeight;
 boolean mPrepared,mCreatedResources,allowSurface=true;
 int surfaces,eglCalls,draws;
 DisplayManager mDisplayManagerInternal=new DisplayManager();
 static class Context {}
 static class Slog {static void d(String t,String m) {}}
 static class DisplayInfo {int layerStack; int getNaturalWidth(){return 720;}
   int getNaturalHeight(){return 1280;}}
 static class DisplayManager {DisplayInfo getDisplayInfo(int id){return new DisplayInfo();}}
 boolean createSurface(){surfaces++;return allowSurface;}
 boolean createEglContext(){eglCalls++;if(mMode==MODE_FADE)throw new AssertionError("ColorLayer has no EGL surface");return true;}
 boolean createEglSurface(){eglCalls++;return true;}
 boolean captureScreenshotTextureAndSetViewport(){eglCalls++;return true;}
 boolean attachEglContext(){return true;}
 boolean initGLShaders(Context c){return true;}
 boolean initGLBuffers(){return true;}
 boolean checkGlErrors(String op){return false;}
 void detachEglContext(){}
 void dismiss(){mPrepared=false;}
 boolean draw(float level){draws++;return true;}
'''
suffix = '''
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
   ColorFadePrepareTest fade=new ColorFadePrepareTest();
   check(fade.prepare(new Context(),MODE_FADE));
   check(fade.mPrepared && fade.surfaces==1 && fade.eglCalls==0 && !fade.mCreatedResources);
   ColorFadePrepareTest fail=new ColorFadePrepareTest();fail.allowSurface=false;
   check(!fail.prepare(new Context(),MODE_FADE));check(!fail.mPrepared && fail.eglCalls==0);
   ColorFadePrepareTest crt=new ColorFadePrepareTest();
   check(crt.prepare(new Context(),MODE_COOL_DOWN));
   check(crt.mPrepared && crt.mCreatedResources && crt.eglCalls==3 && crt.draws==DEJANK_FRAMES);
   System.out.println("PASS: fade avoids EGL, allocation failure propagates, CRT preparation retained");
 }
}
'''
with tempfile.TemporaryDirectory(prefix='izumi-colorfade-') as tmp:
    p=Path(tmp)/'ColorFadePrepareTest.java';p.write_text(prefix+method+suffix)
    subprocess.run(['android/prebuilts/jdk/jdk11/linux-x86/bin/javac',str(p)],check=True)
    subprocess.run(['android/prebuilts/jdk/jdk11/linux-x86/bin/java','-cp',tmp,'ColorFadePrepareTest'],check=True)
