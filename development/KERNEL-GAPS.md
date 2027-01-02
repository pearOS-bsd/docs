# Kernel gaps against XNU (macOS 26.7.2)

What the PEAROS kernel (FreeBSD 14.5 + `darwinator`, `IOKit`) still lacks, so that Mac programs and daemons behave the
same. Audit of 2027-01-02. Not listed: disk names that are aliases and `diskN` = `rdiskN` (accepted).

## How it was checked

* Our code: `darwinator` `c90f54a`, `IOKit` `883f486`, `base` `157467d`. **Read from the source only: nothing was run on
  pearOS for this page.** "Who needs it" names typical callers; their behaviour on pearOS was not tried.
* XNU: `apple-oss-distributions/xnu` tag `xnu-12377.121.6`. The Mac VM runs `xnu-12377.161.15` (not published), macOS
  26.7.2 (25G332).
* Mac VM: `sysctl -a` (1838 lines).
* Coverage: BSD system calls of `syscalls.master`: 364 of 455 numbers have an entry (an entry may still answer ENOTSUP,
  see below). Mach traps of `syscall_sw.c`: 47 of 62. Kernel MIG routines: see the appendix.

Size: S = up to a day, M = days, L = weeks, XL = more than a month (rough).

## Gaps, ordered by what blocks real programs

