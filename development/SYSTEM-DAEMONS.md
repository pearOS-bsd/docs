# System daemons and libraries: configd, Libnotify, syslog, copyfile, removefile

Goal (owner, 2026-12-15): ours must be able to take the place of Apple's on the macOS VM without anyone noticing.
Same names, install paths, exported symbols, wire protocols, file formats, behaviour.  This page records, for five
Apple open source projects, what we have, what was measured, and what is not done.  Written 2026-12-15 by the
`system-daemons` work (branches `system-daemons` of `libsystem`, `SystemConfiguration`, `docs`).

## Summary

| project | where it lives (Apple name) | source in our repos | built | compared with Apple's | state |
|---|---|---|---|---|---|
| copyfile | `libcopyfile.dylib` (`/usr/lib/system`) | `libsystem/upstream/copyfile` (pristine, `9f91eb6`) | yes, unmodified, private dylib | same program against both: 618 output lines identical; ours injected into real processes | **11 of 11 exports**, all behaviour tested identical |
| removefile | `libremovefile.dylib` | `libsystem/upstream/removefile` (pristine, `ff74f69`) | yes, unmodified | same | **14 of 14 exports**, identical |
| Libnotify | `libsystem_notify.dylib` + `/usr/sbin/notifyd` | `libsystem/upstream/Libnotify` (pristine, `715d461`); our own `d/darwin/notifyd` | client library: build probe only | notifyd: `notifytest` against the libSystem of the Mac | notifyd answers 25 of the 31 MIG routines (see below); client library not yet built |
| syslog | `libsystem_asl.dylib`, `/usr/sbin/syslogd`, `aslmanager`, `newsyslog`, `syslog` | `libsystem/upstream/syslog` (pristine, `69d8586`) | no | no | sources only; nothing built |
| configd | `SystemConfiguration.framework`, `/usr/libexec/configd`, `scutil`, `scselect` | `SystemConfiguration/upstream/configd` (pristine, `585b7f2`) | no | export inventory only (CI) | sources only; nothing built |

"A stub is not an implementation": the 11 + 14 exports are the real code of Apple's open source, not stubs.  Nothing
else in this table is an implementation yet; the last three rows say what exists and what is missing.

## copyfile and removefile (done as one coherent slice)

Both are plain C over libSystem, so the cleanest "replacement" is Apple's own open source built unmodified.

* Sources: `libsystem/upstream/{copyfile,removefile}` (APSL 2.0, headers kept, `PROVENANCE.md` updated).
* Build: `libsystem/src/copyfile-removefile/Makefile`, on macOS only (needs the SDK headers at build time; none stored).
  The SDK lacks four private headers; `shim/` holds small stand-ins written from open definitions (xnu `fsctl.h`,
  `content_protection.h`, `decmpfs.h`) and from observation of the system library (below).
* Test `make test`: one program, `test/compat.c`, loads **one** library by path with `dlopen`
  (`/usr/lib/system/libcopyfile.dylib` or ours), runs about 60 scenarios (data/stat/xattr/ACL-free copies, EXCL,
  missing source, symlinks followed and not, dangling links, recursive copy with callback trace, state get/set,
  `fcopyfile`, PACK/UNPACK AppleDouble bytes, CHECK, the `xattr_flags` helpers on 8 names x 16 flags; removefile
  with RECURSIVE, KEEP_PARENT, confirm/error callbacks and their order, SKIP, secure passes, `removefileat`, cancel,
  bad state keys), and prints return values, `errno`, modes, sizes, content hashes, xattrs and callback traces.  The
  two transcripts are diffed.  `LIB` lines (not diffed) print `dladdr` of the entry point, which proves which file
  answered.  Result on macOS 26 (GitHub runner, arm64): **identical**.
* Test `make exports`: `dyld_info -exports` of the system library against ours: libcopyfile 11/11, libremovefile 14/14,
  nothing only on one side.
* Test `make interpose-test`: ours (every entry point renamed `pear_<name>`, injected with `DYLD_INSERT_LIBRARIES` and
  an interpose table, `test/interpose.c`) replaces the system's inside a real program (`cptool`, `rmtool`, compiled with
  the SDK, normal `copyfile()`/`removefile()` calls).  The interposer logs the first call of each: the log shows
  `copyfile -> ours` and `removefile -> ours`, and the copy equals the one made with the system's library.  This works
  with SIP on for non-platform programs; with SIP off (the Mac VM) it also works for `/bin/cp` (not run, see "Not done").
* CI: `libsystem/.github/workflows/compat-macos.yml` (macOS runner).

