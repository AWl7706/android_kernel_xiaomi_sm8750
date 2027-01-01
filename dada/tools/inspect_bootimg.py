#!/usr/bin/env python3
"""Minimal Android boot image header inspector (v0-v4) + AVB footer report."""
import struct
import sys


def align(x, p=4096):
    return (x + p - 1) // p * p


def osver(osv):
    return "os %d.%d.%d patch %d-%02d" % ((osv >> 11) & 0x7f, (osv >> 7) & 0x7f, osv & 0x7f,
                                           2000 + ((osv >> 4) & 0x3f), osv & 0xf)


def inspect(fn):
    d = open(fn, "rb").read()
    print("==", fn, "size", len(d), hex(len(d)))
    magic = d[:8]
    if magic != b"ANDROID!":
        print("  not an Android boot image:", magic)
        return
    # peek header_version: offset 40 in v3/v4, offset 40 in v0-v2 as well? v0-v2: after 10I (48 bytes) comes name[16]...
    # In v0-v2 header_version sits at offset 40? magic(8)+9*4=44? No: fields before header_version: magic, kernel_size,
    # kernel_addr, ramdisk_size, ramdisk_addr, second_size, second_addr, tags_addr, page_size = 8+8*4=40, then
    # header_version at 40, os_version at 44. v3/v4: kernel_size@8, ramdisk_size@12, os_version@16, header_size@20,
    # reserved@24..40, header_version@40, cmdline@44.
    hv = struct.unpack_from("<I", d, 40)[0]
    print("  header_version", hv)
    if hv >= 3:
        ks, rs, osv, hs = struct.unpack_from("<4I", d, 8)
        res = struct.unpack_from("<4I", d, 24)
        sigsz = struct.unpack_from("<I", d, 1580)[0]
        cmd = d[44:44 + 1536].split(b"\0", 1)[0].decode(errors="replace")
        print("  kernel_size", ks, "ramdisk_size", rs, "os_version", hex(osv), "->", osver(osv))
        print("  header_size", hs, "reserved", res, "signature_size", sigsz)
        print("  cmdline", repr(cmd))
        off = 4096
        print("  kernel @", off, "head8", d[off:off + 8].hex())
        off = align(off + ks)
        if rs:
            print("  ramdisk @", off, "head8", d[off:off + 8].hex())
            off = align(off + rs)
        else:
            print("  ramdisk: none")
        print("  end of payload after ramdisk+signature:", align(off + sigsz))
    else:
        (magic, ks, ka, rs, ra, ss, sa, ta, pg, hv, osv) = struct.unpack_from("<8s10I", d, 0)
        name = d[48:64].split(b"\0", 1)[0]
        cmd = d[64:576].split(b"\0", 1)[0].decode(errors="replace")
        extra = d[608:1632].split(b"\0", 1)[0].decode(errors="replace")
        rec_sz, rec_off, hs = struct.unpack_from("<3I", d, 1632)
        dtb_sz, dtb_addr = struct.unpack_from("<2I", d, 1648)
        print("  kernel_size", ks, "addr", hex(ka), "ramdisk_size", rs, "addr", hex(ra))
        print("  second_size", ss, "tags_addr", hex(ta), "page_size", pg)
        print("  os_version", hex(osv), "->", osver(osv), "header_size", hs)
        print("  name", name, "cmdline", repr(cmd), "extra", repr(extra))
        print("  recovery_dtbo_size", rec_sz, "recovery_dtbo_offset", hex(rec_off),
              "dtb_size", dtb_sz, "dtb_addr", hex(dtb_addr))
        off = align(pg)
        print("  kernel @", off, "head8", d[off:off + 8].hex())
        off = align(off + ks, pg)
        if rs:
            print("  ramdisk @", off, "head8", d[off:off + 8].hex())
            off = align(off + rs, pg)
        if ss:
            print("  second @", off)
            off = align(off + ss, pg)
        if rec_sz:
            print("  recovery_dtbo @", hex(rec_off), "size", rec_sz)
        if dtb_sz:
            print("  dtb @", off, "size", dtb_sz, "addr", hex(dtb_addr))
    avb = d.rfind(b"AVBf")
    if avb >= 0 and avb == len(d) - 64:
        major, minor, origsz, vbmeta_off, vbmeta_sz = struct.unpack_from(">IIQQQ", d, avb + 4)
        print("  AVB footer @", avb, "v%d.%d" % (major, minor), "original_image_size", origsz,
              "vbmeta_offset", vbmeta_off, "vbmeta_size", vbmeta_sz)
        print("  vbmeta blob at offset", vbmeta_off, ":", d[vbmeta_off:vbmeta_off + 4])
    else:
        print("  no AVB footer")


if __name__ == "__main__":
    for f in sys.argv[1:]:
        inspect(f)
