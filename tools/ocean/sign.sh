#!/bin/bash
# Run from the Android source root with the unsigned target-files ZIP and output directory.
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
keys=$(realpath "${IZUMI_SIGNING_DIR:-$HOME/.local/share/izumi-signing}")
python3 "$tools/verify-keys.py" "$keys"
input=$(realpath "${1:?target-files ZIP required}")
mkdir -p "${2:?output directory required}"
dest=$(realpath "$2")
host=$(realpath "${OUT_DIR:-out}/host/linux-x86")
export PATH="$host/bin:$(realpath "${OUT_DIR:-out}/soong/host/linux-x86/bin"):$PWD/prebuilts/jdk/jdk11/linux-x86/bin:$PATH"
export LD_LIBRARY_PATH="$host/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export TMPDIR="$dest/tmp"
mkdir -p "$TMPDIR"
version=$(unzip -p "$input" SYSTEM/build.prop | sed -n 's/^ro.lineage.version=//p')
[[ "$version" =~ ^[0-9.]+-Konata-[0-9]+-OFFICIAL-ocean$ ]] || { echo "Unexpected version $version"; exit 1; }
prefix="$dest/Izumi-$version"
signed="$prefix-target-files.zip"
ota="$prefix.zip"
[[ ! -e "$signed" && ! -e "$ota" ]] || { echo "Use a new output directory"; exit 1; }
# Android 11 ZipWrite temporarily changes the certificate mode and mtime.
# Give it a disposable public copy. Private key files stay in the key store.
stage=$(mktemp -d out/izumi-cert.XXXXXXXX)
trap 'unlink "$stage/releasekey.pk8" 2>/dev/null || true' EXIT
cp "$keys/releasekey.x509.pem" "$stage/releasekey.x509.pem"
ln -s "$keys/releasekey.pk8" "$stage/releasekey.pk8"
args=(-o -d "$keys"
    -k "build/make/target/product/security/testkey=$stage/releasekey"
    -k "build/make/target/product/security/devkey=$stage/releasekey"
    -k "frameworks/base/packages/OsuLogin/certs/com.android.hotspot2.osulogin=$keys/com.android.hotspot2.osulogin"
    -k "frameworks/opt/net/wifi/service/resources-certs/com.android.wifi.resources=$keys/com.android.wifi.resources")
for module in adbd art.release cellbroadcast conscrypt extservices i18n ipsec media media.swcodec mediaprovider neuralnetworks os.statsd permission resolv runtime sdkext tethering tzdata vndk.current wifi; do
    name=com.android.$module
    key=${name%.release}
    args+=(-e "$name.apex=$keys/$key" --extra_apex_payload_key "$name.apex=$keys/payload/$key.pem")
done
"$host/bin/sign_target_files_apks" "${args[@]}" "$input" "$signed"
"$host/bin/ota_from_target_files" -k "$stage/releasekey" "$signed" "$ota"
unzip -p "$signed" IMAGES/boot.img > "$prefix-boot.img"
(cd "$dest" && sha256sum "$(basename "$ota")" "$(basename "$prefix")-boot.img" > SHA256SUMS)
