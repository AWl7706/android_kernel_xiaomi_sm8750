# Third-party notices and source availability

These kernels are built from the `dada-susfs` branch of
`AWl7706/android_kernel_xiaomi_sm8750` (a fork of
`xiaomi-dada/android_kernel_xiaomi_sm8750`, itself a fork of
`LineageOS/android_kernel_qcom_sm8750`) plus the pinned third-party sources below.
The complete corresponding source for a release is the repository at the matching
release tag (e.g. `dada-24.0-20261230`) together with those pinned commits; the
build is scripted in `dada/build.sh` and reproducible from that tag.

| Component | Source / commit | License |
|---|---|---|
| Linux kernel (CLO `KERNEL.PLATFORM.4.0.r1-18600` + ACK `android15-6.6` + LineageOS + Xiaomi/dada changes) | `xiaomi-dada/android_kernel_xiaomi_sm8750` `lineage-24.0` at the base commit of the release tag (`b6a1f426…` for 6.6.164, `ade50dd9…` for 6.6.163) | GPL-2.0-only (with Linux syscall note); see `COPYING` |
| SUSFS kernel patch, `fs/susfs.c`, `include/linux/susfs*.h`, `10_enable_susfs_for_ksu.patch` | `simonpunk/susfs4ksu` branch `gki-android15-6.6` @ `07b2a14499589df95de0cec1acb9d65054ba118e` (v2.4.0, 2026-12-24) | **GPL-3.0 / GPL-3.0-or-later** (see upstream `LICENSE`) |
| SukiSU Nova kernel tree (`builtin` branch) | `SukiSU-Nova/SukiSU-Nova` (Forgejo `git.nya.shirkneko.top:20003/shirkneko/SukiSU`) @ `c776d8abddc2e67a4cfed5f2b6acff0f6869ada1` | kernel: GPL-2.0-only; manager/userspace: GPL-3.0-or-later |
| KernelSU kernel tree | `tiann/KernelSU` @ `a142d89611cdc1accbb633da050fee30673f4a2b` | kernel/uapi: GPL-2.0-only; manager/userspace: GPL-3.0-or-later |
| AnyKernel3 | `osm0sis/AnyKernel3` (commit noted in `dada/tools/make_anykernel3.sh`) | BSD-style scripts; bundled magiskboot/magiskpolicy (GPL-3.0+) and BusyBox (GPL-2.0) — see the `LICENSE` file inside the zip |
| avbtool | `LineageOS/android_external_avb` (`avbtool.py` 1.4.0, Apache-2.0) | Apache-2.0 |
| `testkey_rsa4096.pem` | AOSP `external/avb/test/data/` (public test key, also used by the ROM's AVB chain) | Apache-2.0 (AOSP test key) |
| AOSP clang r596125 | `platform/prebuilts/clang/host/linux-x86` (build-time tool only, not redistributed) | Apache-2.0 with LLVM exception |

## Licensing note

The Linux kernel is GPL-2.0-only while the upstream SUSFS kernel patches are
distributed under GPL-3.0 / GPL-3.0-or-later. Combining them into one kernel binary
raises a GPL-2.0/GPL-3.0 compatibility question that upstream SUSFS has not yet
clarified (see `simonpunk/susfs4ksu` issue/work item #62). The SUSFS files retain
their original license headers and are included here unmodified in spirit (rebased
for 6.6.163/6.6.164 with two context adjustments and kallsyms prefix hardening).
The SukiSU/KernelSU userspace apps and the SUSFS userspace modules are not
redistributed in this repository; install them from their upstream releases.

## KernelSU / SukiSU userspace (not bundled)

* SukiSU Nova Manager v3.0.1 / 35203 (UAPI 7) — upstream Forgejo release.
* Official KernelSU Manager v3.3.2 / 32767 (UAPI 7) — `tiann/KernelSU` releases.
* SUSFS userspace module v2.4.0 — built from `susfs4ksu/ksu_module_susfs`, or the
  sidex15 module release (AGPL-3.0) from `sidex15/susfs4ksu-module`.
