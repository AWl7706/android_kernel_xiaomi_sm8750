#!/usr/bin/env bash
# Build a SUSFS-enabled kernel for Xiaomi 15 (dada) LineageOS 24.0 from this tree.
#
# Run from anywhere inside the kernel source checkout (e.g. inside a distrobox/Ubuntu
# container with build-essential, bc, bison, flex, libssl-dev, libelf-dev, dwarves,
# cpio, kmod, rsync, zip, unzip, python3, device-tree-compiler, zstd, lz4, erofs-utils).
#
# Required:
#   STOCK_BOOT  path to the stock boot.img of the ROM build you are targeting
#               (e.g. lineage-24.0-20261230-UNOFFICIAL-dada-boot.img). It supplies the
#               target kernel release string and the AVB parameters to re-sign with.
# Optional:
#   VARIANT     sukisu (default) | susfs   (susfs = official KernelSU variant; alias: ksu)
#   OUT         build directory (default: <kernel>/out-<variant>)
#   DIST        output directory for boot.img/Image/checksums (default: <kernel>/dist)
#   CLANG_DIR   AOSP clang r596125 directory (default: $HOME/toolchains/clang-r596125)
#   JOBS        make parallelism (default: nproc)
#   DADA_VENDOR directory to cache fetched third-party sources (default: <kernel>/.dada-src)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DADA_DIR="$ROOT/dada"
VARIANT="${VARIANT:-sukisu}"
case "$VARIANT" in
  sukisu)     OUTNAME=sukisu; KSU_MODE=sukisu; FRAG=vendor/xiaomi/dada-sukisu.config ;;
  susfs|ksu)  OUTNAME=susfs;  KSU_MODE=ksu;    FRAG=vendor/xiaomi/dada-susfs.config ;;
  *) echo "ERROR: VARIANT must be sukisu or susfs (alias ksu)"; exit 1 ;;
esac
STOCK_BOOT="${STOCK_BOOT:?set STOCK_BOOT to the stock boot.img of the target ROM build}"
STOCK_BOOT="$(realpath "$STOCK_BOOT")"
OUT="${OUT:-$ROOT/out-$OUTNAME}"
DIST="${DIST:-$ROOT/dist}"
CLANG_DIR="${CLANG_DIR:-$HOME/toolchains/clang-r596125}"
JOBS="${JOBS:-$(nproc)}"
SRC_CACHE="${DADA_VENDOR:-$ROOT/.dada-src}"

# Pinned third-party sources (the kernel-side SUSFS changes are already committed here).
SUSFS_URL="${SUSFS_URL:-https://gitlab.com/simonpunk/susfs4ksu.git}"
SUSFS_COMMIT="07b2a14499589df95de0cec1acb9d65054ba118e"   # SUSFS v2.4.0, branch gki-android15-6.6
SUKISU_URL="${SUKISU_URL:-https://github.com/SukiSU-Nova/SukiSU-Nova.git}"
SUKISU_COMMIT="c776d8abddc2e67a4cfed5f2b6acff0f6869ada1"  # SukiSU Nova builtin, reports 35207 / UAPI 7
KSU_URL="${KSU_URL:-https://github.com/tiann/KernelSU.git}"
KSU_COMMIT="a142d89611cdc1accbb633da050fee30673f4a2b"      # official KernelSU, UAPI 7 / 32777

cd "$ROOT"
[ -f fs/susfs.c ] || { echo "ERROR: fs/susfs.c missing - check out the SUSFS branch"; exit 1; }
[ -x "$CLANG_DIR/bin/clang" ] || { echo "ERROR: clang not found in CLANG_DIR=$CLANG_DIR"; exit 1; }
mkdir -p "$OUT" "$DIST" "$SRC_CACHE"

# 1. Target release + config from the stock boot image of the matching ROM build.
eval "$(python3 "$DADA_DIR/tools/stock_info.py" "$STOCK_BOOT")"
echo "== target stock kernel release: $STOCK_RELEASE"

# 2. Fetch/link KernelSU or SukiSU as KernelSU/ and drivers/kernelsu -> ../KernelSU/kernel.
fetch_pinned() {  # url commit dir
  local url="$1" commit="$2" dir="$3"
  if [ ! -d "$dir/.git" ]; then
    git clone --filter=blob:none "$url" "$dir"
  fi
  git -C "$dir" fetch --quiet origin "$commit" 2>/dev/null || true
  git -C "$dir" checkout --quiet --detach "$commit"
  [ "$(git -C "$dir" rev-parse HEAD)" = "$commit" ] || { echo "ERROR: cannot checkout $commit in $dir"; exit 1; }
}
if [ "$KSU_MODE" = "sukisu" ]; then
  fetch_pinned "$SUKISU_URL" "$SUKISU_COMMIT" "$SRC_CACHE/SukiSU"
  rm -rf KernelSU && ln -s "$SRC_CACHE/SukiSU" KernelSU
