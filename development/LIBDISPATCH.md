# libdispatch.dylib as Mach-O (2026-12-15)

Part of [NO-MAC-ROADMAP.md](NO-MAC-ROADMAP.md) step 3.  Repository: `pearOS-bsd/libdispatch`, branch `feat/macho-dylib` (not merged).

## What it is

Apple's open libdispatch (`libdispatch-1542.100.32`; macOS 26.7.2 has 1542.160.2, which is not published) built on FreeBSD with llvm21 as
`/usr/lib/system/libdispatch.dylib`: install name, versions, ObjC classes (`OS_dispatch_*`), vtables laid out with Apple's own `libdispatch.order`, the
aliases of `libdispatch.aliases`, and **exactly the 408 symbols that the Mac's library exports** (diff of the export lists is empty; the Mac's list was
read from the export tries of the dyld cache on the laptop, names only).  No Apple binary is used or stored: the headers come from the open sources of
`dyld/tools/sdk` (xnu, libpthread, libplatform, libmalloc, Libc).

`sh tools/build.sh HDRS OUT` (HDRS = work directory of `dyld/tools/sdk/build-dyld.sh`).  Build is also in CI (`.github/workflows/macho.yml`).

## What is ours, not Apple's open code

| piece | why | how it was found |
|---|---|---|
| `dispatch_queue_get_threadid_4wdt` | exported by 26.7.2 (watchdog SPI), not in the public sources | disassembly of the Mac's function: serial queue, main queue, workloop only; owner of the drain lock -> `pthread_from_mach_thread_np` -> `pthread_threadid_np`; EINVAL for other queues, ESRCH when idle |
| `work_interval_instance_*` | not in the open libsyscall (needed by interval workgroups) | on top of `work_interval_notify`; telemetry returns "not supported" (not compared with the Mac) |
| `client_callout.mm` | LLVM 21's libc++ does not accept the shared headers in C++ | Apple's file unchanged except that it does not include `internal.h` |
| `DISPATCH_SEND_ACTIVITY_IN_MSGV=1` | the open sources have `#error unhandled OS version check` where Apple's value is set | macOS 13 and later use 1; with 0 libxpc sends crashed in `_voucher_insert` (found on the Mac) |

## Evidence (Apple's library against ours, same programs)

`test/run-mac.sh` copies our dylib to a private directory and runs each program twice, once as is and once with `DYLD_LIBRARY_PATH` pointing at ours (the
override Apple supports for libdispatch itself: `/usr/lib/system/introspection`), checks `dladdr(dispatch_async)` / dyld's image list say it was ours, and
diffs the output.  Programs: 36 checks of the C API (queues, barriers, targets, specific, once, apply, workloops, groups, blocks, inactive queues,
timer / read / write / signal / process / vnode / data / mach sources, dispatch_data, dispatch_io, workgroups, the watchdog SPI); 12 checks of Foundation
on top (CFRunLoop draining the main queue, NSOperationQueue, NSTimer, NSTask, NSData over dispatch_data, class names and descriptions of queues,
NSURLSession of a file, cfprefsd over XPC, notify, an XPC error); a Swift concurrency program (actors, task groups, async let, MainActor, DispatchSource);
curl, sips, ditto, plutil, defaults copied and re-signed so that the variable applies.  `test/corelibs-tests.sh` does the same with the 45 test programs of
swift-corelibs-libdispatch.

| where | result |
|---|---|
| macOS 26.7.2 VM (Mac VM, disk writes discarded) | 4 programs identical; corelibs 40 pass with both, 0 only with Apple's; the other 5: 3 fail with Apple's too (`concur`, `deadname`, `thread_name`), `io_net` not for this platform, `transform` does not link |
| GitHub macos-26-intel | identical; corelibs 32 pass, one flaky timing test (`dispatch_after`, passed in the next run) |
| GitHub macos-15-intel | identical (the watchdog SPI lines are dropped there: macOS 15 has none) |

Whole session (throwaway VM, `test/session-mac.sh`): `launchctl setenv DYLD_LIBRARY_PATH` in the login session, Finder / Dock / SystemUIServer / Control
Center / Notification Center restarted, TextEdit, Calculator, Preview, System Settings, Safari, Terminal opened.  `vmmap` shows ours mapped in every one of
them, about 40 processes of the machine had it (cfprefsd, mdworker, XPC services), the screen looked normal (screenshot kept in `~/.pear/wf/libdispatch/tmp`,
not in a repository).  Control Center crashed at start in BoardServices (`+[BSServiceConnectionEndpoint _endpointForDomain:service:instance:]`) after
`killall`: it does so identically with `DYLD_LIBRARY_PATH=/usr/lib/system/introspection` (Apple's own build), so it comes from the restart under an
override, not from our library; with no override nothing crashed.

## Not done and not verified

* Not run on pearOS (darwinator).  It needs libobjc (branch `feat/objc4` of `libobjc`), `libc++abi`, many more libSystem exports (183 undefined symbols; all
  resolve in the Mac's libSystem family, the open libsystem build exports 68 on demand) and `libdispatch_init` called from libSystem's initializer
  (`libsystem/src/libsystem/init.c` says it is not started yet).  `DISPATCH_SEND_ACTIVITY_IN_MSGV=1` needs `mach_msg2` with an aux header in darwinator.
* Not put in place of the cache copy: the system volume is sealed and the dyld cache must not be modified; the override is per process or per login session.
* Not built: the introspection and profile variants, `libswiftDispatch` (the Swift overlay; the Mac's is used), arm64.
* Behaviour is shown for what the programs above exercise.  Dispatch is about 300 exported functions: not each one is compared.  Data symbols
  `_dispatch_queue_offsets` and `_dispatch_allocator_layout` have the same bytes as the Mac's.

## Correction (2026-12-16, libobjc round)
The whole-session run above set the variable with `launchctl setenv`; a re-check with `vmmap | grep DIR` (see LIBOBJC.md) shows that Finder, Dock, SystemUIServer, ControlCenter and NotificationCenter restarted by `killall` do NOT receive it (launchd starts them without it) and keep Apple's libraries.  What took ours: the daemons (cfprefsd, lsd, mdworker ...) and applications started with `open --env DYLD_LIBRARY_PATH=DIR`.  Treat "ours mapped in every one of them" as true only for those.

