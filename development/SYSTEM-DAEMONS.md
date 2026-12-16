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
| Libnotify client | `libsystem_notify.dylib` | `libsystem/upstream/Libnotify` (pristine, `715d461`) | yes, unmodified sources + MIG stubs, private dylib | one program against both, talking to the real notifyd of the host: 50 lines identical, both directions of the wire protocol; `notifyutil` run with ours injected | **23 of 23 exports**, tested on the Mac VM (macOS 26.7.2 x86_64) |
| notifyd (daemon) | `/usr/sbin/notifyd` | `d/darwin/notifyd` (our own, BSD) and `upstream/Libnotify/notifyd` (Apple's, not built) | ours only | `notifytest` against the libSystem of the Mac | answers 25 message ids of the 31 MIG routines; not a port of Apple's notifyd |
| syslog | `libsystem_asl.dylib`, `/usr/sbin/syslogd`, `aslmanager`, `newsyslog`, `syslog` | `libsystem/upstream/syslog` (pristine, `69d8586`) | no | no | sources only; nothing built |
| configd | `SystemConfiguration.framework`, `/usr/libexec/configd`, `scutil`, `scselect` | `SystemConfiguration/upstream/configd` (pristine, `585b7f2`) | no | export inventory only (macOS CI) | of 1125 exports of the system framework, 1059 are named in Apple's open source; 66 are not (VPNConfiguration*, a few keys); nothing built |

"A stub is not an implementation": the 11 + 14 + 23 exports are the real code of Apple's open source built as it is, not stubs.
Fraction of the needed symbols: copyfile 11/11, removefile 14/14, libsystem_notify 23/23.  Not implemented at all (sources
stored only): libsystem_asl and syslogd, SystemConfiguration and configd, and the full Apple notifyd (ours is a smaller
daemon of our own).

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

**Client library, done as a second slice** (`libsystem/src/libnotify`, `make test`, CI `libnotify (macOS)`, also run on the Mac VM):
* Built from `upstream/Libnotify` unmodified: `libnotify.c`, `notify_client.c`, `table.c`, the MIG client stubs generated by
  `mig` from `notify_ipc.defs` and `notify_old_ipc.defs`, and `os/collections` (`libsystem_collections`) from our copy of Apple's
  Libc (`upstream/Libc/collections`).  The private headers the SDK lacks are small shims in `shim/` (atomics, alloc_once,
  assumes, log simple, bootstrap_priv, xpc private, lock/reason); `notify_probes.h` is generated with `dtrace -h`.
* `os_alloc_once(OS_ALLOC_ONCE_KEY_LIBSYSTEM_NOTIFY, ...)` is replaced by a private allocation on purpose: with Apple's key,
  our copy would share the globals of the system's libsystem_notify in the same process.
* Export list: the 23 symbols the system library exports (`dyld_info -exports`, same as Apple's `GCC_SYMBOLS_PRIVATE_EXTERN`
  build); **23 of 23 are defined by ours**, nothing extra exported.
* `test/notify_compat.c` loads one library by path and runs: register check/plain/signal/file descriptor/mach port/dispatch,
  post, check semantics (first check true, then false), state get/set (64 bit), suspend/resume, cancel, bad tokens, NULL and
  empty names, two registrations of one name, state shared per name.  Both talk to the **real notifyd of the host**.  Result:
  50 transcript lines, **identical** (macOS 26.7.2 x86_64 on the Mac VM; the arm64 runner result is in the CI log).  A third
  run registers with ours and posts with the system's library (and the reverse for state): works, so the wire protocol is
  compatible in both directions.
* `make interpose-test` (Mac VM, SIP off): Apple's own `/usr/bin/notifyutil` (a platform binary) is started with
  `DYLD_INSERT_LIBRARIES` pointing at our dylib (every export renamed `pear_<name>` and routed by an interpose table).  Ours
  watches while the system's `notifyutil -p` posts: the watcher gets it; the system's `notifyutil -1` watches while ours
  posts: it gets it.  The interposer log lists `notify_register_mach_port`, `notify_post`, `notify_register_plain`,
  `notify_set_state`, `notify_cancel -> ours`.  State written by ours and read by the system's `notifyutil -g` printed 0 (the
  state of a name does not outlive its last registration; not compared with the system-only case, so not claimed).
