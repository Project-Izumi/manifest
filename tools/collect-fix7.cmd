@echo off
adb wait-for-device
adb shell id
adb shell "id; getenforce; getprop service.adb.root; getprop ro.adb.secure; getprop sys.boot_completed; getprop init.svc.zygote; getprop init.svc.surfaceflinger; getprop init.svc.vendor.health-hal-2-0; getprop init.svc.vendor.keymaster-3-0; getprop service.bootanim.exit; getprop ro.bootmode; getprop ro.boot.bootreason" > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix7-state.txt" 2>&1
for /f "delims=" %%P in ('adb shell pidof bootanimation') do adb shell debuggerd -b %%P > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix7-bootanim-stack.txt" 2>&1
adb logcat -b all -d -v threadtime > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix7-logcat.txt" 2>&1
adb shell dmesg > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix7-dmesg.txt" 2>&1
echo Diagnostics saved in the project folder.