| # | Gap | Evidence (our code) | Who needs it | Size |
|---|---|---|---|---|
| 1 | **Suspending and reading other threads** -- done 2027-01-02, see "Gaps 1 and 4". | `mach_suspend.c` | Stop-the-world garbage collectors, samplers, crash reporters. | done (arm64 not run) |
| 2 | **Closed 2027-01-02: sysctls** (darwinator `a461a12`). What is left is under "Gaps 2 and 9" below. | `src/syscalls_sysctl.c`, `src/darwin_cpuid.c` | | done |
| 3 | **No GPU user client (IOGPU).** The registry has an `IOAccelerator` node, but no `IOGPUDevice` client, no `IOConnectMapMemory`, no async methods. Apple's Metal cannot open a device. | `mach_ipc.c` `io_serve`: 2863 and 2866 are not served; only `iokit_user_client_trap` for IOSurfaceRoot; [REIMS-VGPU.md](REIMS-VGPU.md) | Every program that uses Apple's Metal (games, 3D, video editors, Core Image GPU paths). | XL |
| 4 | **Unknown IOKit user clients** -- errors as macOS since 2027-01-02, see "Gaps 1 and 4". Each real client is still to be written. | `mach_ipc.c` `io_uc` | Programs take their fallback path. | L per real client |
| 5 | **Closed 2027-01-02: memory and CPU figures** (darwinator `3eddbef`). What differs is under "Gaps 5, 6, 15 and 16" below. | `src/mach_info.c`, `src/darwin_stats.c` | | done |
| 6 | **Closed 2027-01-02: `libproc`.** What is not served is under "Gaps 5, 6, 15 and 16" below. | `src/syscalls_procinfo.c` | | done |
| 7 | **Open (2027-01-02).** No HID device or USB user clients; see "Gaps 7, 11-14 and 18-21". | `mach_ipc.c` registry build (about line 3540-3711), `ioregd.c`; [IOKIT-REGISTRY.md](IOKIT-REGISTRY.md) "Missing" | Game controllers, security keys, drawing tablets, keyboard remappers, printers and scanners with vendor drivers, device flashers. | L |
| 8 | **Closed 2027-01-02: APFS file calls** (clone on ZFS only; no swap on UFS with soft updates; snapshots and `searchfs` not done). What differs is under "Gap 8" below. | `src/syscalls_apfs.c`, base `patches/0007-vfs-rename-noreplace-exchange.patch` | | done |
| 9 | **Closed 2027-01-02: `fcntl` commands** (darwinator `a461a12`). What differs is under "Gaps 2 and 9" below. | `src/syscalls_fcntl.c` | | done |
| 10 | **Closed 2027-01-02, enforcement off by default: code signatures.** Signature and page hashes are verified, cdhash, `csops`, `pidversion`, AMFI entitlement rules, certificate signatures, trust cache of the image, library validation (`kern.darwinator.amfi`, 1 = report; a test image boots to the full desktop at 2). What differs: [CODE-SIGNING.md](CODE-SIGNING.md). | `darwinator/src/codesign.c` | | done (report) |
| 11 | **`utun` closed 2027-01-02** (darwinator `478524c`). `network.statistics`, IPsec, content filter and Skywalk are open. | `net_xnu_kev.c` (`SYSPROTO_CONTROL`), appendix | VPN applications (WireGuard, Tailscale, OpenVPN), `nettop`, network monitors, firewalls. | M (utun), M (nstat), XL (Skywalk) |
| 12 | **Exceptions and `ptrace` closed 2027-01-02** (darwinator `6bb0d9d`). Parts left: see below. | `mach_ipc.c` `darwin_exc_raise` comment, missing 3442/3443; `syscalls_compat.c` `darwin_ptrace` | Crashpad and Breakpad (Chrome, Electron), Sentry, `lldb`, ReportCrash. | M |
| 13 | **Memory pressure events closed 2027-01-02** (darwinator `6404cf8`). No jetsam, no `ledger`. | `syscalls_event.c` `filter_from_darwin`; appendix | `runningboardd`, `launchd` job limits, caches that must shrink under pressure (browsers, Photos). | M |
| 14 | **Closed 2027-01-02: sleep and wake messages** (darwinator `ac1bdd1`). | [IOKIT-REGISTRY.md](IOKIT-REGISTRY.md) "Missing"; `mach_ipc.c` 2865 (RootDomainUserClient is the empty answer) | Network and sync clients, media players, anything with `IORegisterForSystemPower` / `NSWorkspaceWillSleep`. | M |
| 15 | **Closed 2027-01-02: `recvmsg_x` / `sendmsg_x`.** | `src/syscalls_compat.c` | | done |
| 16 | **Closed 2027-01-02: `swtch_pri`, `swtch`, `semaphore_signal_thread`, voucher recipe, `clock_sleep`.** | `src/mach_ipc.c` | | done |
| 17 | **Sandbox enforcement is report-only by default.** Profiles of macOS's compiled format are evaluated ([SEATBELT.md](SEATBELT.md)); Apple's own `.sb` files cannot be compiled by our libsandbox (not restricted); `__mac_get_*`/`__mac_set_*` are absent. | `sandbox.c`, `SEATBELT.md` section 6 | Security, and programs that test that a denied operation fails. | L |
| 18 | **Open (2027-01-02).** No coalitions (`coalition`, `coalition_info`, `persona`). | appendix | `launchd`, `runningboardd`, Activity Monitor grouping and energy. | M |
| 19 | **Partly closed 2027-01-02: unified logging (`log show`, `log stream`).** Open: `log collect`/`config`, logging preferences, kernel log, kdebug. | `d/darwin/logd`, `d/darwin/diagnosticd`; `syscalls_compat.c` entries 177-180 | Instruments. | L (kdebug) |
| 20 | **Closed 2027-01-02: identity strings** (darwinator `3fbf131`). | `syscalls_more.c` `darwin_sysctls[]` | Programs that parse the XNU version or the model (installers, hardware checks). Decide what to claim. | S |
| 21 | **Routines on oneself closed 2027-01-02** (darwinator `3c16fab`). Routines on another task are mostly open. | appendix | Debuggers, inspection tools, some daemons. | S each |

Cheapest first, with the most effect: 2, 9, 4 (answer errors), 16, 15, then 1.

## Gaps 2 and 9 (done 2027-01-02)

