#!/system/bin/sh
id
getprop sys.boot_completed
cat /proc/uptime
p=$(pidof bootanimation)
if [ -n "$p" ]; then
    for task in /proc/$p/task/*; do
        name=$(cat "$task/comm")
        echo "THREAD ${task##*/}: $name"
        cat "$task/wchan"
        case "$name" in
            BootAnimation|BootAudio)
                debuggerd -b "${task##*/}"
                ;;
        esac
    done
else
    echo "No bootanimation process (it may have finished)."
fi
getprop sys.boot_completed

if pidof bootanimation >/dev/null; then
id
for name in surfaceflinger android.hardware.graphics.composer@2.1-service; do
    p=$(pidof "$name")
    echo "PROCESS $name: $p"
    [ -n "$p" ] || continue
    for task in /proc/$p/task/*; do
        echo "THREAD ${task##*/}: $(cat "$task/comm")"
        cat "$task/wchan"
        timeout 12 debuggerd -b "${task##*/}"
    done
done
dumpsys -t 10 SurfaceFlinger

fi
