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
| 1 | **Suspending and reading other threads** -- done 2027-01-02, see "Gaps 1 and 4". | `mach_suspend.c` | Stop-the-world garbage collectors, samplers, crash reporters. | done (amd64) |
| 2 | **Closed 2027-01-02: sysctls** (darwinator `a461a12`). What is left is under "Gaps 2 and 9" below. | `src/syscalls_sysctl.c`, `src/darwin_cpuid.c` | | done |
| 3 | **No GPU user client (IOGPU).** The registry has an `IOAccelerator` node, but no `IOGPUDevice` client, no `IOConnectMapMemory`, no async methods. Apple's Metal cannot open a device. | `mach_ipc.c` `io_serve`: 2863 and 2866 are not served; only `iokit_user_client_trap` for IOSurfaceRoot; [REIMS-VGPU.md](REIMS-VGPU.md) | Every program that uses Apple's Metal (games, 3D, video editors, Core Image GPU paths). | XL |
| 4 | **Unknown IOKit user clients** -- errors as macOS since 2027-01-02, see "Gaps 1 and 4". Each real client is still to be written. | `mach_ipc.c` `io_uc` | Programs take their fallback path. | L per real client |
| 5 | **Memory and CPU figures are missing.** `task_info` knows flavors 5, 15, 17, 20, 28 only: no `TASK_VM_INFO` (phys_footprint), `TASK_EVENTS_INFO`, `TASK_THREAD_TIMES_INFO`, `TASK_POWER_INFO`. CPU times are zero. `thread_info` has no times. `host_processor_info` (204) and `processor_set_tasks` are absent. | `mach_ipc.c` cases 3405, 3612; appendix | Browsers and Electron applications (memory accounting), Activity Monitor, `top`, monitoring tools, profilers. | M |
| 6 | **`libproc` is a subset.** `proc_info` serves list-all-pids, BSD info, short info, task info (size and threads only), path, unique id. Missing: open files and their details (`PROC_PIDLISTFDS`, `PIDFDINFO`), current directory (`VNODEPATHINFO`), threads, memory regions, `proc_pid_rusage`, list by user / group / parent, coalition info. | `syscalls_proc.c` `darwin_proc_info` (other flavors and callnums: ENOTSUP) | `lsof`, Activity Monitor, terminals (the new tab's directory), installers and updaters ("is this file in use"), `tccd`. | M |
| 7 | **No HID device or USB user clients.** Only `IOHIDSystem`: no `IOHIDDevice`, `IOHIDEventService` or `IOUSBLib` plug-in interfaces. Input reaches programs through the window server only. | `mach_ipc.c` registry build (about line 3540-3711), `ioregd.c`; [IOKIT-REGISTRY.md](IOKIT-REGISTRY.md) "Missing" | Game controllers, security keys, drawing tablets, keyboard remappers, printers and scanners with vendor drivers, device flashers. | L |
| 8 | **APFS file calls.** `clonefileat`, `fclonefileat`, `fs_snapshot`, `exchangedata`, `searchfs`, `copyfile` (syscall), `openbyid_np`, `freadlink` answer ENOTSUP. `renamex_np` / `renameatx_np` with any flag (`RENAME_SWAP`, `RENAME_EXCL`) answers ENOTSUP. | `syscalls_compat.c` `darwin_compat[]`, `darwin_renameatx` | Safe-save in applications and languages (RENAME_SWAP, RENAME_EXCL), updaters, installers, package managers, Time Machine. | S for RENAME_EXCL, M for swap and clone, L for snapshots |
| 9 | **Closed 2027-01-02: `fcntl` commands** (darwinator `a461a12`). What differs is under "Gaps 2 and 9" below. | `src/syscalls_fcntl.c` | | done |
| 10 | **Code signatures are not verified** (no AMFI, no library validation, no hardened runtime). Entitlements are believed as read from the file, `csops(CS_OPS_CDHASH)` answers EBADEXEC, `pidversion` is always 1, `F_ADDFILESIGS`/`F_CHECK_LV` accept anything. | `syscalls_posix.c` `darwin_csops`, `darwin_has_entitlement`; `syscalls_more.c`; `mach_ipc.c` audit token | Security: any program can claim any entitlement. XPC peer requirements, `SecCodeCheckValidity` of a running process, TCC and keychain access groups need a cdhash. | L |
| 11 | **Kernel control sockets: only the network agent.** No `utun`, no `com.apple.network.statistics`, no IPsec or content filter controls. Skywalk `__nexus_*` / `__channel_*` are absent. | `net_xnu_kev.c` (`SYSPROTO_CONTROL`), appendix | VPN applications (WireGuard, Tailscale, OpenVPN), `nettop`, network monitors, firewalls. | M (utun), M (nstat), XL (Skywalk) |
| 12 | **Exceptions and debugging.** `EXCEPTION_DEFAULT` and `_STATE_IDENTITY` handlers kill the program instead; `task_get_exception_ports` / `task_swap_exception_ports` answer MIG_BAD_ID; no corpses; `ptrace` answers ENOTSUP except trace-me and deny-attach. | `mach_ipc.c` `darwin_exc_raise` comment, missing 3414/3415/3442/3443; `syscalls_compat.c` `darwin_ptrace` | Crashpad and Breakpad (Chrome, Electron), Sentry, `lldb`, ReportCrash. | M |
| 13 | **Memory pressure and jetsam.** `memorystatus_control` (440) is absent; `EVFILT_VM` and `EVFILT_MEMORYSTATUS` are accepted and never fire; `ledger` is absent. Only the level sysctls and `memorystatus_available_memory` exist. | `syscalls_event.c` `filter_from_darwin`; appendix | `runningboardd`, `launchd` job limits, caches that must shrink under pressure (browsers, Photos). | M |
| 14 | **Sleep and wake never reach programs.** No system power messages from `IOPMrootDomain`; power assertions have no kernel effect. | [IOKIT-REGISTRY.md](IOKIT-REGISTRY.md) "Missing"; `mach_ipc.c` 2865 (RootDomainUserClient is the empty answer) | Network and sync clients, media players, anything with `IORegisterForSystemPower` / `NSWorkspaceWillSleep`. | M |
| 15 | **`recvmsg_x` / `sendmsg_x`** (480, 481) are ENOSYS. | appendix | QUIC / HTTP3 in Network.framework and Chromium, real-time media. | S |
| 16 | **`swtch_pri`, `swtch`, `semaphore_signal_thread`, voucher recipe and `clock_sleep` traps** are absent. `sched_yield` is `swtch_pri(0)`, so it does not yield. | `mach_ipc.c` `darwin_ipc[]` | Spin-wait code in games, audio and runtimes (busy CPU). | S |
| 17 | **No sandbox or MAC enforcement.** Profiles are accepted and never evaluated; `__mac_get_*`/`__mac_set_*` are absent. Planned: [SEATBELT-PLAN.md](SEATBELT-PLAN.md). | `macpolicy.c` header comment | Security, and programs that test that a denied operation fails. | XL |
| 18 | **No coalitions.** `coalition`, `coalition_info`, `coalition_ledger`, `coalition_policy_*`, `persona` are absent. | appendix | `launchd`, `runningboardd`, Activity Monitor grouping and energy. | M |
| 19 | **No unified logging or tracing.** `kdebug_trace` is accepted and dropped, there are no `kern.kdebug` sysctls and no kernel log buffers or log devices for `logd`. We have no `logd` / `diagnosticd` of our own (lab scripts use a stub for `com.apple.logd`); whether Apple's run here was not checked. Signposts, `fs_usage` and `spindump` give nothing. | `syscalls_compat.c` entries 177-180; `d/session/stack-dock.sh` | Console, developers, support reports, Instruments. | M (logd), L (kdebug) |
| 20 | **Identity strings.** `kern.version` has no `xnu-<version>` / `RELEASE_X86_64` part; `hw.model` is `pearOS`, not an Apple model identifier. | `syscalls_more.c` `darwin_sysctls[]` | Programs that parse the XNU version or the model (installers, hardware checks). Decide what to claim. | S |
| 21 | **Mach port and VM routines by MIG**: 24 of `mach_port.defs` (among them `mach_port_construct`, `insert_right`, `get_set_status`, `space_info`), 19 of `mach_vm.defs`, 30 of `task.defs` (vouchers, dyld process notifications, exception behaviour). Several have a trap that is served; the MIG form is used for another task. | appendix | Debuggers, inspection tools, some daemons. | S each |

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

**Not as on a Mac** (and what would close it):

* `F_PREALLOCATE` answers as APFS but reserves nothing (it checks the free space): a later write can find the volume
  full.  Needs blocks beyond the end of a file in the file system (UFS and ZFS have no such call).
* `F_SETNOSIGPIPE` works on sockets only (`ENOTSUP` on a pipe).  Needs a per-file flag checked where `EPIPE` raises the signal.
* `F_GETPROTECTIONCLASS` always answers class C (as the Mac VM does); there is no data protection.
* `F_GLOBAL_NOCACHE` always answers 0 as the previous state.  `F_LOG2PHYS` only on UFS.  `F_GETPROTECTIONLEVEL`,
  `F_TRANSFEREXTENTS`, `F_SPECULATIVE_READ`, `F_GETLKPID` are still unknown (`ENOTTY`).
* `hw.cpufrequency` is the frequency of the time stamp counter, `hw.busfrequency` a fixed 100 MHz.  `hw.model` and
  `hw.product` are `pearOS` (gap 20).  The comm page still has the fixed CPU family of a Skylake, `hw.cpufamily` reads
  the processor (0 for one XNU does not know).
* Not answered: listing a node (`sysctl -a`, `sysctl hw`: no `{0,2}` "next"), `vm.page_pageable_*`, `kern.aio*`,
  `kern.corefile`, `kern.coredump`, `kern.bootuuid`, `kern.num_*`, `security.mac.amfi.*`, `machdep.pmap|memmap|xcpm|misc`.
* An x86 processor (or virtual machine) with no CPUID cache leaf reports the sizes of AMD's leaf `0x80000005`, else 32 KB for L1.
* arm64: only the values that need no CPUID.

## Gaps 1 and 4 (done 2027-01-02)

darwinator `bf11363`. Evidence: xnu `osfmk/kern/thread_act.c`, `task.c`, `iokit/Kernel/IOUserClient.cpp`, and the two
programs `tests/mac/thrsusp.c`, `tests/mac/iokit_uc.c`, the same binary on macOS 26.7.2 and on darwinator (FreeBSD 14.5
GENERIC): 0 failures on both, 4 parallel runs three times.

**Threads** (`src/mach_suspend.c`): counted holds of threads and tasks; a held thread parks in an AST before it runs user
code again; the suspending call returns when the thread has stopped; `thread_get_state`/`set_state` of any thread
(THREAD_STATE64, x86_THREAD_STATE, FLOAT_STATE64); `task_suspend2` tokens; the hold of `task_suspend` ends when its
owner dies; `thread_abort` ends an interruptible wait; `thread_terminate` of a pthread answers 0x10000003 as the Mac.

**User clients** (`io_uc`): `IOPMrootDomain`, `IOSurfaceRoot` type 0, `AppleKeyStore`, `IOHIDSystem` types 0 and 1 open.
All others answer the Mac's code and give no connection.

Not as on a Mac:

* arm64: get/set state answers KERN_INVALID_ARGUMENT (suspension works, not tested there).
* No other state flavors (DEBUG_STATE, AVX, EXCEPTION_STATE): KERN_INVALID_ARGUMENT, the Mac serves them.
* `thread_set_state` of a thread in a system call is applied when the call returns (after its return value).
* `thread_suspend2` and `task_suspend` of a thread made by a task of another process in that moment are not covered;
  `task_suspend` holds no workqueue requests (their threads park before user code).
* `IOHIDSystem` type 0 opens; on the Mac the window server holds it and others get kIOReturnNoMemory.
* `RootDomainUserClient`, `IOHIDParamClient` methods are not implemented: errors (before: success with zeros).
* Not run: the desktop with the new module (the test image's kernel has darwinator built in). With GENERIC plus a
  module the image's applications crash with and without this change; the working desktop opens only IOSurfaceRoot,
  IOPMrootDomain and IONetworkStack (the last one is now refused, as on the Mac).

## Appendix: numbers that have no entry

Regenerate with a script that compares `bsd/kern/syscalls.master`, `osfmk/kern/syscall_sw.c` and the `.defs` files with
the tables of `darwinator/src`.

**BSD system calls (91):** getfsstat 18, oslog_coproc_reg 67, oslog_coproc 68, nfssvc 155, getfh 161, sigreturn 184
(the kernel's own trampoline does not use it), sys_panic_with_data 185, fsgetpath_ext 217, openat_dprotected_np 218,
fhopen 248, semsys 251, msgsys 252, shmsys 253, sys_settid 285, setsgroups/getsgroups/setwgroups/getwgroups 287-290,
identitysvc 293, sys_settid_with_pid 311, audit 350, setaudit_addr 358, auditctl 359, ledger 373, `__mac_*` 380, 382-390,
424-426, audit_session_self 428, audit_session_port 432, pid_hibernate 435, pid_shutdown_sockets 436,
memorystatus_control 440, peeloff 449, socket_delegate 450, proc_uuid_policy 452, coalition 458, coalition_info 459,
proc_trace_log 477, recvmsg_x 480, sendmsg_x 481, guarded_open_dprotected_np 484, mremap_encrypted 489,
netagent_trigger 490, stack_snapshot_with_config 491, microstackshot 492, grab_pgo_data 493, persona 494,
mach_eventlink_* 496-498, `__nexus_*` 503-509, `__channel_*` 510-514, net_qos_guideline 525, ntp_adjtime 527,
ntp_gettime 528, mach_bridge_remote_time 531, coalition_ledger 532, task_inspect_for_pid 538, task_read_for_pid 539,
tracker_action 546, debug_syscall_reject 547-548, map_with_linking_np 550, record_system_event 552,
coalition_policy_set/get 556-557.

**Mach traps (15):** 13 task_dyld_process_info_notify_get, 35 semaphore_signal_thread, 48/49/51-53 macx_*, 58 pfz_exit,
59 swtch_pri, 60 swtch, 62 clock_sleep, 63 mach_vm_reclaim_update_kernel_accounting, 72 mach_voucher_extract_attr_recipe,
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
