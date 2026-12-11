#!/usr/bin/env python3
"""Check fix10 properties and mountpoint labels in the actual sparse system image."""
import json
import hashlib
import io
import zipfile
from PIL import Image
from pathlib import Path
import subprocess
import tempfile

root = Path.cwd()
product = root / 'android/out/target/product/d2vzw'
system = product / 'obj/PACKAGING/target_files_intermediates/izumi_d2vzw-target_files-eng.peridot/IMAGES/system.img'
record = {'hardware_validated': False, 'mountpoints': {}}
with tempfile.TemporaryDirectory(prefix='izumi-fix10-') as temp:
    raw = Path(temp) / 'system.raw'
    subprocess.run([str(root / 'android/out/host/linux-x86/bin/simg2img'), str(system), str(raw)], check=True)
    def read(command):
        return subprocess.run(['debugfs', '-R', command, str(raw)], check=True, capture_output=True, text=True).stdout
    for name, label in [('efs', 'efs_file'), ('persist', 'persist_file'), ('firmware-mdm', 'firmware_file')]:
        stat = read('stat /' + name)
        assert 'Type: directory' in stat, stat
        assert 'u:object_r:' + label + ':s0' in stat, stat
        record['mountpoints'][name] = label
    props = '\n'.join(read('cat ' + name) for name in ['/system/build.prop', '/system/product/build.prop', '/default.prop'])
    assert 'ro.surface_flinger.supports_background_blur=1' not in props
    assert 'debug.sf.disable_backpressure=1' in props
    assert 'ro.adb.secure=1' in props
    assert 'ro.debuggable=1' in props and 'ro.debuggable=0' not in props
    assert 'persist.sys.usb.config=adb' in props
    usb = read('cat /init.qcom.usb.rc')
    assert 'mount functionfs adb /dev/usb-ffs/adb uid=2000,gid=2000' in usb
    assert 'setprop sys.usb.ffs.aio_compat 1' in usb
    assert 'setprop ro.adb.nonblocking_ffs false' in usb
    service = read('cat /system/vendor/etc/init/vndservicemanager.rc')
    assert 'service vndservicemanager /vendor/bin/vndservicemanager /dev/vndbinder' in service
    binary = Path(temp) / 'vndservicemanager'
    read('dump /system/vendor/bin/vndservicemanager ' + str(binary))
    assert binary.read_bytes().startswith(b'\x7fELF')
    assert binary.read_bytes() == (product / 'system/vendor/bin/vndservicemanager').read_bytes()
    contexts = read('cat /system/vendor/etc/selinux/vendor_file_contexts')
    import re
    for node in ['mpu', 'mpuirq', 'timerirq']:
        assert re.search(r'^/dev/' + node + r'\s+u:object_r:sensors_device:s0$', contexts, re.M), node
    vndcontexts = read('cat /system/vendor/etc/selinux/vndservice_contexts')
    assert re.search(r'^display\.qservice\s+u:object_r:qdisplay_service:s0$', vndcontexts, re.M)
    record.update(vndservicemanager_packaged=True, sensor_labels_verified=True, qservice_context_verified=True)
    import zipfile
    animation = Path(temp) / 'bootanimation.zip'
    read('dump /system/media/bootanimation.zip ' + str(animation))
    assert animation.read_bytes() == Path('sources/vendor-izumi/media/bootanimation.zip').read_bytes()
    with zipfile.ZipFile(animation) as z:
        assert z.read('desc.txt') == b'720 1280 12\np 0 0 part0\n'
        assert z.read('part0/audio.wav') == Path('sources/vendor-izumi/media/startup.wav').read_bytes()
    art = Path(temp) / 'libart.so'
    read('dump /system/apex/com.android.art.release/lib/libart.so ' + str(art))
    assert art.read_bytes() == (product / 'system/apex/com.android.art.release/lib/libart.so').read_bytes()
    assert b'Failed to create ashmem JIT cache: ' in art.read_bytes()
    record.update(fullscreen_canvas=True, original_audio=True, rebuilt_art_in_image=True)
    debug_rc = read('cat /system/etc/init/init.izumi-debug.rc')
    assert 'on early-init && property:ro.debuggable=1' in debug_rc
    assert 'setprop service.adb.root 1' in debug_rc
    assert 'ro.adb.secure=0' not in props and 'ro.secure=1' in props
    for module, label in [('android.hardware.health@2.0-service.d2', 'hal_health_default_exec'), ('android.hardware.keymaster@3.0-service', 'hal_keymaster_default_exec'), ('android.hardware.sensors@1.0-service.d2', 'hal_sensors_default_exec')]:
        stat = read('ea_get /system/vendor/bin/hw/' + module + ' security.selinux')
        assert 'u:object_r:' + label + ':s0' in stat, stat
        rc = read('cat /system/vendor/etc/init/' + module + '.rc')
        assert '/vendor/bin/hw/' + module in rc, rc
    manifest = read('cat /system/vendor/etc/vintf/manifest.xml')
    assert 'android.hardware.keymaster' in manifest and 'IKeymasterDevice' in manifest
    health = read('cat /system/vendor/etc/vintf/manifest/android.hardware.health@2.0-service.d2.xml')
    assert 'android.hardware.health' in health and 'IHealth' in health
    assert 'Type: regular' in read('stat /system/vendor/lib/hw/android.hardware.keymaster@3.0-impl.so')
    assert 'Inode:' not in read('stat /system/vendor/bin/hw/android.hardware.sensors@1.0-service')
    assert 'Inode:' not in read('stat /system/vendor/etc/init/android.hardware.sensors@1.0-service.rc')
    hwui = Path(temp) / 'libhwui.so'
    read('dump /system/lib/libhwui.so ' + str(hwui))
    assert hwui.read_bytes() == (product / 'system/lib/libhwui.so').read_bytes()
    assert b'Retrying legacy linear EGL surface after EGL_BAD_ATTRIBUTE' in hwui.read_bytes()
    assert 'ro.izumi.legacy_early_suspend=true' in props
    contexts = read('cat /system/vendor/etc/selinux/vendor_property_contexts')
    assert 'ro.izumi.legacy_early_suspend' in contexts
    service = Path(temp) / 'suspend-service'
    read('dump /system/bin/hw/android.system.suspend@1.0-service ' + str(service))
    assert service.read_bytes() == (product / 'system/bin/hw/android.system.suspend@1.0-service').read_bytes()
    assert b'failed to resume legacy early-suspend framebuffer' in service.read_bytes()
    assert 'Inode:' not in read('stat /system/product/app/Backgrounds/Backgrounds.apk')
    expected = Image.open(root / 'sources/vendor-izumi/media/konata.png').convert('RGBA')
    pixels = hashlib.sha256(expected.tobytes()).digest()
    for relative, suffix in [
            ('framework/framework-res.apk', '/default_wallpaper.png'),
            ('system_ext/priv-app/LineageSetupWizard/LineageSetupWizard.apk', '/logo.png'),
            ('product/app/IzumiWallpapers/IzumiWallpapers.apk', '/konata_stars.png')]:
        apk = Path(temp) / Path(relative).name
        read('dump /system/' + relative + ' ' + str(apk))
        assert apk.read_bytes() == (product / 'system' / relative).read_bytes()
        with zipfile.ZipFile(apk) as archive:
            names = [n for n in archive.namelist() if n.endswith(suffix)]
            assert names
            for name in names:
                image = Image.open(io.BytesIO(archive.read(name))).convert('RGBA')
                assert hashlib.sha256(image.tobytes()).digest() == pixels
            if 'IzumiWallpapers' in relative:
                assert len([n for n in archive.namelist() if n.startswith('res/drawable')]) == 2
        if 'SetupWizard' in relative:
            resources = subprocess.check_output([str(root / 'android/out/host/linux-x86/bin/aapt2'),
                                                 'dump', 'resources', str(apk)], text=True)
            assert '"Project Izumi"' in resources
    for relative in ['framework/services.jar', 'framework/oat/arm/services.odex',
                     'framework/oat/arm/services.vdex', 'framework/framework.jar',
                     'framework/arm/boot-framework.oat']:
        compiled = Path(temp) / ('verified-' + Path(relative).name)
        read('dump /system/' + relative + ' ' + str(compiled))
        assert hashlib.sha256(compiled.read_bytes()).digest() == hashlib.sha256(
                (product / 'system' / relative).read_bytes()).digest()
    record['rebuilt_framework_and_services_verified'] = True
    record.update(legacy_suspend_opt_in=True, legacy_suspend_binary_verified=True,
                  izumi_setup_branding=True, izumi_default_wallpapers=True,
                  izumi_picker_collection=True, superseded_backgrounds_absent=True)
    record.update(legacy_egl_fallback_packaged=True, present_backpressure_disabled=True)
    record.update(debuggable_verified=True, legacy_sensor_adapter_packaged=True, adb_root_debug_init=True, health_service_packaged=True, keymaster_service_packaged=True)
    record.update(blur_opt_out=True, adb_authenticated=True, adb_debug_default=True, functionfs_init=True)
symbols = (product / 'obj/KERNEL_OBJ/System.map').read_text()
assert all(name in symbols for name in [' ffs_function_init', ' ffs_function_bind_config', ' ffs_function_enable'])
record['functionfs_kernel_symbols'] = True
Path('records/fix10-image-validation.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