**Evidence.** macOS 26.7.2 (`sysctl -a`, a probe of numbers, kinds, sizes and short buffers, a probe of every `fcntl` case)
and XNU (`bsd/kern/kern_mib.c`, `kern_newsysctl.c`, `kern_descrip.c`, `bsd/dev/i386/sysctl.c`, `osfmk/i386/cpuid.c`).
`darwinator/tests/c/sysctlfcntl.c` is one source for both systems: no failure on the Mac, none on darwinator (built
without libSystem, and built on the Mac and run on pearOS with Apple's libSystem).  Apple's `/usr/sbin/sysctl` prints
the values on pearOS.

Found on the way: `user.*` has no name in XNU's kernel either (libc answers `CTL_USER`), so it was not a gap.  The number
`{CTL_HW, HW_PAGESIZE}` answered 8 bytes, a Mac answers an `int`.  A short buffer now copies nothing (`ENOMEM`, length 0),
or `ERANGE` for a 64 bit number that does not fit an `int`.

**Closed in a second pass (same day).** `sysctl -a` and `sysctl hw` list (node numbers and `{0,2}`); one CPU identity
in `sysctl`, the comm page (capabilities, family, cache line, memory, counts) and `host_info`; `F_SETNOSIGPIPE` on pipes
and files; `F_GETLKPID`, `F_SPECULATIVE_READ`, `F_TRANSFEREXTENTS`, `F_GETPROTECTIONLEVEL` (5), `F_GLOBAL_NOCACHE`'s
previous state.  `F_SETPROTECTIONCLASS` takes 3-5 and the class stays 3: that is what the Mac VM does.

**`F_PREALLOCATE`** (`src/syscalls_prealloc.c`).  macOS 26.7.2: blocks beyond the end, size unchanged, kept after close,
used up by writes, freed by a shorter size or by removal.  UFS cannot keep blocks past the end (`fsck_ffs` clears the
inode), so a root-only file `<volume>/.preallocated/<n>` holds them and `st_blocks` counts them for the file.

**Still not as on a Mac:**

* A reservation does not survive a restart, unmount or module reload (the held file is removed at the next load or mount).
  Keeping it needs an on-disk record in the file system itself.
* A write through `mmap` or by a FreeBSD program uses the reservation up at the next check (1 s), not before the write.
* `F_PREALLOCATE` on ZFS, tmpfs and union mounts (the live ISO) is `ENOTSUP`: those cannot promise blocks to one file.
  `F_ALLOCATECONTIG` does not make the blocks contiguous; large reservations are written out with zeros (slow).
* `F_LOG2PHYS` only on UFS (ZFS has no one device offset for a byte).
* `F_GETPROTECTIONCLASS` is always 3: no data protection.
* `hw.model`/`hw.product` are `pearOS` unless the firmware says Apple (gap 20).
* `vm.page_speculative_count`, `vm.page_purgeable_count`, `vm.page_reusable_count` are 0: FreeBSD has no such pages.
* Names still missing: `vm.page_pageable_internal|external_count` and `vm.compressor*` (FreeBSD does not count anonymous
  and file pages apart, and has no compressor), `security.mac.amfi.*` (no AMFI), `machdep.pmap|memmap|xcpm|misc|tlb.*`
  (XNU internals), `kern.sched*`, `kern.hibernate*`, `kern.bootuuid`, `kern.num_threads`, and most of `net.*`, `vfs.*`
  and `debug.*`; `net.*` is not listed by `sysctl -a`.
* arm64: only the values that need no CPUID.

## Gap 8 (done 2027-01-02)

**Evidence.** macOS 26.7.2 on APFS (a probe, as user and as root) and XNU 12377.1.9 (`bsd/vfs/vfs_syscalls.c`).
`darwinator/tests/c/apfscalls.c` is one source for both systems: no failure on the Mac, none on darwinator on UFS, tmpfs,
ZFS and nullfs (built without libSystem).  Concurrent swap and rename stress on UFS (SU+J, SU, none), tmpfs and ZFS:
no panic, `fsck` and `zpool scrub` clean.  Not tested: replay of a swap from the ZIL, arm64.  The CI job `macos-behaviour` runs it on a Mac.

* `renameatx_np`: `RENAME_SWAP` exchanges any two entries (files, directories, links) atomically; either missing is
  `ENOENT`, a directory with its own ancestor `EINVAL`.  `RENAME_EXCL` is `EEXIST`.  `SWAP|EXCL` and unknown flags are
  `EINVAL`.  The kernel gets `AT_RENAME_EXCHANGE` / `AT_RENAME_NOREPLACE` (base patch 0007: UFS, ZFS, tmpfs; NOREPLACE
  also msdosfs; it also fixes a vnode reference leak of `tmpfs_rename` that FreeBSD main has).  On a kernel without the patch both flags answer `ENOTSUP`.
* `clonefileat`, `fclonefileat`: setuid/setgid stripped, owner, mode, flags, times and extended attributes kept; the ACL
  with `CLONE_ACL`.  The target appears complete or not at all.
* `freadlink` as macOS.  `exchangedata` and `copyfile` answer what APFS answers (`ENOTSUP` after the argument checks).
* `openbyid_np` and `fs_snapshot` are `EPERM` without Apple's entitlements, as on a Mac.
* `getattrlist` volume capabilities say what the file system can do (`CLONE`, `RENAME_SWAP`, `RENAME_EXCL`; never
  `SEARCHFS` or `SNAPSHOT`).

**Differs from a Mac.**

* Clones: ZFS only, regular files and symbolic links (no directory clones).  UFS and tmpfs answer `ENOTSUP`, as a
  volume without `VOL_CAP_INT_CLONE` does.  Blocks are shared only with `vfs.zfs.bclone_enabled=1`, otherwise copied.
  A hidden `.clone.*` name exists while the clone is made; flags are set after the name.  Only `FSE_CREATE_FILE` is
  reported, not `FSE_CLONE`.
* `fs_snapshot` with an entitlement and `searchfs`: `ENOTSUP`.
* `openbyid_np`: no platform-binary check; ids are the low 32 bits.
* `RENAME_NOFOLLOW_ANY`, `RENAME_RESOLVE_BENEATH`, `RENAME_SECLUDE` are accepted and not enforced.
* **UFS with soft updates (FreeBSD's default for UFS, with or without journal) does not swap**: `ENOTSUP`, and the
  volume does not claim `RENAME_SWAP` (nor does nullfs).  Soft updates have no dependencies for two entries that change
  places: our attempts panicked under load.  `RENAME_EXCL` works there.  ZFS, tmpfs and UFS without soft updates swap.
* A UFS swap (no soft updates) is atomic for other processes, not across a crash (one file may be left with both
  names; `fsck`).  A ZFS swap is one transaction.
* `RENAME_EXCL` of a name onto itself is `EEXIST` on our case-sensitive volumes (APFS case-insensitive says 0).
* A swap checks the MAC `rename_to` hook for the target, not `rename_from`.
* File system modules built for the stock `vop_rename` would ignore the flags: base ships kernel and modules together.

Found on the way, not part of this gap: on ZFS, extended attribute names that begin with `user.` (also `system.`,
`security.`, `trusted.`) fail with `EINVAL`; a Mac takes any name.

## Gaps 1 and 4 (done 2027-01-02)

darwinator `41561d4`. Evidence: xnu `osfmk/kern/thread_act.c`, `task.c`, `osfmk/i386/pcb.c`, `fpu.c`,
`osfmk/arm64/status.c`, `iokit/Kernel/IOUserClient.cpp`, `RootDomainUserClient.cpp`, IOHIDFamily, and the programs in
`darwinator/tests/mac/` run on macOS 26.7.2 and on darwinator (FreeBSD 14.5 GENERIC).

**Threads** (`src/mach_suspend.c`, `src/mach_state.c`): counted holds of threads and tasks; `thread_suspend2` tokens;
every x86 state flavor with XNU's counts (thread, float, AVX, AVX-512, exception, debug), also during a system call;
thread and task exception port calls; a suspended task takes no workqueue work; `KERN_TERMINATED` is 37. A held thread
sleeps in a kernel FPU section, so a context switch cannot overwrite the FPU state that was set for it.

**User clients** (`io_uc`, `src/iokit_methods.c`): `IOPMrootDomain`, `IOSurfaceRoot` type 0, `AppleKeyStore` and
`IOHIDSystem` open; all others answer the Mac's code and give no connection. `IOHIDSystem` types 0 and 3 need the
Apple entitlements (else `kIOReturnNoMemory`, as on the Mac). The root domain's methods and the parameter client's
answer as the Mac; `HIDParameters` has the Mac's default values.

Not as on a Mac:

* arm64 thread states are only compiled: there is no arm64 runtime to run them (`tests/mac/thrstate_arm64.c` passes
  on an Apple silicon Mac). A debug register address outside user space answers an error; XNU stores it.
* AVX-512 state is served to a thread that never used AVX-512 (Mac: `KERN_FAILURE`).
* `rdx` is not zeroed after a unix system call.
* No exception handler is inherited from `launchd`; exception messages are only `EXCEPTION_STATE` (gap 12). The
  `task_get/swap_exception_ports` calls of that gap are now served.
* The machine cannot sleep: `kPMSleepSystem` answers `kIOReturnUnsupported` in its result. The aggressiveness values are
  stored and change nothing.
* The kernel does not know the window server's keyboard and pointer state: caps lock is always off, the user is never
  idle, and `IOHIDPostEvent` / `IOHIDSetMouseLocation` answer `kIOReturnUnsupported`. `IOHIDSetParameter` is not served.
* Not run: the desktop with the new module (the test image's kernel has darwinator built in).

## Gaps 5, 6, 15 and 16 (done 2027-01-02)

darwinator `3eddbef`. Evidence: xnu `xnu-12377.121.6` (`bsd/kern/proc_info.c`, `kern_resource.c`, `uipc_syscalls.c`,
`osfmk/kern/task.c`, `thread.c`, `processor.c`, `syscall_subr.c`, `sync_sema.c`) and four programs in
`darwinator/tests/mac/` (`procinfo.c`, `taskinfo.c`, `msgx.c`, `machtraps.c`) that report 0 failures on macOS 26.7.2 and
on darwinator (FreeBSD 14.5 GENERIC, Apple's libSystem). On the Mac they run in CI.

**Served.** `task_info` with XNU's counts and errors (`TASK_VM_INFO` revisions 0-7), `thread_info` (basic, identifier,
extended, scheduling), `host_processor_info`, `processor_set_default` / `host_processor_set_priv` /
`processor_set_tasks`; `proc_info` lists, BSD and task information, descriptors and their details, current directory,
threads, regions, `proc_pid_rusage`; the batched datagram calls; the five traps. A file that was just made or renamed by a
Darwin call is put in the name cache, so `F_GETPATH` and `proc_info` give its path.

**Not as on a Mac:**

* Events: copy-on-write faults, Mach messages and system calls are 0; wakeups, disk bytes, energy, instructions, cycles
  and QoS times are 0.
* Footprint is anonymous pages in memory plus pages in swap (no ledgers, no compressor): the peak equals the current value,
  the ledger fields are 0, `limit_bytes_remaining` is the physical memory.
* Priorities are `31 - nice` (no decay). Thread names keep 19 characters. On arm64 there is no thread handle (thread ids
  are listed instead); arm64 was not run.
* `fi_openflags` lacks `FWASWRITTEN`; "shared descriptor" comes from the reference count; TCP timers and flags are 0.
* Paths come from FreeBSD's name cache: a file whose entry was dropped, or a second hard link, may have none. The loader
  copies a Mach-O's segments instead of mapping the file: the executable's regions are named from its address range, and
  `dyld`'s regions have no path.
* Regions: user tag, behaviour, dirtied pages are 0.
* Not served: coalitions, fileports, workqueue information, `PROC_PIDFDKQUEUE_EXTINFO`, user pointers, dynamic kqueues,
  kernel event/control socket details (`soi_proto` of those kinds).
* Vouchers keep only the user-data attribute. `recvmsg_x` receives message by message; its limit (100) is not a sysctl.

## Gaps 7, 11-14 and 18-21 (2027-01-02)

Compared with macOS 26.7.2 with the tests of `darwinator/tests/mac` (same source on both); x86_64 only, arm64 not run.
They reach an image with the next base release (its `DARWINATOR_COMMIT`).

**20, identity.** `kern.version` is a `Darwin Kernel Version 25.6.0 ... root:xnu-...` string, i.e. it claims Apple's XNU build and date;
`kern.osbuildconfig` is `release`; `hw.model` is the firmware's product name (`VirtualMac` without one).

**12, exceptions.** `DEFAULT`, `STATE` and `STATE_IDENTITY` messages, thread then task handler, before the signal handler, `EXC_CRASH`;
`ptrace` trace-me, attach, continue, step, detach, kill, deny-attach (`tests/mac/excport.c`, `ptrace.c`).  Open: corpses,
`task_for_corpse`, host exception ports (ReportCrash), `EXC_RESOURCE` and `EXC_GUARD`, `IDENTITY_PROTECTED` behaviors, `PT_ATTACHEXC`,
`PT_SIGEXC` and `PT_THUPDATE` (so `lldb` and `debugserver` do not work), a step of a blocked thread ends only when its call returns,
`SA_RESETHAND` is reset even when a Mach handler took the fault.  Crashpad was not tried.

**11, kernel controls.** `com.apple.net.utun_control` on a `tun(4)` interface renamed `utunN` (`tests/mac/utun.c`).  Open:
`com.apple.network.statistics` (`nettop`), IPsec and content filter controls, Skywalk.  No VPN program was tried.

**14, sleep.** `IORegisterForSystemPower` clients get WillSleep (the suspend waits 30 s for `IOAllowPowerChange`), WillPowerOn,
HasPoweredOn; `IOPMSleepSystem` suspends (root or a uid of 501 and up: there is no console user check).  No idle sleep, so no
CanSystemSleep; power assertions have no effect in the kernel; no dark wake.  Tried with ACPI S3 in QEMU (`tests/mac/sleepnotify.c`),
not on real hardware, and the screen of a virtual GPU without a DRM driver stays off after the wake.

**13, memory pressure.** `EVFILT_MEMORYSTATUS`, `EVFILT_VM`, `kern.memorypressure_manual_trigger`, `memorystatus_control`.  Differences:
the level is looked at once a second; every listener is told (XNU tells one note per process and only processes above a footprint); no
jetsam, idle exit or memory limits (limits are accepted and dropped); the priority list (commands 1 and 35) is not served; root is asked
where XNU also takes an entitlement; no `ledger`.

**21, Mach routines on oneself** (`tests/mac/machself.c`).  Left: purgeable memory stays non-volatile; a port's queue limit is kept and
read back but not enforced (a send blocks at 64 messages); the name port of a task is its task port and only for oneself; the task
category is always unspecified.  Most routines of the appendix that act on another task are still not served.

**18, coalitions: not done.**  Nothing of ours creates coalitions, and what Apple's `launchd` does with them needs the spawn attribute,
inheritance, the resource accounting and `PROC_PIDCOALITIONINFO` together; only a privileged coalition may call them, so a test program
on a Mac cannot check them.

**19, unified logging: partly done** (`d/darwin/logd`, README there).  `logd` is Apple's `libfirehose_server` with a writer of tracev3,
timesync, uuidtext and shared cache string files.  Checked: Apple's `log show --archive` on macOS 26.7.2 reads the files written on
pearOS; Apple's `log show` run on pearOS reads the local store and the live buffers over `com.apple.logd.admin`.  Darwinator needed no
change for the daemon; `log show` needs `kern.bootsessionuuid` (in darwinator since 2026-12-25, older kernels make `log` trap).  There
is one timesync file for every boot: `log` reads only the first by name, so one file per boot hid every boot but the first.

`log stream` works (`d/darwin/diagnosticd`, README there): Apple's `log` on pearOS gets the messages of Apple's and of our
`libsystem_trace` through our `diagnosticd`.  darwinator's comm page holds the configuration word at `0x7fffffe00048`, set with
`host_set_atm_diagnostic_flag` (a base release with it is needed).  Not done in it: the kernel log stream (`/dev/oslog_stream`), the
reflect listener, signposts, trace and state dumps from our `libsystem_trace`.

Console (`apps/console`) on pearOS: live streaming, Pause, Reload, Errors and Faults and the report lists work.  A report list that is
first opened after a stream was paused stays blank (cause not found), the device is named "Unknown", and `open` from a root shell
failed with -10822.  The test image has no `/usr/bin/log` (without it Console tails `/var/log/messages`).

Not done: `log collect` and `log config`, logging preferences, persistence of info and debug messages, `/dev/oslog` (kernel log),
`kern.kdebug`, Apple's rotation and TTL policy.  Our own `libsystem_trace` (used without Apple's libraries) records subsystems with a
tracepoint where Apple's writes the metadata buffer.

**7, HID and USB user clients: not done.**  `IOHIDDevice`, `IOHIDEventService` and `IOUSBLib` are each a large interface; they need real
devices (or USB passthrough) to compare.

## Appendix: numbers that have no entry

Regenerate with a script that compares `bsd/kern/syscalls.master`, `osfmk/kern/syscall_sw.c` and the `.defs` files with
the tables of `darwinator/src`.

**BSD system calls (89):** getfsstat 18, oslog_coproc_reg 67, oslog_coproc 68, nfssvc 155, getfh 161, sigreturn 184
(the kernel's own trampoline does not use it), sys_panic_with_data 185, fsgetpath_ext 217, openat_dprotected_np 218,
fhopen 248, semsys 251, msgsys 252, shmsys 253, sys_settid 285, setsgroups/getsgroups/setwgroups/getwgroups 287-290,
identitysvc 293, sys_settid_with_pid 311, audit 350, setaudit_addr 358, auditctl 359, ledger 373, `__mac_*` 380, 382-390,
424-426, audit_session_self 428, audit_session_port 432, pid_hibernate 435, pid_shutdown_sockets 436,
memorystatus_control 440, peeloff 449, socket_delegate 450, proc_uuid_policy 452, coalition 458, coalition_info 459,
proc_trace_log 477, guarded_open_dprotected_np 484, mremap_encrypted 489,
netagent_trigger 490, stack_snapshot_with_config 491, microstackshot 492, grab_pgo_data 493, persona 494,
mach_eventlink_* 496-498, `__nexus_*` 503-509, `__channel_*` 510-514, net_qos_guideline 525, ntp_adjtime 527,
ntp_gettime 528, mach_bridge_remote_time 531, coalition_ledger 532, task_inspect_for_pid 538, task_read_for_pid 539,
tracker_action 546, debug_syscall_reject 547-548, map_with_linking_np 550, record_system_event 552,
coalition_policy_set/get 556-557.

**Mach traps (9):** 13 task_dyld_process_info_notify_get, 48/49/51-53 macx_*, 58 pfz_exit,
63 mach_vm_reclaim_update_kernel_accounting,
88 exclaves_ctl, 96 debug_control_port_for_pid.

**MIG routines not served** (x86_64 macOS branch of each `.defs`):

| subsystem | not served / routines |
|---|---|
| mach_port (3200) | 24 / 42 |
| task (3400) | about 30 / 51 |
| thread_act (3600) | about 15 / 28 |
| mach_vm (4800) | about 19 / 29 |
| mach_host (200) | 19 / 25 |
| host_priv (400) | 16 / 18 |
| processor, processor_set | 10 / 10 |
| `host_get_special_port` and other ids tested with `id ==` | counted as served |
| clock (1000) | `clock_alarm` |
| device.defs, IOKit (2800) | 45 / 90 (many are old forms replaced by `_bin` variants) |

## Testing a kernel: boot to the desktop (2027-01-02)

A darwinator or PEAROS kernel change is not tested until a login has reached the desktop and it stays there:
`sh scripts/testimage/desktopcheck.sh PORT` (pearos-skill) on a test VM: Finder, Dock, SystemUIServer, ControlCenter and
NotificationCenter run, are not restarted and nothing crashes for 60 s, and the screen has the Finder menu bar. The ISO
boot test also fails when the serial console shows a crash loop.

Build a test kernel from `src-amd64.txz` of the base release that the image was made from (the patched sources, same patch
level as its modules), not from another FreeBSD source tree.

Case of 2027-01-02: every desktop program crashed at 0x50 on darwinator main. The kernel was right: the Sandbox call "is
this profile built in" now answers as macOS (not for `com.apple.pboard`), so libsandbox reads the profile file, and neither
the image nor an old Mac cache disk had one. The Mac's `pboard` exited, `CFPasteboardCreate` answered NULL, and our
`CFPasteboardSetTelemetry(NULL)` read through it (the Mac's returns -1; observed on macOS 26.7.2, as are
`SetPasteVerificationToken` and `SetPasteboardValidationCallbacks`; `AddUserPasteAuthToken` returns; the other pasteboard
calls crash on a NULL there too). Fixes: CoreFoundation 123bcc9; iso 64fda66 (`data/sandbox`, profiles of our own for
`com.apple.pboard` and `com.apple.securityd`, the Mac's `Sandbox/Profiles` linked over them at boot). The Mac's
`com.apple.pboard.sb` imports `system.sb`, so the Mac's profiles work only as the whole folder.

Differs from a Mac: our two profiles allow everything (Apple's deny by default).  See [SEATBELT.md](SEATBELT.md).

