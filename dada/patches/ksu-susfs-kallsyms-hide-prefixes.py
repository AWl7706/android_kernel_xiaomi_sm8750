#!/usr/bin/env python3
"""Local hardening for CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS.

Run from the kernel source root (after applying the SUSFS 50 patch). Upstream's
`ksu_susfs_prefixes[]` in scripts/kallsyms.c is an exact-match snapshot of one
KernelSU tree's symbol names; it leaves a few ksu_/susfs_ names in the generated
kallsyms table (build-specific __initcall__kmod_kernelsu__N_... name, newer symbols,
and ~138 names when the KSU tree is SukiSU Nova). This adds prefix matching so the
table has 0 residuals.
"""
p = "scripts/kallsyms.c"
s = open(p).read()
old = ("\tif (ksu_susfs_symbol_hide)\n"
       "\t\tfor (p = ksu_susfs_prefixes; *p; p++)\n"
       "\t\t\tif (!strcmp(name, *p))\n"
       "\t\t\t\treturn true;\n")
if "dada-hardening-begin" not in s:
    assert old in s, "kallsyms.c: ksu_susfs hide block not found"
    new = (
        "\tif (ksu_susfs_symbol_hide) {\n"
        "\t\t/* dada-hardening-begin: the upstream list is an exact-match snapshot of one\n"
        "\t\t * KernelSU tree's symbols; also hide by KSU/SUSFS naming prefixes so other\n"
        "\t\t * KernelSU derivatives (e.g. SukiSU Nova) and build-specific symbol names\n"
        "\t\t * (__initcall__kmod_kernelsu__N_...) are covered too. */\n"
        "\t\tstatic const char * const ksu_susfs_hide_prefixes[] = {\n"
        "\t\t\t\"ksu_\", \"susfs_\", \"__ksu_\", \"__kcfi_typeid_ksu\",\n"
        "\t\t\t\"__kcfi_typeid_susfs\", \"__initcall__kmod_kernelsu__\",\n"
        "\t\t\tNULL\n"
        "\t\t};\n"
        "\t\tconst char * const *q;\n\n"
        "\t\tfor (q = ksu_susfs_hide_prefixes; *q; q++)\n"
        "\t\t\tif (!strncmp(name, *q, strlen(*q)))\n"
        "\t\t\t\treturn true;\n"
        "\t\t/* dada-hardening-end */\n"
        "\t\tfor (p = ksu_susfs_prefixes; *p; p++)\n"
        "\t\t\tif (!strcmp(name, *p))\n"
        "\t\t\t\treturn true;\n"
        "\t}\n")
    open(p, "w").write(s.replace(old, new, 1))
print("kallsyms prefix hardening: OK")
