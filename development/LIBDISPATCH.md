# libdispatch.dylib as Mach-O

Part of [NO-MAC-ROADMAP.md](NO-MAC-ROADMAP.md) step 3.  Repository: `pearOS-bsd/libdispatch`.  The image builds it and uses it by default (`wsbsd_runtime="own"`).

## What it is

Apple's open libdispatch (`libdispatch-1542.100.32`; macOS 26.7.2 has 1542.160.2, which is not published) built on FreeBSD with llvm21 as
`/usr/lib/system/libdispatch.dylib`: install name, versions, ObjC classes (`OS_dispatch_*`), vtables laid out with Apple's own `libdispatch.order`, the
aliases of `libdispatch.aliases`, and exactly the 408 symbols that the Mac's library exports (diff of the export lists is empty; the Mac's list was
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

Whole session (`test/session-mac.sh`, a Mac VM): with `DYLD_LIBRARY_PATH` set by `launchctl setenv`, the daemons (cfprefsd,
lsd, mdworker ...) and applications started with `open --env` map ours. Finder, Dock, SystemUIServer, Control Center and
Notification Center restarted by `killall` do not receive the variable and keep Apple's. Control Center crashed at start
in BoardServices after `killall`, and does so identically with Apple's own build under an override.

## Not done and not verified

* Not put in place of the cache copy: the system volume is sealed and the dyld cache must not be modified; the override is per process or per login session.
* Not built: the introspection and profile variants, `libswiftDispatch` (the Swift overlay; the Mac's is used), arm64.
* Behaviour is shown for what the programs above exercise.  Dispatch is about 300 exported functions: not each one is compared.  Data symbols
  `_dispatch_queue_offsets` and `_dispatch_allocator_layout` have the same bytes as the Mac's.
