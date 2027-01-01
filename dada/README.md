# Xiaomi 15 (`dada`) — SUSFS kernels for LineageOS 24.0

Community GKI kernels for the unofficial LineageOS 24.0 (Android 17) ROM for the
Xiaomi 15 (`dada`), built from the ROM's own kernel source with **SUSFS v2.4.0**
(root hiding) compiled in. Two variants are provided:

| Variant | Root inside kernel | Manager app | SUSFS userspace |
|---|---|---|---|
| **SukiSU** (`boot-sukisu-…img`, `AnyKernel3-sukisu-…zip`) | SukiSU Nova `builtin` @ `c776d8ab` (reports 35207, UAPI 7) | SukiSU Nova Manager v3.0.1 / 35203 (UAPI 7) | built into the Manager (SUSFS page) — no extra module |
| **KernelSU** (`boot-susfs-…img`, `AnyKernel3-susfs-…zip`) | official KernelSU @ `a142d896` (32777, UAPI 7) | official KernelSU v3.3.2 APK (32767, UAPI 7) | upstream SUSFS module v2.4.0 **or** sidex15 module (WebUI) |

Only `boot` changes; `vendor_boot`, `init_boot`, `dtbo`, `vendor_dlkm` and
`system_dlkm` stay stock. Stock modules are not rebuilt — the kernel is built from
the same source commit, compiler and config as the ROM kernel, and every ROM module's
symbol CRC is audited against it (0 mismatches).

> ⚠️ **Match the kernel to your ROM build.** Each release is built for one ROM build
> and kernel release (see the table below). A kernel built for another ROM build has
> not been audited against that build's modules and is not supported. The built-in
> LineageOS Updater **overwrites `boot`** on every ROM update, and incremental ROM
> OTAs may refuse to install while `boot` is modified — after updating the ROM,
> flash the kernel release matching the new ROM build.

## Supported ROM builds

| ROM build | Stock kernel release | Kernel release | Status |
|---|---|---|---|
| `24.0-20261230-UNOFFICIAL-dada` | `6.6.164-4k-gb6a1f426c597` | `6.6.164-4k-gb6a1f426c597` | **current** — [release `dada-24.0-20261230`](../../releases/tag/dada-24.0-20261230) |
| `24.0-20261207-UNOFFICIAL-dada` | `6.6.163-4k-gade50dd9b8c1` | `6.6.163-4k-gade50dd9b8c1` | [release `dada-24.0-20261207`](../../releases/tag/dada-24.0-20261207) |

Each release contains:

* `boot-<variant>-<release>.img` — complete 96 MiB `boot` partition image (Android
  header v4, raw kernel payload, AVB footer + chained vbmeta signed with the ROM's
  test key `testkey_rsa4096.pem`, matching the stock boot image's rollback index and
  boot properties).
* `AnyKernel3-<variant>-<release>.zip` — the same complete `boot.img`, packaged for
  on-device flashing (writes the whole `boot` partition and verifies size + SHA-256
  after flashing). The zip is 100% self-contained; no network access on device.
* `Image-<variant>-<release>`, `kernel-<variant>-<release>.config`, `SHA256SUMS`,
  `build-info.txt`, `kmi-audit-*.txt`, `kallsyms-audit-*.txt`, `boot-img-info-*.txt`.
* `update-<variant>.json` — KernelFlasher/FKM-format update metadata.

## Install / update

**First time:** back up the stock boot image of the slot you are on. You can fetch the
stock `boot.img` for your ROM build from the ROM download page
(<https://dl.ilovekt.com/lineage/dada/vanilla/>), or dump your own:

```bash
adb reboot bootloader
fastboot getvar current-slot                 # a or b
fastboot fetch boot boot_stock.img           # optional backup of what is on the phone
```

### Option 1 — SukiSU Manager (AnyKernel3, on-device)

1. Install **SukiSU Nova Manager v3.0.1 / 35203** (UAPI 7) from the project's
   releases (Forgejo `git.nya.shirkneko.top:20003/shirkneko/SukiSU`, mirrored on
   GitHub `SukiSU-Nova/SukiSU-Nova`). Do **not** use v3.0.0/35000: its userspace is
   UAPI 6 and the Manager will show "Manager update required".
2. Reboot once so the kernel is active, then in the Manager flash
   `AnyKernel3-sukisu-<release>.zip`.
   * Normal update: flash to the **active slot**.
   * Only if you have just staged a LineageOS ROM OTA and have **not rebooted yet**:
     flash to the **inactive slot** before rebooting, so the new ROM boots with this
     kernel.
3. Configure SUSFS in the Manager's SUSFS page (stored in
   `/data/adb/ksu/susfs_config`, auto-start module `/data/adb/modules/susfs_manager`).
   Do not install the sidex15/upstream SUSFS module alongside SukiSU's own management.

