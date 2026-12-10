@echo off
setlocal
rem Project Izumi d2vzw diagnostics. Reads device state; does not flash or wipe.
rem Run from Windows Command Prompt with adb on PATH and one device connected.
adb get-state >nul 2>&1
if errorlevel 1 (
  echo ADB is not connected or authorized. Check adb devices first.
  exit /b 1
)
if exist izumi-diagnostics (
  echo Rename the existing izumi-diagnostics folder before collecting another run.
  exit /b 1
)
mkdir izumi-diagnostics
if errorlevel 1 exit /b 1
adb shell "getprop ro.bootloader; getprop gsm.version.baseband; getprop ro.build.display.id; getprop ro.build.version.security_patch; getprop ro.twrp.version; getprop sys.boot_completed; getenforce; cat /proc/version" > izumi-diagnostics\versions.txt 2>&1
adb logcat -b all -d > izumi-diagnostics\logcat.txt 2>&1
adb shell dmesg > izumi-diagnostics\dmesg.txt 2>&1
adb shell "cat /proc/partitions; cat /proc/mounts; ls -l /dev/block/platform/msm_sdcc.1/by-name" > izumi-diagnostics\storage.txt 2>&1
adb shell "cat /proc/swaps; cat /proc/meminfo; ls -l /dev/uio*; ls -l /sys/class/uio" > izumi-diagnostics\memory-uio.txt 2>&1
adb shell "getprop persist.sys.bootanim.play_sound; getprop init.svc.bootanim; getprop ro.boot.bootchg; getprop ro.bootmode" > izumi-diagnostics\startup-audio.txt 2>&1
adb shell dumpsys SurfaceFlinger > izumi-diagnostics\surfaceflinger.txt 2>&1
adb shell dumpsys media.audio_policy > izumi-diagnostics\audio-policy.txt 2>&1
adb shell cat /proc/last_kmsg > izumi-diagnostics\last_kmsg.txt 2>&1
adb pull /sys/fs/pstore izumi-diagnostics\pstore > izumi-diagnostics\pstore-pull.txt 2>&1
adb pull /tmp/recovery.log izumi-diagnostics\recovery.log > izumi-diagnostics\recovery-pull.txt 2>&1
echo Collected diagnostics in izumi-diagnostics.
echo Missing files or permission-denied messages can be normal for the current boot mode.
echo Review logs before sharing; ROM backups and EFS/NV are not collected.
endlocal
