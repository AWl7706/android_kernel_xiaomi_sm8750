#!/usr/bin/env python3
"""Audit ROM kernel modules against a freshly built kernel's Symbol CRCs.

For every .ko in the ROM (vendor_dlkm, system_dlkm, vendor_boot ramdisk), dump its
MODVERSIONS entries with `modprobe --dump-modversions` and compare each symbol
that the new kernel exports from vmlinux against the CRC in vmlinux.symvers.

Usage: check_module_crcs.py <module_list.txt> <vmlinux.symvers> [--show N]
Exit code 1 if any CRC mismatch for a vmlinux-exported symbol is found.
"""
import argparse
import os
import subprocess
import sys
from collections import Counter


def load_symvers(path):
    syms = {}
    with open(path) as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2 and parts[0].startswith("0x"):
                syms[parts[1]] = parts[0]
    return syms


def module_versions(ko):
    out = subprocess.run(["modprobe", "--dump-modversions", ko],
                         capture_output=True, text=True, check=False)
    res = {}
    for line in out.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 2 and parts[0].startswith("0x"):
            res[parts[1]] = parts[0]
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modules")
    ap.add_argument("symvers")
    ap.add_argument("--show", type=int, default=20)
    args = ap.parse_args()

    kern = load_symvers(args.symvers)
    print(f"kernel exports in {args.symvers}: {len(kern)}")
    total = matched = 0
    crc_mismatch = []
    missing_in_vmlinux = Counter()
    bad_modules = 0
    for ko in open(args.modules).read().split():
        if not os.path.exists(ko):
            continue
        total += 1
        vers = module_versions(ko)
        if not vers:
            bad_modules += 1
            continue
        for sym, crc in vers.items():
            if sym in kern:
                matched += 1
                if kern[sym] != crc:
                    crc_mismatch.append((ko, sym, crc, kern[sym]))
            else:
                missing_in_vmlinux[sym] += 1
    print(f"modules inspected: {total} (no __versions: {bad_modules})")
    print(f"module->vmlinux symbol references checked: {matched}")
    print(f"CRC mismatches vs vmlinux.symvers: {len(crc_mismatch)}")
    for row in crc_mismatch[:args.show]:
        print("  MISMATCH", row)
    print(f"distinct symbols not exported by vmlinux (from other modules/absent): {len(missing_in_vmlinux)}")
    for sym, n in missing_in_vmlinux.most_common(10):
        print(f"  {sym}: referenced by {n} modules")
    return 1 if crc_mismatch else 0


if __name__ == "__main__":
    sys.exit(main())
