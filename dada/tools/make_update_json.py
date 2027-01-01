#!/usr/bin/env python3
"""Write a KernelFlasher / Franco Kernel Manager compatible update JSON.

Format: a single "kernel" object with name, version, link, changelog_url, date
(YYYY-MM-DD) and sha1 of the linked file, plus optional support.link.
KernelFlasher does not verify the sha1 - users must check SHA256SUMS themselves.
"""
import argparse
import datetime
import hashlib
import json
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=["sukisu", "susfs", "ksu"])
    ap.add_argument("--release", required=True, help="kernel release, e.g. 6.6.164-4k-gb6a1f426c597")
    ap.add_argument("--tag", required=True, help="GitHub release tag, e.g. dada-24.0-20261230")
    ap.add_argument("--ak3", required=True, help="AnyKernel3 zip path")
    ap.add_argument("--repo", default="AWl7706/android_kernel_xiaomi_sm8750")
    ap.add_argument("--branch", default="dada-susfs")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    ak3_name = os.path.basename(args.ak3)
    sha1 = hashlib.sha1(open(args.ak3, "rb").read()).hexdigest()
    variant_name = "SukiSU Nova + SUSFS" if args.variant == "sukisu" else "KernelSU + SUSFS"
    out_variant = "sukisu" if args.variant == "sukisu" else "susfs"
    data = {
        "kernel": {
            "name": f"{variant_name} for Xiaomi 15 (dada) - LineageOS 24.0",
            "version": args.release,
            "link": f"https://github.com/{args.repo}/releases/download/{args.tag}/{ak3_name}",
            "changelog_url": f"https://raw.githubusercontent.com/{args.repo}/{args.branch}/dada/CHANGELOG.txt",
            "date": args.date,
            "sha1": sha1,
        },
        "support": {"link": f"https://github.com/{args.repo}/issues"},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"wrote {args.out}: {variant_name} ({out_variant}) {args.release} (AK3 sha1 {sha1})")


if __name__ == "__main__":
    main()