### Option 2 — KernelFlasher / ReKernelFlasher (AnyKernel3 or raw boot.img)

Works for both variants and for official KernelSU, which cannot flash kernels itself:

1. Install KernelFlasher (or a maintained fork such as ReKernelFlasher) — root is required.
2. Back up the current `boot` partition in the app.
3. Flash `AnyKernel3-<variant>-<release>.zip` or `boot-<variant>-<release>.img`
   (`Flash partition image → boot`). Use the active slot for a normal update; inactive
   slot only after a staged ROM OTA before rebooting.
4. Verify the file's SHA-256 against `SHA256SUMS` before flashing (KernelFlasher's
   "Check for updates" does not verify hashes).
5. For the official KernelSU variant: install the official KernelSU v3.3.2 Manager
   and one SUSFS userspace module (see below).

### Option 3 — fastboot (from a computer)

```bash
adb reboot bootloader
fastboot getvar current-slot
fastboot flash boot_a boot-sukisu-<release>.img    # or boot-susfs-…img; use boot_b if slot is b
fastboot reboot
```

Never flash the raw `Image-*` file. Never pass `--disable-verity
--disable-verification` or flash `vbmeta`, `init_boot`, `vendor_boot` or `dtbo`.

### Rollback

Flash the stock `boot.img` of your ROM build back to the same slot:

```bash
fastboot flash boot_a lineage-24.0-<rom-build>-UNOFFICIAL-dada-boot.img
```

If Android does not boot, hold Power to return to fastboot and flash the stock boot image.

### Official KernelSU + SUSFS userspace (KernelSU variant only)

1. Install the official KernelSU Manager v3.3.2 (build 32767, UAPI 7).
2. Install **one** SUSFS userspace module in the Manager:
   * upstream demo module (`susfs4ksu` `ksu_module_susfs`, v2.4.0), or
   * sidex15 module `ksu_module_susfs` (R28, WebUI/persistent config).
   Do not install both (same module id `susfs4ksu`).
3. Verify from a root shell:

```sh
/data/adb/ksu/bin/ksu_susfs show version           # v2.4.0
/data/adb/ksu/bin/ksu_susfs show variant           # GKI
/data/adb/ksu/bin/ksu_susfs show enabled_features  # CONFIG_KSU_SUSFS_* list
```

### Update notifications

