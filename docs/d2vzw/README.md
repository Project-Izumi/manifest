# Galaxy S3 (d2vzw) — Izumi Android 11

Project Izumi is an independent Lucky Star-themed distribution based on Project
Kasumi and LineageOS 18.1. The initial target was SCH-I535 (`d2vzw`).
Original upstream licenses, contributors and Kasumi attribution are retained.
See [README.kasumi.mkdn](../upstream/README.kasumi.mkdn) for the original foundation documentation.

**boot-fix3 is the current ROM hardware-test candidate. The previous ROM reached
Android first-stage init but failed to find the system block-device link. The
new kernel fixes O_PATH/fstat discovery and integrates 39 further generic
compatibility/security commits after comparison with the S4 Android 11 kernel.
Use [BOOT-FIX3-TEST.txt](rom/fix3/BOOT-FIX3-TEST.txt) for the already-installed install-fix2 ROM, or [ROM-TEST.txt](rom/ROM-TEST.txt)
for a fresh installation. Izumi recovery failed hardware testing and is deferred;
retain the working official TWRP 3.6.2_9-0.**

The source-level security integration ledger is in [security-integration.json](../security/security-integration.json).
It distinguishes imported commits from build/runtime validation. The reported
SPL has not been raised. Kernel and proprietary-component coverage is incomplete.

## Acquire development sources

Install Google's repo tool and Git LFS, then in an empty directory:

```sh
repo init -u https://github.com/Project-Izumi/manifest -b izumi-11 --depth=1 --git-lfs --no-clone-bundle
repo sync -c --no-clone-bundle --no-tags -j6
```

All 873 source projects in the default manifest are pinned to exact commits in
[baseline.xml](../../baseline.xml). The original include structure is retained as [foundation.xml](../../foundation.xml) for
maintenance, with Izumi overrides in [snippets/izumi.xml](../../snippets/izumi.xml). This
is a source snapshot with successful compilation and package checks; physical
boot and hardware validation remain pending.

The lunch target is `izumi_d2vzw-userdebug`. Run `source build/envsetup.sh`,
`lunch izumi_d2vzw-userdebug`, then `m -j8 izumi`. The first complete build passed
on 2026-12-10. Runtime compatibility work prevents treating it as a supported ROM.

Kasumi's `reposync auto` and `play live` helpers were inspected. The former uses
force-sync and disables repo verification; the latter cleans by default and
uses twice the CPU count. Use explicit commands during development instead.

## Device constraints and defaults

- Confirmed hardware: unlocked I535VRALE6 bootloader and I535VRBMF1 modem.
  MF1 remains the HARD bootloader/full-stock firmware ceiling.
- Never bundle bootloader, modem, EFS/NV or provisioning writes.
- microG included; Google Play Services and bundled su excluded.
- Native bootanimation audio and persistent sound toggle are required, default
  on. The owner-supplied startup.wav is bundled in vendor/izumi. Native playback
  integration is present; hardware speaker routing remains unverified.
- Existing online Lucky Star artwork and simple geometric recovery stars;
  no ImageGen artwork.
- No archived WSL disk was accessed. This is independent of Project Kousaka.

Read [DEVICE-CONSTRAINTS.txt](hardware/DEVICE-CONSTRAINTS.txt) and [BOOT-FIX3-TEST.txt](rom/fix3/BOOT-FIX3-TEST.txt) before hardware work.
Recovery installation is separate: the ROM opts out of automatic recovery
replacement and rejects stale recovery installer payloads.

The boot-fix3 ROM ZIP is 629,044,871 bytes. CRC and whole-file development
signature checks passed. Only boot.img differs from install-fix2; all other ZIP
payloads, including the installer and system image data, are byte-identical.
The boot-only Odin TAR contains exactly boot.img (4,984,832 bytes), with
5,500,928 bytes of boot partition headroom. No recovery or firmware payload.
See [rom-boot-fix3-audit.json](rom/fix3/rom-boot-fix3-audit.json) and [boot-fix3-odin-audit.json](rom/fix3/boot-fix3-odin-audit.json) for checksums/evidence.

[JF-ANDROID11-COMPATIBILITY.txt](kernel/JF-ANDROID11-COMPATIBILITY.txt) and [jf-android11-compat-audit.json](kernel/jf-android11-compat-audit.json) classify the
reviewed upstream changes, record exact attribution, and explain larger deferred
features such as memfd. Host regressions and static policy/ABI checks passed;
boot-fix3 has not yet been validated on the phone. [HARDWARE-MATRIX.csv](hardware/HARDWARE-MATRIX.csv) records
actual results separately. [TWRP-SHIPPING-BASELINE.txt](recovery/TWRP-SHIPPING-BASELINE.txt) records the official
recovery's embedded configuration and source revisions for later investigation.

See [SECURITY-MAINTENANCE.txt](../security/SECURITY-MAINTENANCE.txt) and [tools](../../tools) for repeatable upstream integration.
Run maintenance tools from the workspace root, or pass `--workspace`.

The resolved snapshot excludes unneeded Android Studio/IDE checkouts and the
nested Kasumi manifest checkout. Platform build copyfiles/linkfiles are retained.
[tools/lock_manifest.py](../../tools/lock_manifest.py) combines a saved `repo manifest -r` export with the
canonical Izumi source commits; publish those commits before publishing the lock.
The build host here is Ubuntu 26.04/WSL2 with older ncurses compatibility libraries
and the Android-provided Python runtimes. Host adaptations are separate commits.

Build repairs include a packaged Android mke2fs configuration for APEX generation
(copied from system/extras/ext4_utils/mke2fs.conf), avoiding modern host defaults
unsupported by the Android toolchain. The unused legacy root/initlogo.rle copy
is removed; no SELinux check was disabled to work around its missing label.
The ARM WebView Git LFS object must be hydrated: its pinned APK is 98,976,335 bytes,
SHA256 e41069f9a959f2a79f2a5bbcf8db3a38b6d4dfd98f9b6df4990715fcc38fffba.
