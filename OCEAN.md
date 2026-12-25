# Moto G7 Power (ocean) • Izumi Android 11

Device maintainer — Airi Kozume

Follow the [LineageOS Ocean build guide](https://wiki.lineageos.org/devices/ocean/build/) for the Linux host, repo launcher, Git LFS and Android 11 host dependencies. Izumi uses the LineageOS 18.1 platform and its own manifest and product name.

### First checkout

```bash
mkdir -p ~/android/lineage
cd ~/android/lineage
repo init -u https://github.com/Project-Izumi/manifest -b izumi-11-ocean --git-lfs --no-clone-bundle
repo sync
```

The Ocean branch defaults to the Ocean manifest. Sync populates the Motorola device and vendor trees, Fenrir, IzumiSU, and the pinned partner app APKs and JNI libraries. A phone is optional for compiling. On older branches RenderScript uses the ncurses 5 ABI. Debian builders need the amd64 libncurses5 and libtinfo5 runtime packages; install host packages through the operating system.

### Build

```bash
cd ~/android/lineage
source build/envsetup.sh
breakfast ocean
croot
brunch ocean
cd "$OUT"
```

Use `lunch izumi_ocean-userdebug` for explicit target selection. Plain brunch builds an UNOFFICIAL userdebug package. The resulting Izumi ZIP and recovery-as-boot image (`boot.img`) live in `out/target/product/ocean/`. Re-enter the environment in each fresh shell. Use `repo status` to inspect local edits before syncing updates. Use `repo start <topic> <project-path>` for development and update the relevant revision in `ocean.xml` when promoting a component commit.

## Ocean release branch

This branch starts a new signing identity. Do not publish these OTAs as
updates to previous official or test-key installations. The izumi-11
branch retains the historical certificate fingerprints. Back up data
before migration. No in-place migration has been verified.

The manifest pins Fenrir and Project-Izumi/IzumiSU separately. The driver
is enabled by default and uses the IzumiSU Manager release certificate.
Global SELinux enforcement remains enabled. The privileged ksu domain
is permissive. Install only trusted modules. The signed ROM requires
its own device testing, separate from the candidate 6 boot checkpoint.

## Ocean maintenance update · 2026-12-15

Ocean now uses the Izumi TelephonyProvider fork. The provider checks for
APN file changes even when a maintenance build retains its Android build ID.
Assurance Wireless SIMs matching 310240 and GID1 1A53 select carrier ID
2433, four dedicated APNs and the Assurance Wireless display name.

Wi-Fi calling worked on the tested Assurance line in airplane mode with
Wi-Fi enabled. The signed CarrierConfig update also displayed Assurance
Wireless Wi-Fi after reboot. Cellular MMS worked. MMS over Wi-Fi failed
on this line and remains unsupported for this release.

The SDM632 updates include the matching CNE components and SELinux rules,
FSG path aliases, boot control write synchronization, brightness conversion,
Wi-Fi band selection and earlier NFC property setup for XT1955-7.

## Snapshot scope

The owner reports stable daily use, including modem, calls and data on the
unlocked T-Mobile model with final stock firmware. The exact installed build
ID was not recorded. This source snapshot includes the silent boot animation
and Izumi artwork. The launcher is unmodified LineageOS 18.1 Trebuchet at 63f2e824. F-Droid and Aurora Store are included alongside microG.
The OFFICIAL userdebug target-files build passed in the existing workspace.
The inherited vendor build environment exports `SKIP_ABI_CHECKS=true`.
A fresh sync and hardware validation of this exact snapshot remain pending.
The legacy vendor and kernel security baselines remain incomplete.

The Motorola vendor tree comes from Materium-Devices. Proprietary files
retain their original ownership. The pinned revision contains 295 files
under ocean/proprietary and 720 under sdm632-common/proprietary. These were
compared byte for byte using Git blob IDs against the local checkout.
The device trees derive from Kasumi-Devices, the kernel from Materium-Devices
and the Motorola hardware and BSON projects from LineageOS.

## Signing an official userdebug build

Release signing is separate from development builds. Keep the established ROM signing keys outside the checkout. Match the public certificates and APEX keys to the checked-in pins in `tools/ocean/IZUMI-PUBLIC-FINGERPRINTS.txt`. The Manager keystore is independent.

From the Android root in a fresh Bash shell, build the official target files and host release tools:

```bash
export IZUMI_SIGNING_DIR="$HOME/.android-certs/izumi"
export LINEAGE_BUILDTYPE=OFFICIAL
source build/envsetup.sh
brunch ocean
```

Use Android’s host release tools directly for signing. Pick the target-files ZIP from this build and a fresh release directory. The example expects exactly one unsigned ZIP matching the product in the target-files output directory.

```bash
keys="$IZUMI_SIGNING_DIR"
host="$ANDROID_HOST_OUT"
export PATH="$host/bin:$ANDROID_BUILD_TOP/prebuilts/build-tools/path/linux-x86:$PATH"
unsigned=( "$OUT"/obj/PACKAGING/target_files_intermediates/izumi_ocean-target_files-*.zip )
release=$(mktemp -d "$HOME/ocean-release.XXXXXX")
public=$(mktemp -d)
cp "$keys/releasekey.x509.pem" "$public/releasekey.x509.pem"
ln -s "$keys/releasekey.pk8" "$public/releasekey.pk8"
```

Android 11’s ZIP writer adjusts certificate metadata. The temporary public certificate above keeps those changes away from the original. The 20 platform APEXes use separate APK and payload signing keys. Build their releasetools arguments from the checked-in package list:

```bash
apex_args=()
while read -r package; do
    key="$keys/apex/${package%.apex}"
    apex_args+=( -e "$package=$key" --extra_apex_payload_key "$package=$key.pem" )
done < .repo/manifests/tools/ocean/apex-packages.txt

version=$(get_build_var LINEAGE_VERSION)
prefix="$release/Izumi-$version"
test "${#unsigned[@]}" -eq 1 && test -f "${unsigned[0]}" &&
"$host/bin/sign_target_files_apks" -o -d "$keys" \
    -k "build/make/target/product/security/testkey=$public/releasekey" \
    -k "build/make/target/product/security/devkey=$public/releasekey" \
    -k "frameworks/base/packages/OsuLogin/certs/com.android.hotspot2.osulogin=$keys/com.android.hotspot2.osulogin" \
    -k "frameworks/opt/net/wifi/service/resources-certs/com.android.wifi.resources=$keys/com.android.wifi.resources" \
    "${apex_args[@]}" "${unsigned[0]}" "$prefix-target-files.zip" &&
"$host/bin/ota_from_target_files" -k "$public/releasekey" "$prefix-target-files.zip" "$prefix.zip" &&
unzip -p "$prefix-target-files.zip" IMAGES/boot.img > "$prefix-boot.img"
unlink "$public/releasekey.pk8"
```

Keep the release ZIP and its matching recovery-as-boot image. The updater feed is managed separately.

## Branding

Ocean uses `izumi.dependencies` and `overlay-izumi`. The Settings keys and
the upstream vendor directory retain their internal names for compatibility.
The About page preserves project credits. The archived Kasumi manifest and
third-party READMEs document upstream projects. The Motorola kernel also
uses KASUMI as a cellular cipher name, unrelated to the distribution.
