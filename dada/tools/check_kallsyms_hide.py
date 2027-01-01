#!/usr/bin/env python3
"""Offline check of CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS.

Decodes the compressed kallsyms name table from the generated
`<out>/.tmp_vmlinux.kallsyms2.S` (the table that becomes /proc/kallsyms) and reports
any remaining ksu_/susfs_/kernelsu-prefixed symbol names. Also compares with System.map.

Usage: check_kallsyms_hide.py <out_dir>   (the kernel O= directory)
"""
import os
import re
import sys


def section_lines(lines, label, stop_re):
    idx = [k for k, l in enumerate(lines) if l.strip() == label + ":"]
    if not idx:
        raise SystemExit(f"label {label} not found")
    out = []
    for l in lines[idx[0] + 1:]:
        s = l.strip()
        if re.match(stop_re, s):
            break
        out.append(s)
    return out


def main():
    out = sys.argv[1]
    asm = os.path.join(out, ".tmp_vmlinux.kallsyms2.S")
    lines = open(asm, errors="replace").read().splitlines()

    names_bytes = bytearray()
    for s in section_lines(lines, "kallsyms_names", r"^(\.globl|\.balign|ALGN|kallsyms_)"):
        if s.startswith(".byte"):
            names_bytes.extend(int(x.strip(), 16) for x in s[5:].split(","))
        elif s.startswith(".long"):
            for v in (int(x.strip()) for x in s[5:].split(",")):
                names_bytes.extend(v.to_bytes(4, "little"))

    table = b""
    for s in section_lines(lines, "kallsyms_token_table", r"^(\.globl|\.balign|ALGN|kallsyms_)"):
        m = re.match(r'\.asciz\s+"(.*)"$', s)
        if m:
            table += m.group(1).encode().decode("unicode_escape").encode() + b"\0"

    idx = []
    for s in section_lines(lines, "kallsyms_token_index",
                           r"^(\.globl|\.balign|ALGN|kallsyms_)"):
        if s.startswith((".short", ".2byte", ".hword")):
            idx += [int(x.strip()) for x in s.split(None, 1)[1].split(",")]
    tok = [table[idx[i]:table.find(b"\0", idx[i])].decode("latin1") for i in range(256)]

    pos = 0
    syms = []
    while pos < len(names_bytes):
        ln = names_bytes[pos]
        pos += 1
        if ln & 0x80:
            ln = (ln & 0x7f) | (names_bytes[pos] << 7)
            pos += 1
        syms.append("".join(tok[b] for b in names_bytes[pos:pos + ln]))
        pos += ln
    names = [s[1:] for s in syms]  # strip type char

    def interesting(n):
        return n.startswith(("ksu_", "susfs_", "kernelsu", "__ksu", "__kcfi_typeid_ksu",
                             "__kcfi_typeid_susfs", "__initcall__kmod_kernelsu")) \
            or "kernelsu" in n or "susfs" in n

    left = sorted(n for n in names if interesting(n))
    sm = [l.split()[-1] for l in open(os.path.join(out, "System.map")) if len(l.split()) >= 3]
    in_map = sorted(n for n in sm if interesting(n))

    print(f"kallsyms entries decoded: {len(names)}")
    print(f"ksu/susfs names in System.map (unfiltered): {len(in_map)}")
    print(f"ksu/susfs names remaining in kallsyms table : {len(left)}")
    for n in left:
        print("  RESIDUAL", n)
    return 0 if not left else 1


if __name__ == "__main__":
    raise SystemExit(main())
