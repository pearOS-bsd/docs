# Code from other projects

Upstream code is kept in the `upstream/` directory of a repository, with its origin and licence in `PROVENANCE.md`. Files made by Apple that are not open source are never copied. See [Licences](LICENSES.md) and [Upstream code](UPSTREAM-INTEGRATION.md). This page is not legal advice.

| project | licence | use in pearOS |
|---|---|---|
| Apple open source (github.com/apple-oss-distributions: xnu, Libc, dyld, objc4, libdispatch, CF, Security, configd, ...) | APSL 2.0, Apache-2.0 | copied into the matching repositories |
| ravynOS | MIT frameworks, BSD base | framework sources copied into several framework repositories |
| Cocotron | MIT | used through ravynOS |
| NextBSD, NextBSD-redux | BSD-2-Clause | reference for Mach IPC, launchd and the IOKit registry |
| freebsd-launchd-mach | BSD-2-Clause | reference for launchd and libxpc |
| PureDarwin XPC | APSL | copied into `libxpc/upstream` |
| swift-corelibs | Apache-2.0 | libdispatch copied; Foundation used as a reference |
| LLVM | Apache-2.0 with exception | libc++, libc++abi, libunwind, compiler-rt |
| Reef (cutefish-reef) | BSD-3-Clause | frameworks used in `reef-frameworks` |
| GNUstep | GPL, LGPL | used by the older FreeBSD programs of the image |
| Darling | GPL-3.0 | read only |