else
  fetch_pinned "$KSU_URL" "$KSU_COMMIT" "$SRC_CACHE/KernelSU"
  rm -rf KernelSU && cp -a "$SRC_CACHE/KernelSU" KernelSU
  if [ ! -d "$SRC_CACHE/susfs4ksu/.git" ]; then
    git clone --quiet --branch gki-android15-6.6 "$SUSFS_URL" "$SRC_CACHE/susfs4ksu"
  fi
  git -C "$SRC_CACHE/susfs4ksu" checkout --quiet --detach "$SUSFS_COMMIT"
  ( cd KernelSU && git apply "$SRC_CACHE/susfs4ksu/kernel_patches/KernelSU/10_enable_susfs_for_ksu.patch" )
fi
ln -sfn ../KernelSU/kernel drivers/kernelsu
grep -q 'kernelsu' drivers/Makefile || { echo "ERROR: drivers/Makefile lacks kernelsu entry"; exit 1; }
grep -q 'drivers/kernelsu/Kconfig' drivers/Kconfig || { echo "ERROR: drivers/Kconfig lacks kernelsu entry"; exit 1; }
[ -f "arch/arm64/configs/$FRAG" ] || { echo "ERROR: missing config fragment $FRAG"; exit 1; }

# 3. Config: same merge sequence as the LineageOS ROM build, then pin the stock release.
export PATH="$CLANG_DIR/bin:$PATH"
export LIBCLANG_PATH="$CLANG_DIR/lib"
export KBUILD_BUILD_USER="${KBUILD_BUILD_USER:-nobody}"
export KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-android-build}"
export KBUILD_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-$(date -u '+%a %b %e %T UTC %Y')}"
MK=(make -C "$ROOT" O="$OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 CLANG_TRIPLE=aarch64-linux-gnu-
    CC=clang LD=ld.lld CONFIG_DADA_DTB=y)

cp arch/arm64/configs/gki_defconfig "$OUT/.config"
"${MK[@]}" olddefconfig >/dev/null
for frag in vendor/sun_perf.config vendor/xiaomi/sm8750.config vendor/xiaomi/dada.config "$FRAG"; do
  ( cd "$OUT" && "$ROOT/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" \
        "$ROOT/arch/arm64/configs/$frag" >/dev/null )
  "${MK[@]}" olddefconfig >/dev/null
done
"$ROOT/scripts/config" --file "$OUT/.config" \
  --set-str LOCALVERSION "$CONFIG_LOCALVERSION" --disable LOCALVERSION_AUTO
"${MK[@]}" olddefconfig >/dev/null

for opt in CONFIG_KSU=y CONFIG_KSU_SUSFS=y CONFIG_KSU_SUSFS_SUS_PATH=y CONFIG_KSU_SUSFS_SUS_MOUNT=y \
           CONFIG_KSU_SUSFS_SUS_KSTAT=y CONFIG_KSU_SUSFS_SPOOF_UNAME=y CONFIG_KSU_SUSFS_OPEN_REDIRECT=y \
           CONFIG_KSU_SUSFS_SUS_MAP=y CONFIG_KSU_SUSFS_PRIORITY_UID_FILTER=y \
           CONFIG_MODVERSIONS=y CONFIG_MODULE_SIG=y CONFIG_ARM64_4K_PAGES=y CONFIG_KALLSYMS_ALL=y; do
  grep -qx "$opt" "$OUT/.config" || { echo "ERROR: missing $opt in $OUT/.config"; exit 1; }
done
if grep -q '^CONFIG_TRIM_UNUSED_KSYMS=y' "$OUT/.config"; then echo "ERROR: TRIM_UNUSED_KSYMS enabled"; exit 1; fi

# 4. Build. LOCALVERSION='' (empty env var) stops scripts/setlocalversion from appending "+".
echo "== building $OUTNAME ($JOBS jobs)"
time env LOCALVERSION= "${MK[@]}" -j"$JOBS" Image
REL="$(env LOCALVERSION= "${MK[@]}" -s kernelrelease | tail -1)"
[ "$REL" = "$STOCK_RELEASE" ] || { echo "ERROR: kernelrelease '$REL' != stock '$STOCK_RELEASE'"; exit 1; }
echo "== kernel release: $REL"

# 5. Package: copy Image, repack + AVB-sign boot.img with the ROM's test key.
NAME="$OUTNAME-$STOCK_RELEASE"
cp "$OUT/arch/arm64/boot/Image" "$DIST/Image-$NAME"
python3 "$DADA_DIR/tools/repack_boot.py" \
  --image "$OUT/arch/arm64/boot/Image" \
  --out "$DIST/boot-$NAME.img" \
  --stock-boot "$STOCK_BOOT" \
  --avbtool "$DADA_DIR/tools/avb/avbtool-lineage.py" \
  --key "$DADA_DIR/tools/avb/testkey_rsa4096.pem"
cp "$OUT/.config" "$DIST/kernel-$NAME.config"
( cd "$DIST" && sha256sum "boot-$NAME.img" "Image-$NAME" "kernel-$NAME.config" > "sha256-$NAME.txt" )
echo "== artifacts in $DIST:"
ls -la "$DIST" | grep "$NAME"
