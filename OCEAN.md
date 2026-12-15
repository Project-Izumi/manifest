# Moto G7 Power (ocean) • Izumi Android 11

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
and Izumi artwork. Later S3 experiments and store additions are excluded.
A clean rebuild and hardware validation of this exact snapshot remain pending.
The legacy vendor and kernel security baselines remain incomplete.

The Motorola vendor tree comes from Materium-Devices. Proprietary files
retain their original ownership. The pinned revision contains 295 files
under ocean/proprietary and 720 under sdm632-common/proprietary. These were
compared byte for byte using Git blob IDs against the local checkout.
The device trees derive from Kasumi-Devices, the kernel from Materium-Devices
and the Motorola hardware and BSON projects from LineageOS.
