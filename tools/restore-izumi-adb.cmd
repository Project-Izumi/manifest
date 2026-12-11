@echo off
if not exist "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\records\d2vzw-adb-authorized-keys.local" exit /b 1
adb shell getprop ro.twrp.version | findstr /r "[0-9]" >nul
if errorlevel 1 (
  echo Run this only in official TWRP after the planned reset.
  exit /b 1
)
adb shell cat /proc/mounts | findstr /c:" /data " >nul
if errorlevel 1 (
  echo Mount Data in TWRP first.
  exit /b 1
)
adb push "\\wsl.localhost\Ubuntu\home\peridot\project_izumi\records\d2vzw-adb-authorized-keys.local" /tmp/izumi-adb_keys
if errorlevel 1 exit /b 1
adb shell "mkdir -p /data/misc/adb && chown 1000:9998 /data/misc && chmod 1771 /data/misc && chcon u:object_r:system_data_file:s0 /data/misc && cp /tmp/izumi-adb_keys /data/misc/adb/adb_keys && chown 1000:2000 /data/misc/adb /data/misc/adb/adb_keys && chmod 2750 /data/misc/adb && chmod 640 /data/misc/adb/adb_keys && chcon u:object_r:adb_keys_file:s0 /data/misc/adb /data/misc/adb/adb_keys"
if errorlevel 1 (
  echo Restore incomplete. Keep the error output for diagnosis.
  exit /b 1
)
echo Previous authorized public keys restored. ADB authentication stays enabled.