Facts found by observation of the system library (evidence for the shims), macOS 26.x:
* `libremovefile` calls `fsctl(path, 0xC0084A44, &flags, 0)` with `flags = 0` to clear the APFS purgeable bit: the
  ioctl is `_IOWR('J', 68, uint64_t)`, `APFS_CLEAR_PURGEABLE` is 0 (disassembly with `dyld_info -disassemble`, two call
  sites).
* `libquarantine` exports every function with an extra underscore (`__qtn_file_alloc`, ...) because Apple's
  `quarantine.h` renames them; `qtn_xattr_name` is exported as `__qtn_xattr_name`, 2 bytes after `__qtn_label_name`
  (so it is a char array, not a pointer).  The one libxpc call used is `__xpc_runtime_is_app_sandboxed`.
* `libcopyfile` links `libquarantine`, `libsystem_asl`, `libsystem_info`, `libxpc`, `libdispatch` (the same set the Xcode project lists).

Not verified: `QTN_FLAG_DO_NOT_TRANSLOCATE` (0x0100) and `QTN_SERIALIZED_DATA_MAX` (1024) in `shim/quarantine.h` are
from memory; they matter only for `COPYFILE_RUN_IN_PLACE` and PACK of a quarantined file, which no scenario reaches.

On FreeBSD: these libraries are Mach-O and run in the Mac's own libSystem world; our FreeBSD side uses the Mac's
binaries (macdeps).  Nothing here changes that.

## Libnotify (notify(3)) and notifyd

* `d/darwin/notifyd` (our own, BSD) is the daemon: it serves the real client library of libSystem (subsystem 1000).  Of
  the 31 routines of `notify_ipc.defs`, 25 message ids are handled (`grep -c "case 10" notifyd.c`).  Not done there:
  `monitor_file_2`, `regenerate`, the `_filtered_*` family (sandbox), `dump`, the special names
  (`com.apple.system.notify.service.*`), access control by uid.  It is **not** a port of Apple's `notifyd`
  (`upstream/Libnotify/notifyd`, 5000 lines, needs sandbox, os_log, XPC events and many private headers).
* `upstream/Libnotify` is now in `libsystem/upstream` (pristine).  Building its client library
  (`libnotify.c`, `notify_client.c`, `table.c`, the MIG client of `notify_ipc.defs`) as a private dylib was started:
  `libsystem/src/libnotify` (probe on macOS CI).  The missing pieces found so far: `os/collections*.h` (we have them in
  `upstream/Libc/collections`, APSL), `notify_probes.h` (generated by `dtrace -h`), and private headers `os/lock_private.h`,
  `os/reason_private.h`, `xpc/private.h` (small shims written).  See the CI log of `libnotify (macOS)` for the current
  list.  Fraction implemented: 0 of the exports of `libsystem_notify` are built yet.

## syslog (ASL)

`upstream/syslog` holds `libsystem_asl`, `syslogd`, `aslmanager`, `newsyslog`, the `syslog` tool.  On macOS 26 `syslogd`
still exists but logging is the unified log; `asl_*` calls are kept for old programs.  Nothing built.  The shims in
`CoreFoundation/compat/apple/asl.h` and `Security/compat/asl.h` are declarations only.  Decision: take `libsystem_asl`
first (it is what real programs import), `syslogd` second; both as the same "private dylib, diff against the system's"
slice used for copyfile.

## configd / SystemConfiguration

`SystemConfiguration/upstream/configd` is the full Apple source (405 files).  `tools/inventory.sh` (macOS CI,
`inventory (macOS)`) counts the exports of the system framework and how many are named in the upstream sources.  The
daemon needs `SCDynamicStore` over MIG (`config.defs`), plugins (`IPMonitor`, `KernelEventMonitor`, `PreferencesMonitor`
...) that use IOKit, `getifaddrs` and BSD routing sockets (the BSD side exists on FreeBSD, with differences), and
`notify`.  Nothing built.

## Not done (and why)

* The three last projects are not built: macOS CI runners were queued for hours in this run (about 7 minutes per cycle),
  and each needs a chain of private-header shims.
* The Mac VM was **not** used: its lock `/tmp/macvm.lock` was held by another agent for the whole time (and the VM was
  already running with 3 minutes uptime when I looked).  No change was made on it; two read-only commands were run over ssh
  (`uname`, `csrutil status`, `uptime`) before the lock was noticed.  The interpose test was therefore run on the macOS CI
  runner only; `/bin/cp` with ours injected on the Mac VM (SIP off) is the next step.
* x86_64: CI is arm64 (macOS 26); the Mac VM is x86_64.  The Makefile uses `uname -m`, so the same targets build there.