Add this URL once in KernelFlasher / ReKernelFlasher / FKM (manual "Check for
updates"; it does not auto-flash and does not verify `sha1`):

* SukiSU: `https://raw.githubusercontent.com/AWl7706/android_kernel_xiaomi_sm8750/dada-susfs/dada/update/sukisu.json`
* KernelSU: `https://raw.githubusercontent.com/AWl7706/android_kernel_xiaomi_sm8750/dada-susfs/dada/update/susfs.json`

The LineageOS built-in Updater only installs full/incremental ROM zips from its
`lineage.updater.uri` server and cannot install kernel-only updates.

## What is inside

SUSFS v2.4.0 (`simonpunk/susfs4ksu` branch `gki-android15-6.6`, commit `07b2a144`)
applied to the ROM kernel tree, with all features enabled:

`CONFIG_KSU_SUSFS`, `SUS_PATH`, `SUS_MOUNT`, `SUS_KSTAT`, `SPOOF_UNAME`,
`SPOOF_CMDLINE_OR_BOOTCONFIG`, `OPEN_REDIRECT`, `SUS_MAP`, `PRIORITY_UID_FILTER`,
`ENABLE_LOG`, `HIDE_KSU_SUSFS_SYMBOLS` (plus `SUSFS_INLINE_HOOK` on the SukiSU tree).

Local changes on top of the upstream SUSFS patch:

* **Rebase for 6.6.163 / 6.6.164**: two hunks need context fuzz and were reviewed:
  * `fs/namespace.c` `clone_mnt()`: added after the line that also clears the newer
    `MNT_UMOUNT` flag;
  * `fs/stat.c` `vfs_getattr_nosec()`: added after the newer `STATX_ATTR_VERITY` block.
* **Kallsyms hardening** (`patches/` history / `scripts/kallsyms.c`): upstream's
  kallsyms hide list is an exact-match snapshot and leaves a few `ksu_`/`susfs_`
  names visible on this build (and ~138 on SukiSU). Prefix matching for `ksu_`,
  `susfs_`, `__ksu_`, `__kcfi_typeid_ksu`, `__kcfi_typeid_susfs` and
  `__initcall__kmod_kernelsu__` is added, so the generated kallsyms table has 0
  residual names.
* **Exact stock release string**: the kernel is pinned to the stock ROM kernel's
  `uname -r` / vermagic (e.g. `6.6.164-4k-gb6a1f426c597`) so modules whose vermagic
  contains the release string remain compatible.
* **KernelSU / SukiSU wiring**: `drivers/kernelsu` is linked at build time to a
  pinned KernelSU/SukiSU checkout (`KernelSU/`); `drivers/Kconfig` and
  `drivers/Makefile` contain the standard entries. The KernelSU-side SUSFS patch
  (`10_enable_susfs_for_ksu.patch`) is applied to the official KernelSU checkout at
  build time; SukiSU's `builtin` tree already has it.
* **Config fragments**: `arch/arm64/configs/vendor/xiaomi/dada-sukisu.config` and
  `dada-susfs.config`, merged after the stock `gki_defconfig` + `sun_perf.config` +
  `sm8750.config` + `dada.config` exactly like the LineageOS ROM build.

No stock KMI, allocator, scheduler, security or debugging option is changed (the
stock ROM kernel is a KASAN/KFENCE/UBSAN build and these kernels keep that parity).

## Building from source

Requirements: Linux x86_64 (Ubuntu 24.04 container/distrobox recommended), `git`,
`build-essential`, `bc bison flex libssl-dev libelf-dev libncurses-dev dwarves
cpio kmod rsync zip unzip python3 device-tree-compiler zstd lz4`, about 15 GB disk
and 16 GB RAM, plus AOSP clang **r596125** (the compiler the stock ROM kernel was
built with):

```bash
# AOSP clang r596125 (Android 15071444, clang 22.0.2), ~1.1 GB tar.gz
mkdir -p ~/toolchains && cd ~/toolchains
curl -fL -o clang.tar.gz \
  'https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/refs/heads/android17-release/clang-r596125.tar.gz'
mkdir -p clang-r596125 && tar -xzf clang.tar.gz -C clang-r596125
```

Build (inside the kernel checkout on branch `dada-susfs`; a path without spaces is
required by Kbuild):

```bash
# stock boot.img of the ROM build you are targeting (supplies uname -r + AVB params)
STOCK_BOOT=lineage-24.0-20261230-UNOFFICIAL-dada-boot.img

VARIANT=sukisu STOCK_BOOT=$STOCK_BOOT CLANG_DIR=~/toolchains/clang-r596125 bash dada/build.sh
VARIANT=susfs  STOCK_BOOT=$STOCK_BOOT CLANG_DIR=~/toolchains/clang-r596125 bash dada/build.sh

# optional AnyKernel3 zips
REL=6.6.164-4k-gb6a1f426c597
bash dada/tools/make_anykernel3.sh sukisu dist/boot-sukisu-$REL.img $REL dist/AnyKernel3-sukisu-$REL.zip
bash dada/tools/make_anykernel3.sh susfs  dist/boot-susfs-$REL.img  $REL dist/AnyKernel3-susfs-$REL.zip
```

`dada/build.sh` fetches the pinned third-party sources into `.dada-src/`:

| Component | Source | Commit |
|---|---|---|
| SUSFS | `gitlab.com/simonpunk/susfs4ksu` (`gki-android15-6.6`) | `07b2a14499589df95de0cec1acb9d65054ba118e` (v2.4.0) |
| SukiSU Nova | `github.com/SukiSU-Nova/SukiSU-Nova` (`builtin`) | `c776d8abddc2e67a4cfed5f2b6acff0f6869ada1` |
| KernelSU | `github.com/tiann/KernelSU` | `a142d89611cdc1accbb633da050fee30673f4a2b` |

`dada/tools/` also contains the AVB repacker (`repack_boot.py`, reproduces the stock
boot image byte-for-byte as a self-test), the stock-module KMI/CRC audit
(`check_module_crcs.py`), kallsyms decoder (`check_kallsyms_hide.py`) and boot image
inspector. For the module audit, extract the stock `.ko` files from the ROM's
`vendor_dlkm.img`, `system_dlkm.img` and `vendor_boot` ramdisk and pass their list
with the build's `out-<variant>/vmlinux.symvers`.

Maintenance for a new ROM build: fetch upstream `lineage-24.0`, rebase the
`dada-susfs` branch onto it, re-check the two SUSFS context hunks, bump the pinned
KernelSU/SukiSU/SUSFS commits if desired, run `dada/build.sh` with the new stock
`boot.img`, audit, tag a release.

## Repository layout

```
arch/arm64/configs/gki_defconfig …       kernel tree (LineageOS/Qualcomm + SUSFS changes)
fs/susfs.c, include/linux/susfs*.h       SUSFS kernel code (GPL-3.0, from susfs4ksu)
dada/README.md                           this file
dada/build.sh                            build one variant (Image + boot.img + checksums)
dada/tools/                              repack/AVB, audits, stock info, AnyKernel3 maker
dada/tools/avb/                          LineageOS avbtool.py (1.4.0) + AOSP testkey_rsa4096.pem
dada/update/                             KernelFlasher/FKM update JSON (sukisu.json, susfs.json)
dada/THIRD_PARTY_NOTICES.md              licenses and provenance
dada/patches/                            reference copies of the local patch set
.github/workflows/dada-kernel.yml        manual GitHub Actions build + release workflow
```

## Verification performed for each release

* 918 stock modules (`vendor_dlkm` + `system_dlkm` + `vendor_boot` ramdisk) checked
  against the built kernel's `vmlinux.symvers`: 39,864 symbol references, **0 CRC
  mismatches**.
* 0 `ksu_*`/`susfs_*` names remain in the decoded kallsyms table.
* boot image header identical to the stock image except `kernel_size`; payload
  identical to `Image-*`; size exactly 100,663,296 bytes; `avbtool verify_image` OK
  (footer signature, embedded key, hash descriptor, boot props).
* kernel release equals the stock release (`uname -r` check).
* `build-info.txt` in each release records source/component commits, hashes, toolchain
  and audit summaries.

On-device checks after flashing: `uname -r` equals the release, `/proc/config.gz`
shows `CONFIG_KSU=y` / `CONFIG_KSU_SUSFS=y`, root works, `dmesg` has no module
load/vermagic/CRC errors, SukiSU/KernelSU Manager shows the SUSFS page, and
`grep -c -E 'ksu_|susfs_' /proc/kallsyms` returns 0.

## Credits & license

* Kernel: Xiaomi/Qualcomm CLO + LineageOS + `xiaomi-dada/android_kernel_xiaomi_sm8750`
  (GPL-2.0). Device/ROM work by `iscle` and the LineageOS/dada community.
* SUSFS by simonpunk (`simonpunk/susfs4ksu`, GPL-3.0 / GPL-3.0-or-later).
* SukiSU Nova (`SukiSU-Nova/SukiSU-Nova`, kernel GPL-2.0, userspace GPL-3.0-or-later),
  official KernelSU (`tiann/KernelSU`, kernel GPL-2.0, userspace GPL-3.0-or-later).
* AnyKernel3 by osm0sis and contributors (includes magiskboot/busybox under their own
  licenses); avbtool from AOSP/LineageOS (Apache-2.0); AOSP test key from
  `external/avb`.
* Build scripts and patches in this repository are provided under GPL-2.0-only unless
  noted otherwise; third-party components keep their own licenses — see
  [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
* No warranty. Flashing custom kernels can brick or wipe your device; you are
  responsible for backups.
