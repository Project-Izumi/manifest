#!/bin/bash
# Run from the Android source root with the unsigned target-files ZIP and output directory.
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
keys=${IZUMI_SIGNING_DIR:-$HOME/.local/share/izumi-signing}
python3 "$tools/verify-keys.py" "$keys"
input=$(realpath "${1:?target-files ZIP required}")
mkdir -p "${2:?output directory required}"
dest=$(realpath "$2")
host=$(realpath "${OUT_DIR:-out}/host/linux-x86")
export PATH="$host/bin:$PWD/prebuilts/jdk/jdk11/linux-x86/bin:$PATH"
export LD_LIBRARY_PATH="$host/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export TMPDIR="$dest/tmp"
mkdir -p "$TMPDIR"
version=$(unzip -p "$input" SYSTEM/build.prop | sed -n 's/^ro.lineage.version=//p')
[[ "$version" =~ ^[0-9.]+-Konata-[0-9]+-OFFICIAL-ocean$ ]] || { echo "Unexpected version $version"; exit 1; }
prefix="$dest/Izumi-$version"
signed="$prefix-target-files.zip"
ota="$prefix.zip"
[[ ! -e "$signed" && ! -e "$ota" ]] || { echo "Use a new output directory"; exit 1; }
args=(-o -d "$keys"
    -k "frameworks/base/packages/OsuLogin/certs/com.android.hotspot2.osulogin=$keys/com.android.hotspot2.osulogin"
    -k "frameworks/opt/net/wifi/service/resources-certs/com.android.wifi.resources=$keys/com.android.wifi.resources")
for module in adbd art.release cellbroadcast conscrypt extservices i18n ipsec media media.swcodec mediaprovider neuralnetworks os.statsd permission resolv runtime sdkext tethering tzdata vndk.current wifi; do
    name=com.android.$module
    key=${name%.release}
    args+=(-e "$name.apex=$keys/$key" --extra_apex_payload_key "$name.apex=$keys/payload/$key.pem")
done
"$host/bin/sign_target_files_apks" "${args[@]}" "$input" "$signed"
"$host/bin/ota_from_target_files" -k "$keys/releasekey" "$signed" "$ota"
unzip -p "$signed" IMAGES/boot.img > "$prefix-boot.img"
cd "$dest"
sha256sum "$(basename "$ota")" "$(basename "$prefix")-boot.img" > SHA256SUMS
