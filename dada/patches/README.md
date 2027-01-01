# Reference patches

The kernel-side SUSFS changes are committed directly in this branch on top of the
upstream `lineage-24.0` base (see the first commit of the `dada-susfs` branch); the
upstream source is `simonpunk/susfs4ksu` branch `gki-android15-6.6` at
`07b2a14499589df95de0cec1acb9d65054ba118e` (v2.4.0).

This directory keeps copies of the patches that are applied at build time or that
document the local rebase:

* `kernelsu-10_enable_susfs_for_ksu.patch` — KernelSU-side SUSFS patch from the same
  `susfs4ksu` commit; applied by `dada/build.sh` to the official KernelSU checkout
  (`VARIANT=ksu`). SukiSU Nova `builtin` already contains the equivalent code.
* `ksu-susfs-kallsyms-hide-prefixes.py` — the kallsyms prefix-hardening transformation
  applied on top of the SUSFS 50 patch before it was committed. It is already part of
  the committed `scripts/kallsyms.c`; kept for reference.

Note: the top-level kernel `.gitignore` ignores directories named `patches`, so these
files are force-added to the repository.
