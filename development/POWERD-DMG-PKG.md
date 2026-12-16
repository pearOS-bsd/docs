# Battery (powerd), names (mDNSResponder), .dmg and .pkg (2026-12-15)

Open-source pieces brought in for four gaps of `GAP-AUDIT-2026-12-15.md`.  All on branches, **not merged**.

| what | branch | details |
|---|---|---|
| `powerd`: `com.apple.PowerManagement.control` | `d` and `iso` `feature/powerd` | `d/darwin/powerd/README.md` |
| getaddrinfo of Mac programs (`sendmsg`/`recvmsg` control messages) | `darwinator` `fix/scm-rights-on-main` | `tests/c/scmrights.c` |
| check of names as a Mac program resolves them | `d` `feature/mdns-check` | `bsd/mdnsd/README.md` |
| `.dmg`: ADC, LZFSE, LZMA; `hdiutil` | `iso` `feature/dmg` | `iso/dmg/` |
| `installer -pkg X -target Y` | `iso` `feature/installer` | `iso/pkg/README.md` |

## Decisions
* **powerd is our own program, not a port.**  Apple's PowerManagement (APSL 2.0) sits on `IOPMrootDomain`, `AppleSmartBattery` and private libraries.  Its sources and IOKitUser's `powermanagement.defs` give the protocol, keys and arithmetic.  The client is the real `IOKit.framework` of the Mac, and `pmset` is Apple's own program.
* **`pmset` is not built.**  Apple's runs against our daemon (it comes from the user's Mac; `macdeps` does not copy `/usr/bin/pmset` yet).
* **mDNSResponder** is FreeBSD's package of Apple's 2881.120.11 and was not the problem: the kernel module was.  Darwin aligns control messages to 4 bytes, FreeBSD to 8, so no Mac program could pass a descriptor.
* **hdiutil** and the package reader come from pearOS-bsd/reef-src (BSD-3), LZFSE is Apple's reference code (BSD-3).  `attach` / `detach` are not provided.

## Open
* A physical battery; the Control Center's battery item with this powerd.
* Images made by the Mac's `hdiutil` (the Mac VM was down): in particular ADC, and whether the Mac reads our `ULMO` (the encoder writes the raw `.lzma` form, our reader accepts that and xz).
* `installer` against the Mac's (messages, receipts), `.bom`, `pkgutil`.
* The two branches `iso` `feature/dmg` and `feature/installer` add a line after the same line of `build.sh`: keep both when merging.
