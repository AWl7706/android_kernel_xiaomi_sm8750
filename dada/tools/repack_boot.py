#!/usr/bin/env python3
"""Repack a GKI kernel Image into a flashable boot.img for Xiaomi 15 (dada) LineageOS 24.0.

The ROM's boot.img is an Android boot header v4 image containing only the raw kernel
(ramdisk_size = 0, no DTB, no signature) plus an AVB hash footer whose vbmeta is signed
with the ROM's test key (testkey_rsa4096.pem).

All AVB parameters (salt, rollback index, props, algorithm, partition size) and the
target kernel release string are read from the stock boot.img of the matching ROM build,
so this works across ROM updates without hardcoding values.

Usage:
  repack_boot.py --image Image --out boot-susfs.img \
      --stock-boot lineage-...-boot.img --avbtool avbtool.py --key testkey_rsa4096.pem
"""
import argparse
import hashlib
import os
import re
import struct
import subprocess
import sys
import tempfile

PAGE = 4096


def parse_avb_info(avbtool: str, stock_boot: str):
    out = subprocess.check_output([sys.executable, avbtool, "info_image", "--image", stock_boot],
                                  text=True)
    def one(pattern, what):
        m = re.search(pattern, out, re.M)
        if not m:
            raise SystemExit(f"ERROR: could not parse {what} from avbtool info_image")
        return m.group(1)
    info = {
        "image_size": int(one(r"^Image size:\s+(\d+) bytes", "image size")),
        "algorithm": one(r"^Algorithm:\s+(\S+)", "algorithm"),
        "rollback_index": int(one(r"^Rollback Index:\s+(\d+)", "rollback index")),
        "salt": one(r"^\s+Salt:\s+([0-9a-fA-F]+)\s*$", "salt"),
        "props": re.findall(r"^\s+Prop:\s+(\S+)\s+->\s+'([^']*)'\s*$", out, re.M),
        "partition_name": one(r"^\s+Partition Name:\s+(\S+)\s*$", "partition name"),
    }
    if not info["props"]:
        raise SystemExit("ERROR: no AVB props found in stock boot image")
    return info


def parse_stock_release(stock_boot: bytes) -> str:
    hv = struct.unpack_from("<I", stock_boot, 40)[0]
    if hv != 4:
        raise SystemExit(f"ERROR: unexpected stock boot header version {hv}")
    ks = struct.unpack_from("<I", stock_boot, 8)[0]
    kernel = stock_boot[PAGE:PAGE + ks]
    m = re.search(rb"Linux version (\S+) ", kernel)
    if not m:
        raise SystemExit("ERROR: no 'Linux version' string found in stock kernel")
    return m.group(1).decode()


def build_base(stock_boot: bytes, image: bytes) -> bytes:
    if stock_boot[:8] != b"ANDROID!":
        raise SystemExit("ERROR: stock boot image has no ANDROID! magic")
    rs = struct.unpack_from("<I", stock_boot, 12)[0]
    if rs != 0:
        raise SystemExit("ERROR: stock boot.img is expected to be kernel-only (ramdisk_size=0)")
    hdr = bytearray(stock_boot[:PAGE])
    struct.pack_into("<I", hdr, 8, len(image))  # kernel_size
    out = bytes(hdr) + image
    if len(out) % PAGE:
        out += b"\0" * (PAGE - len(out) % PAGE)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, help="raw arm64 kernel Image")
    ap.add_argument("--out", required=True, help="output boot.img")
    ap.add_argument("--stock-boot", required=True, help="stock boot.img of the matching ROM build")
    ap.add_argument("--avbtool", required=True)
    ap.add_argument("--key", required=True, help="testkey_rsa4096.pem (matches ROM vbmeta key)")
    args = ap.parse_args()

    image = open(args.image, "rb").read()
    stock = open(args.stock_boot, "rb").read()
    avb = parse_avb_info(args.avbtool, args.stock_boot)
    base = build_base(stock, image)
    if len(base) > avb["image_size"]:
        sys.exit(f"ERROR: kernel payload {len(image)} bytes does not fit in the boot partition")
    if avb["algorithm"] != "SHA256_RSA4096":
        sys.exit(f"ERROR: unsupported AVB algorithm {avb['algorithm']}")

    outdir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(outdir, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=outdir, suffix=".boot.img", delete=False) as tmp:
        tmp.write(base)
        tmp_path = tmp.name
    try:
        cmd = [
            sys.executable, args.avbtool, "add_hash_footer",
            "--image", tmp_path,
            "--partition_size", str(avb["image_size"]),
            "--partition_name", avb["partition_name"],
            "--algorithm", avb["algorithm"],
            "--key", args.key,
            "--salt", avb["salt"],
            "--rollback_index", str(avb["rollback_index"]),
        ]
        for k, v in avb["props"]:
            cmd += ["--prop", f"{k}:{v}"]
        subprocess.run(cmd, check=True)
        if os.path.getsize(tmp_path) != avb["image_size"]:
            sys.exit("ERROR: avbtool output has unexpected size")
        os.replace(tmp_path, args.out)

        # `avbtool verify_image` looks for raw <partition_name>.img next to the footer image.
        vdir = tempfile.mkdtemp(prefix="avb-verify-", dir=outdir)
        try:
            part_img = os.path.join(vdir, "boot-partition.img")
            raw_img = os.path.join(vdir, avb["partition_name"] + ".img")
            with open(part_img, "wb") as f:
                f.write(open(args.out, "rb").read())
            with open(raw_img, "wb") as f:
                f.write(base)
            subprocess.run([sys.executable, args.avbtool, "verify_image",
                            "--image", part_img, "--key", args.key], check=True,
                           stdout=subprocess.DEVNULL)
        finally:
            for p in os.listdir(vdir):
                os.unlink(os.path.join(vdir, p))
            os.rmdir(vdir)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    digest = hashlib.sha256(open(args.out, "rb").read()).hexdigest()
    print(f"stock kernel release : {parse_stock_release(stock)}")
    print(f"AVB                  : {avb['algorithm']} rollback={avb['rollback_index']} props={[k for k, _ in avb['props']]}")
    print(f"wrote {args.out} ({os.path.getsize(args.out)} bytes)")
    print(f"sha256: {digest}")
    print("AVB verify_image: OK (footer signature, embedded key, boot hash descriptor, boot props)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