* Evidence for the shims: `bootstrap_look_up2(..., flags)` is called with `r8d = 8` (`BOOTSTRAP_PRIVILEGED_SERVER`) in the
  system library (`dyld_info -disassemble`).  Still from memory, not verified: `OS_UNFAIR_LOCK_DATA_SYNCHRONIZATION`,
  the `OS_REASON_*` numbers (fault path only), the `xpc` event publisher declarations (notifyd side only).

**notifyd (the daemon)**: `d/darwin/notifyd` (our own, BSD) serves the real client library of libSystem (subsystem 1000).  Of the
31 routines of `notify_ipc.defs`, 25 message ids are handled.  Not done: `monitor_file_2`, `regenerate`, the `_filtered_*` family
(sandbox), `dump`, the special names (`com.apple.system.notify.service.*`), access control by uid.  It is not a port of Apple's
`notifyd` (`upstream/Libnotify/notifyd`, 5000 lines, needs sandbox, os_log, XPC events and many private headers).  Next step:
run our `libnotify_pear.dylib` client against OUR notifyd on FreeBSD, and Apple's `notifyutil`/clients against it.

## syslog (ASL)

`upstream/syslog` holds `libsystem_asl`, `syslogd`, `aslmanager`, `newsyslog`, the `syslog` tool.  On macOS 26 `syslogd`
still exists but logging is the unified log; `asl_*` calls are kept for old programs.  Nothing built.  The shims in
`CoreFoundation/compat/apple/asl.h` and `Security/compat/asl.h` are declarations only.  Decision: take `libsystem_asl`
first (it is what real programs import), `syslogd` second; both as the same "private dylib, diff against the system's"
slice used for copyfile.

## configd / SystemConfiguration

`SystemConfiguration/upstream/configd` is the full Apple source (405 files).  `tools/inventory.sh` (macOS CI, workflow
`inventory (macOS)`) counts the exports of the system framework (macOS 26, arm64e runner): **1125 exports; 1059 are named in
`upstream/configd/SystemConfiguration.fproj` (94 %); 66 are not** (the `VPNConfiguration*` family and a few `kVPN*` /
`kSCDynamicStoreUseHostServer` keys: closed code).  That says the source to build the framework from exists; it is not built.
The daemon needs `SCDynamicStore` over MIG (`config.defs`), plugins (`IPMonitor`, `KernelEventMonitor`, `PreferencesMonitor` ...)
that use IOKit, `getifaddrs` and BSD routing sockets (the BSD side exists on FreeBSD, with differences), and `notify` (now available
as an Apple-built client).  Nothing built.

## Not done (and why)

* syslog and configd are not built: each needs a chain of private-header shims like the ones found for Libnotify (about 12
  CI/VM cycles each), and the macOS CI queue was 5 to 10 minutes per cycle.
* The shims marked "not verified" above, and `QTN_*` values in the copyfile shim.
* Not run on FreeBSD: all of this is Mach-O code that runs in the Mac's libSystem world.  What the FreeBSD side still needs is
  our notifyd to be checked against `libnotify_pear.dylib` and Apple's clients (see the Libnotify section).
* `make interpose-test` needs SIP off for platform binaries; the copyfile and libnotify ones were run on the Mac VM (the VM was
  started with `reims-ctl start mac` under `flock /tmp/macvm.lock`, 8 GB, nothing replaced on its disk: the test files lived in
  `~/pear-wf-system-daemons`, removed afterwards; VM shut down and stopped).  `/bin/cp` with ours injected: the interposer log
  shows `fcopyfile` and `copyfile_state_alloc -> ours` and the copied tree (with an extended attribute) equals the system's.
  `/usr/bin/ditto` with ours injected loaded the interposer but did not call the interposed entry points that we log (it copies
  another way), so ditto is not claimed.
* Earlier in the run the lock `/tmp/macvm.lock` was held by another agent; two read-only ssh commands (`uname`, `csrutil
  status`, `uptime`) were sent to the running VM before that was noticed.  No change was made.
* x86_64 and arm64: the Mac VM is x86_64, CI is arm64; the Makefiles use `uname -m`.
