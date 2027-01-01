#!/usr/bin/env bash
# Package a repacked boot.img (complete 96 MiB boot partition image with AVB footer)
# into an AnyKernel3 zip. The zip writes the whole boot partition image as-is and
# verifies size + sha256 after flashing; it never repacks the kernel on-device.
#
# Usage:
#   make_anykernel3.sh <variant: sukisu|susfs> <boot.img> <release> <out.zip>
#   (alias: ksu = susfs, the official KernelSU variant)
# Env:
#   AK3_SRC  optional pre-cloned osm0sis/AnyKernel3 checkout
set -euo pipefail

VARIANT="${1:?variant (sukisu|susfs)}"
BOOT_IMG="${2:?boot.img path}"
RELEASE="${3:?kernel release string}"
OUT_ZIP="${4:?output zip path}"
AK3_COMMIT="41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1"  # osm0sis/AnyKernel3 main, 2027-01-01

[ -f "$BOOT_IMG" ] || { echo "ERROR: $BOOT_IMG not found"; exit 1; }
BOOT_IMG="$(realpath "$BOOT_IMG")"
mkdir -p "$(dirname "$OUT_ZIP")"
OUT_ZIP="$(cd "$(dirname "$OUT_ZIP")" && pwd)/$(basename "$OUT_ZIP")"
case "$VARIANT" in
  sukisu)    KERNEL_NAME="SukiSU Nova + SUSFS"; FEATURES="SukiSU Nova builtin (UAPI 7) + SUSFS v2.4.0, built-in" ;;
  susfs|ksu) KERNEL_NAME="KernelSU + SUSFS";    FEATURES="official KernelSU (UAPI 7) + SUSFS v2.4.0, built-in" ;;
  *) echo "ERROR: variant must be sukisu or susfs"; exit 1 ;;
esac

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
if [ -n "${AK3_SRC:-}" ] && [ -d "$AK3_SRC" ]; then
  cp -a "$AK3_SRC/." "$WORK/"
else
  git clone --quiet --depth 1 https://github.com/osm0sis/AnyKernel3.git "$WORK"
  git -C "$WORK" fetch --quiet --depth 1 origin "$AK3_COMMIT" && git -C "$WORK" checkout --quiet FETCH_HEAD
fi
rm -rf "$WORK/.git" "$WORK/boot.img" "$WORK/Image"

BOOT_SIZE="$(wc -c < "$BOOT_IMG" | tr -d ' ')"
BOOT_SHA256="$(sha256sum "$BOOT_IMG" | cut -d' ' -f1)"
cp -f "$BOOT_IMG" "$WORK/boot.img"

cat > "$WORK/anykernel.sh" <<AKSH
### AnyKernel3 Ramdisk Mod Script
## Xiaomi 15 (dada) LineageOS 24.0 - GKI android15-6.6 / KMI android15-8
##
## The payload is a complete boot partition image (${BOOT_SIZE} bytes, AVB footer and
## chained vbmeta included), not a kernel that gets repacked into the stock image.
## It is written to the boot partition as a whole and read back afterwards.

properties() { '
kernel.string=${KERNEL_NAME} for Xiaomi 15 (dada) ${RELEASE}
do.devicecheck=0
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=0
do.check_boot_version=0
device.name1=dada
device.name2=Xiaomi 15
device.name3=23127PN0CC
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; } # end properties

### AnyKernel install
BLOCK=boot;
IS_SLOT_DEVICE=auto;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;
NO_MAGISK_CHECK=1;

. tools/ak3-core.sh;

sync;
sleep 0.5;
chmod -R 755 \$AKHOME/tools;

ui_print " Installing ${KERNEL_NAME} ${RELEASE}";
ui_print " Writing the complete boot partition image (AVB footer included)";

# flash_generic boot writes \$AKHOME/boot.img (the complete boot partition image)
# to the boot partition and refuses an image that does not fit.
flash_generic boot;

ui_print " Verifying the written boot partition...";
EXPECTED_SIZE=${BOOT_SIZE};
EXPECTED_SHA256=${BOOT_SHA256};
SIZE=\$(wc -c < "\$BLOCK");
if [ "\$SIZE" != "\$EXPECTED_SIZE" ]; then
	abort "boot\$SLOT is \$SIZE bytes, expected \$EXPECTED_SIZE bytes. Aborting...";
fi;
if command -v sha256sum >/dev/null 2>&1; then
	set -- \$(sha256sum "\$BLOCK");
	if [ "\${1:-}" != "\$EXPECTED_SHA256" ]; then
		abort "boot\$SLOT does not match the flashed image. Aborting...";
	fi;
	ui_print " sha256 matches";
else
	MAGIC=\$(dd if="\$BLOCK" bs=1 skip=\$((EXPECTED_SIZE - 64)) count=4 2>/dev/null);
	if [ "\$MAGIC" != "AVBf" ]; then
		abort "boot\$SLOT does not end with an AVB footer. Aborting...";
	fi;
	ui_print " size and footer magic match";
fi;

ui_print " Done. Reboot.";
AKSH

chmod +x "$WORK/tools/"* "$WORK/META-INF/com/google/android/update-binary" 2>/dev/null || true
rm -f "$OUT_ZIP"
( cd "$WORK" && zip -r9 -q "$OUT_ZIP" . -x '.git/*' )

# Verify the archive carries the exact boot image and a matching script.
CHECK="$(mktemp -d)"
trap 'rm -rf "$WORK" "$CHECK"' EXIT
unzip -p "$OUT_ZIP" anykernel.sh > "$CHECK/anykernel.sh"
unzip -p "$OUT_ZIP" boot.img > "$CHECK/boot.img"
grep -q 'BLOCK=boot' "$CHECK/anykernel.sh"
grep -q 'flash_generic boot' "$CHECK/anykernel.sh"
grep -q "$BOOT_SHA256" "$CHECK/anykernel.sh"
grep -q "$RELEASE" "$CHECK/anykernel.sh"
[ "$(sha256sum "$CHECK/boot.img" | cut -d' ' -f1)" = "$BOOT_SHA256" ]
echo "AnyKernel3 written: $OUT_ZIP ($(wc -c < "$OUT_ZIP" | tr -d ' ') bytes)"
echo "  boot sha256: $BOOT_SHA256"
echo "  zip  sha256: $(sha256sum "$OUT_ZIP" | cut -d' ' -f1)"
