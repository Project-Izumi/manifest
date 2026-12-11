@echo off
adb wait-for-device
adb shell id
adb logcat -b all -d -v threadtime > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix10-logcat.txt" 2>&1
adb shell "getprop; getenforce; cat /proc/uptime; ps -A" > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix10-state.txt" 2>&1
adb shell dmesg > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix10-dmesg.txt" 2>&1
adb shell dumpsys -t 8 power > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix10-power.txt" 2>&1
adb shell dumpsys -t 8 SurfaceFlinger > "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix10-display.txt" 2>&1
adb pull /data/tombstones "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\izumi-fix10-tombstones"
echo Fix10 diagnostics saved.
