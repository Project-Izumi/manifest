# Moto G7 Power (ocean) • Izumi Android 11

Device maintainer — Airi Kozume

Use an empty directory with Git LFS and repo installed. The Ocean manifest
uses the pinned Izumi platform, omits Samsung device trees and selects
Motorola SDM632 hardware and vendor sources. No separate blob extraction
or local manifest is required.

```sh
repo init -u https://github.com/Project-Izumi/manifest -b izumi-11 -m ocean.xml --depth=1 --git-lfs --no-clone-bundle
repo sync -c --no-clone-bundle --no-tags -j6
python3 vendor/partner_gms/tools/fetch_apks.py --android-root .
source build/envsetup.sh
lunch izumi_ocean-userdebug
m -j8 otapackage
```

The OTA and recovery-as-boot image are under `out/target/product/ocean/`.
The device uses A/B slots. Keep build signing keys outside the checkout.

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

Keep the release keys outside the source tree. The official build requires
the matching Izumi signing identities. Run these commands from the Android
root after the sync and app preparation steps above.

```sh
export IZUMI_SIGNING_DIR="$HOME/.local/share/izumi-signing"
export LINEAGE_BUILDTYPE=OFFICIAL
source build/envsetup.sh
lunch izumi_ocean-userdebug
m -j8 target-files-package sign_target_files_apks ota_from_target_files avbtool
bash .repo/manifests/tools/ocean/sign.sh "$TARGET_FILES" "$NEW_OUTPUT_DIR"
```

Set TARGET_FILES to the new unsigned ZIP in
`$OUT/obj/PACKAGING/target_files_intermediates/` and NEW_OUTPUT_DIR to an
empty directory. Only distribute the signed OTA and matching boot image.
Back up personal data before switching from a test-key installation. The
Updater reads `updates/ocean.json`, which is empty until an OTA is offered.

## Branding

Ocean uses `izumi.dependencies` and `overlay-izumi`. The Settings keys and
the upstream vendor directory retain their internal names for compatibility.
The About page preserves project credits. The archived Kasumi manifest and
third-party READMEs document upstream projects. The Motorola kernel also
uses KASUMI as a cellular cipher name, unrelated to the distribution.
