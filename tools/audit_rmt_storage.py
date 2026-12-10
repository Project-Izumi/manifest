#!/usr/bin/env python3
"""Audit the established d2 UIO daemon without mixing in MF1 private libraries."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workspace', type=Path, default=Path.cwd())
args = parser.parse_args()
root = args.workspace.resolve()
vendor = root / "sources/vendor-samsung/d2-common/proprietary"
program = vendor / "bin/rmt_storage"
product = root / "android/out/target/product/d2vzw/system"
visited = {}
missing_libraries = []


def symbols(path):
    output = subprocess.check_output(["readelf", "-W", "--dyn-syms", str(path)], text=True)
    defined, needed = set(), set()
    for line in output.splitlines():
        match = re.search(r"\b(GLOBAL|WEAK|LOCAL)\s+(?:DEFAULT|HIDDEN|PROTECTED|INTERNAL)\s+(\w+)\s+(\S+)", line)
        if not match:
            continue
        binding, index, name = match.groups()
        name = name.replace("@@", "@")
        if index == "UND" and binding == "GLOBAL":
            needed.add(name)
        elif index != "UND" and binding in ("GLOBAL", "WEAK"):
            defined.update((name, name.split("@")[0]))
    return defined, needed


queue = [program]
while queue:
    path = queue.pop(0)
    if path in visited:
        continue
    visited[path] = symbols(path)
    output = subprocess.check_output(["readelf", "-d", str(path)], text=True)
    for name in re.findall(r"Shared library: \[(.*?)\]", output):
        candidates = [product / "vendor/lib" / name, vendor / "vendor/lib" / name,
                      product / "lib" / name, vendor / "lib" / name]
        if name in ("libc.so", "libm.so", "libdl.so", "libstdc++.so"):
            module = name[:-3]
            candidates.append(root / "android/out/soong/.intermediates/bionic" / module /
                              module / "android_arm_armv7-a-neon_shared/unstripped" / name)
        if name == "libdl_android.so":
            candidates.append(root / "android/out/soong/.intermediates/bionic/libdl/libdl_android" /
                              "android_arm_armv7-a-neon_shared_com.android.runtime/unstripped" / name)
        provider = next((p for p in candidates if p.is_file()), None)
        if provider is None:
            missing_libraries.append({"consumer": str(path.relative_to(root)), "needed": name})
        else:
            queue.append(provider)

exports = set().union(*(v[0] for v in visited.values()))
binary = program.read_bytes()
report = {
    "upstream_commit": "5e518461e894dfe2444f112ad8321c0f2c473f4d",
    "donor": "deb-mob30x (established d2 LineageOS 14.1 daemon)",
    "sha256": hashlib.sha256(binary).hexdigest(),
    "contains_devmem_path": b"/dev/mem\0" in binary,
    "contains_uio_path": b"/dev/uio%d\0" in binary,
    "kernel_uio_region": {"name": "rmtfs", "start": "0x8fb00000", "size": "0x300000"},
    "dependency_files": sorted(str(p.relative_to(root)) for p in visited),
    "missing_libraries": missing_libraries,
    "unresolved_daemon_imports_including_symbol_versions": sorted(visited[program][1] - exports),
    "hardware_validated": False,
    "limitation": "Static dependency/export audit; does not prove linker namespaces, QMI ABI or MF1 modem behavior.",
}
destination = root / "records/firmware-audit/UIO-rmt-storage.json"
destination.write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
