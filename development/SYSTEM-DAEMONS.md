# copyfile, removefile, Libnotify, syslog

The aim is that ours can take the place of Apple's on macOS without anyone noticing: same names, install paths,
exported symbols, wire protocols, file formats and behaviour.

| project | Apple name | source | state |
|---|---|---|---|
| copyfile | `libcopyfile.dylib` | `libsystem/upstream/copyfile`, unmodified | 11 of 11 exports, all tested behaviour identical |
| removefile | `libremovefile.dylib` | `libsystem/upstream/removefile`, unmodified | 14 of 14 exports, identical |
| Libnotify client | `libsystem_notify.dylib` | `libsystem/upstream/Libnotify`, unmodified | 23 of 23 exports, identical |
| notifyd | `/usr/sbin/notifyd` | `d/darwin/notifyd` (our own, BSD) | answers 25 message ids of the 31 MIG routines |
| syslog | `libsystem_asl.dylib`, `syslogd`, `aslmanager` | `libsystem/upstream/syslog`, unmodified | `libsystem_asl` 219 of 219 exports; `syslogd` not built, the image runs FreeBSD's |

configd is in [CONFIGD.md](CONFIGD.md).

## copyfile and removefile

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
  answered.  Result on macOS 26 (GitHub runner, arm64): identical.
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

The client library (`libsystem/src/libnotify`, `make test`, CI `libnotify (macOS)`):

* Built from `upstream/Libnotify`: `libnotify.c`, `notify_client.c`, `table.c`, the MIG client stubs from
  `notify_ipc.defs` and `notify_old_ipc.defs`, and `os/collections` from Apple's Libc. Private headers the SDK lacks are
  small shims in `shim/`; `notify_probes.h` is made with `dtrace -h`.
* `os_alloc_once(OS_ALLOC_ONCE_KEY_LIBSYSTEM_NOTIFY)` is replaced by a private allocation, so our copy does not share
  globals with the system library in one process.
* `test/notify_compat.c` loads one library by path and runs: register (check, plain, signal, file descriptor, mach
  port, dispatch), post, check semantics (first check true, then false), 64-bit state, suspend and resume, cancel, bad
  tokens, NULL and empty names, two registrations of one name. Both libraries talk to the host's real notifyd: 50 lines,
  identical on macOS 26.7.2 x86_64. Registering with ours and posting with the system's (and the reverse for state)
  works.
* `make interpose-test` (SIP off): Apple's `/usr/bin/notifyutil` with ours injected watches and posts both ways. State
  written by ours and read by the system's `notifyutil -g` printed 0 (not compared with the system-only case).
* `bootstrap_look_up2` is called with flags 8 (`BOOTSTRAP_PRIVILEGED_SERVER`). `OS_UNFAIR_LOCK_DATA_SYNCHRONIZATION`,
  the `OS_REASON_*` numbers and the `xpc` event publisher declarations are from memory, not verified.

notifyd: `d/darwin/notifyd` serves libSystem's client library (subsystem 1000). Not done: `monitor_file_2`,
`regenerate`, the `_filtered_*` family, `dump`, the `com.apple.system.notify.service.*` names, access control by uid.
It is not a port of Apple's notifyd (`upstream/Libnotify/notifyd`, about 5000 lines, needs sandbox, os_log, XPC events
and private headers).

## syslog (ASL)

`libsystem_asl` is built by `libsystem/tools/small-libs.sh`; `test/asl_test.c` prints the same lines on macOS 26.7.2 and
in our full system root. There is no syslogd in that root, so delivery is not checked. The image runs FreeBSD's
`syslogd` (launchd job `com.apple.syslogd`). The `asl.h` shims in `CoreFoundation` and `Security` are declarations only.

## Not done

* Apple's `syslogd` and `aslmanager`.
* The unverified shim values above and the `QTN_*` values of the copyfile shim.
* `ditto` with our copyfile injected did not call the interposed entry points, so it is not claimed.
* The Mac tests run on x86_64 (Mac VM) and arm64 (CI).
