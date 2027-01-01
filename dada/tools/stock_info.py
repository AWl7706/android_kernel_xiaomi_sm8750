#!/usr/bin/env python3
"""Print shell assignments describing the stock ROM kernel (dada boot.img v4).

Usage: eval "$(stock_info.py <stock-boot.img>)"
Outputs STOCK_RELEASE (e.g. 6.6.164-4k-gb6a1f426c597), KERNEL_VERSION (6.6.164) and
CONFIG_LOCALVERSION (-4k-gb6a1f426c597) so a rebuilt kernel gets the exact stock uname -r.
"""
import os
import re
import shlex
import struct
import sys

PAGE = 4096


def stock_release(path):
    d = open(path, "rb").read()
    if d[:8] != b"ANDROID!" or struct.unpack_from("<I", d, 40)[0] != 4:
        raise SystemExit("ERROR: not an Android boot header v4 image")
    ks = struct.unpack_from("<I", d, 8)[0]
    m = re.search(rb"Linux version (\S+) ", d[PAGE:PAGE + ks])
    if not m:
        raise SystemExit("ERROR: no Linux version string in stock kernel")
    return m.group(1).decode()


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    rel = stock_release(sys.argv[1])
    m = re.match(r"^(\d+\.\d+\.\d+)(.*)$", rel)
    if not m:
        raise SystemExit(f"ERROR: unexpected kernel release {rel!r}")
    print(f"STOCK_RELEASE={shlex.quote(rel)}")
    print(f"KERNEL_VERSION={shlex.quote(m.group(1))}")
    print(f"CONFIG_LOCALVERSION={shlex.quote(m.group(2))}")


if __name__ == "__main__":
    main()
