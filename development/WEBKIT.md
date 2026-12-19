# Apple's WebKit (the Mac port) on pearOS: analysis (2026-12-15)

Goal (owner): Apple's own WebKit, the Mac port, running on pearOS with unmodified behaviour, from the fork
[pearOS-bsd/WebKit](https://github.com/pearOS-bsd/WebKit).  A shim of the WebKit API over WPE was rejected.
This is analysis only: nothing of WebKit was built.

## 1. Short answer

* **With the cache disk, Apple's binaries are the shortest way.**  JavaScriptCore of macOS 26.7.2 already runs on darwinator, with
  all JIT tiers, after working around two kernel gaps.  A third gap has only been avoided with a JSC option.
* A `WKWebView` is created and asks for `com.apple.WebKit.GPU`, `.Networking` and `.WebContent`.  No child process
  starts: the XPC bundles are not installed.
* **A source build is not needed for this**, and cannot be done on pearOS today (it needs Xcode and a macOS SDK).
* **Licence: owner decision needed** before any WebKit source is used (section 7).

Probes: `tests/webkit/` (branch `webkit-probes`).

## 2. What was run (FreeBSD lab VM, the darwinator module loaded on the VM, cache 26.7.2, WebKit 624.5.1.11.3)

| test | result |
|---|---|
| JSC C API on the main thread | dies (SIGTRAP) in `WTF::makePagesFreezable`: `mach_vm_map` returns 3 (`KERN_NO_SPACE`) |
| same, with `interpose.dylib` (trap path) | dies in `JSC::sanitizeStackForVM`: the main thread's stack bounds are wrong |
| *(2026-12-15 round 1, darwinator `feature/webkit-kernel`)* JSC C API on the main thread and on a second thread, JIT on, **no options**, 6*7, the 30 million call loop, a Wasm module, **a Wasm out of bounds access (fast memory, caught through the Mach exception)** | **works** (all four results; the OOB gives `RuntimeError`) |
| same, second thread, `JSC_useJIT=false` | **works**: `6*7`, a 30 million call loop (1.5 s), a WebAssembly module |
| second thread, JIT | dies in `WTF::registerThreadForMachExceptionHandling`: `thread_set_exception_ports` returns `MACH_SEND_INVALID_DEST` |
| second thread, JIT, `JSC_usePollingTraps=true JSC_useWasmFaultSignalHandler=false JSC_useWasmFastMemory=false` | **works**, with Baseline, DFG and FTL compiles |
| `WKWebView initWithFrame:configuration:` | **works** (object returned) |
| `loadHTMLString:` | looks up the three XPC services, then dies in `XTCopyPropertiesForAllFontsWithOptions` (font registry; the lab VM had no daemons running) |

The `jsc` command line tool was not tried: it is a file of macOS (`JavaScriptCore.framework/Versions/A/Helpers/jsc`), not in the cache.

## 3. What must work, in order

| # | item | state | evidence / note |
|---|---|---|---|
| 1 | `mach_vm_map` with `VM_FLAGS_OVERWRITE` and no memory object | **done** (darwinator `feature/webkit-kernel`) | MIG 4811 (libsyscall sends it when the maximum protection is not `ALL`) now replaces what is mapped (`vm_map_fixed`) and honours the `inherit` argument (SHARE / COPY / NONE; it was always SHARE).  `tests/webkit/kern.c`: 7 checks, they failed before (kr 3), pass now |
| 2 | main thread stack bounds | **done** | `macho_add_apple` adds `main_stack=<top>,<size>,<base>,<size>` (what XNU gives libpthread).  `pthread_get_stackaddr_np` is `0x7ff7c0000000`, size = `RLIMIT_STACK` (512 MB here, 8 MB on a Mac: not changed), `sp` inside.  Check `stack:` of `kern.c` |
| 3 | `thread_set_exception_ports` / `task_set_exception_ports` | **done, delivery works** (EXCEPTION_STATE only) | The "no such name" was never the cause: WTF registers every thread with **mask 0**, which the kernel refused (`KERN_INVALID_ARGUMENT`, xnu accepts it) and WTF asserts.  Handlers are stored per thread and per task (inherited by fork).  A fault (SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGTRAP) of a thread with a handler is sent as `mach_exception_raise_state` (2406 / 2402) with the 64 bit registers; the reply's registers are applied and the thread goes on (`darwin_exc_raise`; the signals are marked as caught with a sentinel handler that `darwin_sendsig` recognises).  Not done: `EXCEPTION_DEFAULT` and `_STATE_IDENTITY` (they carry thread and task ports), `thread_get_exception_ports` / `swap`, host handlers, flavors other than 4 and 7 |
| 4 | JIT memory (`mmap` RWX, `mprotect`) | **works** | Baseline/DFG/FTL ran.  x86_64 has no `pthread_jit_write_protect` |
| 5 | XPC bundles of WebKit on disk | **done** (round 2: fetched from the Mac VM, macdeps `feature/webkit-xpc`; before: script written, files not fetched) | `framework-resources.sh` now copies the three `.xpc` bundles, the Resources of WebKit and WebCore and `Helpers/jsc` from the user's Mac.  Not run: the Mac VM was in use and had under 10 GB of free host memory; a macOS CI runner has a different WebKit than the 26.7.2 cache, so it cannot stand in |
| 6 | launchd: XPC services inside a framework, started on demand, **many instances** | **done, runs with WebKit's real bundles** (round 2; d `feature/webkit-launchd`) | a service whose `XPCService` dictionary has `_MultipleInstances` gets a new process and a new port for every look-up of type 5 (0x324), the check-in goes to the instance by pid, the slot is free when it exits (64 slots).  `darwin/launchd/test/multi-instance.sh`: 3 connections give 3 processes (the old launchd: 1), a service without the key still gets 1.  Jobs for the three WebKit services: `darwin/webkit/launchd/`.  Not done: `xpc_connection_set_oneshot_instance`, endpoints, `xpc_copy_bootstrap` per instance beyond the creator token |
| 7 | font registry (`com.apple.fonts`) | to check on the full stack | `lsd-stub` answers the name; whether that is enough for `XTCopyPropertiesForAllFontsWithOptions` is unknown |
| 8 | sandbox | accepts everything | `__mac_syscall("Sandbox")` succeeds.  WebKit compiles `.sb` profiles and passes sandbox **extensions** between processes; whether empty or fake tokens pass its asserts is unknown |
| 9 | entitlements (`csops`, `SecTask*`, audit tokens) | partial | the processes check each other (`com.apple.private.webkit.*`, `com.apple.QuartzCore.webkit-limited-types`, `...jit-write-allowlist`, `com.apple.runningboard.assertions.webkit`); `Source/WebKit/Scripts/process-entitlements.sh` is the list.  Apple's binaries carry their signatures |
| 10 | remote layers: `CAContext` in WebContent/GPU, `CALayerHost` in the UI process, fences | **works** (2026-12-18, section 14; the page itself does not use them: macOS 26 WebKit draws through the RemoteLayerTree) | a remote context shows inside its `CALayerHost` only (`tests/webkit/calayerhost` ctxa/ctxb equal to the Mac); a `WKWebView` page is drawn (`wkwin`) |
| 11 | `IOSurface` shared between processes | partial | `darwinator/src/iosurface.c`; 46 IOSurface symbols and constants are imported |
| 12 | GPU process: Metal, ANGLE, WebGPU | partial | the Metal work of `Metal`/`metal2vulkan`; not tried |
| 13 | daemons | see below | |

Services looked up by the UI process up to the crash (bootstrap answers of the lab VM do not count, no daemons ran):
`cfprefsd`, `distnoted`, `tccd`, `tccd.system`, `notification_center`, `logd`, `launchservicesd`, `coreservicesd`, `lsd.mapdb`,
`lsd.modifydb`, `pasteboard.1`, `windowserver`, `diskarbitrationd`, `runningboard`, `PowerManagement.control`,
`AudioComponentRegistrar` (ours exist for these), and `linkd.autoShortcut`, `pluginkit.pkd`,
`accessibility.mediaaccessibilityd`, `WebPrivacy.Service` (we have none).  The child processes' sandbox profiles name many more
(media, camera, network agents, `trustd`, `dnssd`, `cookied`, `MTLCompilerService` ...); which are really needed is only known
once they run.

## 4. What the four binaries import

Extracted with `ipsw dyld extract`, listed with `llvm-nm -um`.  WebKit's `LC_SOURCE_VERSION` is 624.5.1.11.3.

| binary | size in cache | imported symbols |
|---|---|---|
| JavaScriptCore | 50 MB | 817 |
| WebCore | 88 MB | 4,591 |
| WebKit | 42 MB | 7,898 |
| WebKitLegacy | 3.6 MB | 2,899 |

13,212 distinct imports.  4,510 are not from these four; without `libwebrtc`, `libANGLE` and `WebGPU` (built from the same tree)
3,711 come from the system.

* **JavaScriptCore alone**: libSystem 363, libicucore 175, CoreFoundation 118, libc++ 79, libobjc 55, Foundation 20,
  CoreServices 4, Security 3.
* Mach and kernel: `mach_vm_{allocate,deallocate,map,purgable_control,region_recurse}`, `vm_protect`, `mmap`, `mprotect`,
  `madvise`, `mach_make_memory_entry_64`, guarded ports (`mach_port_construct/guard`), `task_info`, `task_threads`,
  `task_create_identity_token`, `thread_get_state/suspend/resume/policy_set/set_exception_ports`, `posix_spawn` quarantine,
  `notify_*`, `xpc_*`, `voucher_*`.
* Private CA/CG: `CAContext`, `CALayerHost`, `CARenderServerGetServerPort`, `CABackingStoreCollectBlocking`, `CGSMainConnectionID`,
  `CGSHWCaptureWindowList`, window warp/clip/alpha and occlusion notifications, `CGStyle*`, `CGIOSurfaceContext*`.
* Other: 28 `sandbox_*` symbols and constants, `IOHIDManager*`/`IOHIDEventSystemClient*` (gamepad, scrolling), `IOPMAssertion*`,
  `LS*` private classes, `nw_*` (Network.framework), `SecTrust*`, `AXTextMarker*`.

### Without the cache disk

Name coverage by Reef's Mach-O libraries (the only large candidate, see [NO-MAC-INVENTORY.md](NO-MAC-INVENTORY.md)): 2,862 of 3,711
(77 %), an upper bound of behaviour, and its libSystem cannot be used.  Per library (found/needed): libSystem 448/622,
AppKit 412/512, CoreGraphics 262/356, CoreFoundation 331/344, CoreText 120/212, CFNetwork 89/151, Network 53/111,
QuartzCore 57/93, Security 90/104, CoreServices 17/45, CoreUI 0/33, libxslt 0/26.  Our own libraries were not measured
against this list.  WebKit needs nearly all of the NO-MAC roadmap (M1 to M5) first; **JavaScriptCore needs only M1 to M3**
(libSystem, libobjc, libc++, ICU, CoreFoundation, Foundation).

## 5. Source build of the Mac port

* The fork has a CMake build of the Cocoa port (`CMakePresets.json`: `mac`, `mac-release`, Ninja) next to the Xcode projects.  It
  finds the SDK with `xcrun` (`macosx.internal`, else `macosx`): a Mac with Xcode, its Metal toolchain and Swift.
* The public SDK is completed by `WebKitLibraries/SDKs/macosx26.0-additions.sdk` and the SPI headers in the tree.
* Exact matching tag for our cache: **`WebKit-7624.5.1.11.3`** (in the fork).
* Source sizes (files of `main`, not history): JavaScriptCore + WTF + bmalloc 105 MB (6,000 files); WebKit 59 MB; WebCore 133 MB;
  ThirdParty 839 MB.  The repository with history is 13 GB.
* Estimates, **not measured**: a JSC release build needs a few GB and tens of minutes on 8 cores; a full release build needs
  tens of GB (keep 100 GB free), 16 GB RAM or more and hours.  This host has 45-50 GB free and 31 GB shared RAM: a full build
  does not fit comfortably.  Xcode on the Mac VM was not checked (the VM was off).
* A build of our own gives binaries outside the cache.  Using them in place of the cache images is its own problem (images of the
  cache are pre-bound to each other, see NO-MAC-INVENTORY section 4).

**JavaScriptCore first, for FreeBSD/Mach-O?**  Not needed today: the cache's JSC runs.  For the no-cache world it is the right
first piece: port `JSCOnly` (`Source/cmake/OptionsJSCOnly.cmake`), cross-built with clang + `ld64.lld`, the header tree of
`dyld/tools/sdk` and ICU headers.  Not tried; the private headers that the `OS(DARWIN)` paths of WTF use are the main risk.

## 6. First steps

1. `darwinator`: `mach_vm_map` (4811) honours `VM_FLAGS_OVERWRITE` without a memory object; `main_stack=` in the apple strings.
   Test: `tests/webkit` `./jsc` on the main thread with no `interpose.dylib`.
2. `darwinator`: `thread_set_exception_ports` of a secondary thread.  Test: `./jsc t` with the JIT and no options.
3. `macdeps`: bring the three XPC bundles and the `Resources` of WebKit/WebCore/JavaScriptCore from the user's Mac (also `Helpers/jsc`).
4. `d/launchd`: XPC services of a framework with multiple instances.
5. Run `wkview` on the full image stack and take the next failure (fonts, sandbox extensions, `CAContext`).

## 7. Licence (owner decision)

Most of WebKit is BSD, but **WebCore and JavaScriptCore contain LGPL files** (the KHTML/KJS heritage; LGPL 2.0/2.1).  Rule of
this project: no GPL/LGPL code is merged.  Running Apple's binaries from the user's cache disk is not affected.  A fork with our
changes, or shipping binaries built from it, needs an explicit exception (like `metal2vulkan`) or must stay outside the image.

## 8. Round 1 (2026-12-15): the four kernel items, measured

Branches: darwinator `feature/webkit-kernel`, d `feature/webkit-launchd`, macdeps `feature/webkit-xpc`, tests `feature/webkit-tests` (on `webkit-probes`), docs `feature/webkit-docs2`.
Test bench: an own FreeBSD 14.5 VM (qcow2 overlay on the cloud image, the cache's `/System` copied in; the build VM was not touched except an own directory), the module built on the build VM and loaded in it.

| step | before (main module) | after |
|---|---|---|
| `tests/webkit/kern` (24 checks: vm_map, stack, inherit, exception ports, fault delivery) | 6 failures, `Trace/BPT trap` | 0 failures |
| `./jsc` (main thread, JIT, no options) | SIGTRAP in `makePagesFreezable` | `42`, `12195`, `42`, Wasm OOB `7` (= RuntimeError) |
| `./jsc t` (second thread) | silent death (`registerThreadForMachExceptionHandling`) | same four results |
| `multi-instance.sh` | 1 process for 3 connections | 3 processes, each checked in, all reaped |
| `./wkview` | dies after `WKWebView` is created (no daemons) | with `stack.sh` and all job plists: `loadHTMLString:` **returns** (a navigation), the three services are looked up by bundle id (`name com.apple.WebKit.{WebContent,Networking,GPU}`, NOT FOUND: the bundles are not there), then the process dies on a dispatch worker (see open item 1) |

What is really implemented, in numbers: of the four named items, 4 of 4 for the path JavaScriptCore takes (EXCEPTION_STATE, 64 bit state); of the Mach exception interface about 3 of 9 calls
(`thread_set`, `task_set` stored, delivery of `exception_raise_state`; missing: get, swap, host, `exception_raise`, `_state_identity`, `mach_exception_raise_*` with ports).
Fault delivery is one thread blocking in the kernel until the handler replies (XNU does the same); a handler thread that faults itself would hang the process.

Cache-independence: nothing here needs Apple files; the tests use the cache's libSystem and JSC, as before.  Without the cache disk the same kernel work stands, the user space does not (section 4).

Found on the way (all on the lab VM, evidence in `tests/webkit`):

* **dyld needs the directories of an alias path.**  CoreText's `libFontRegistryLibrary()` does `dlopen(".../ApplicationServices.framework/Frameworks/ATS.framework/Versions/A/Resources/libFontRegistry.dylib")`;
  the image is in the cache, but with the `Frameworks` symlink in the path dyld only finds it when the directory `Versions/A/Frameworks/ATS.framework/Versions/A/Resources` exists on disk (`dl` shows the
  difference).  Without it `wkview` died in `XTCopyPropertiesForAllFontsWithOptions` (this was the death of the first analysis).  Fix for the image builders: `dyld/tools/fwskel.py --dirs ROOT LIST`
  (branch `feature/webkit-fwskel`) makes the directory part of every image path; the lab VM got that one directory by hand.
* **`abort()` of a second thread died of SIGILL** (`__pthread_kill` with the thread's port name, the name `(tid << 8) | 3` had no entry before a first message): fixed in `darwin_thread_port_tid`; check `unwind:` of `kern`.
* The death report of darwinator now prints the strings in `rsi` and `rdx` (the reason of `abort_with_reason`, the function name of a CoreText assertion).

Still open, in order:
1. **(SOLVED in section 9: a missing ShareKit resource, the Mac has the same unwinder data.)  The death of `wkview` after `loadHTMLString:`** (about 2 runs in 3) is on a libdispatch worker: ShareKit (`+[SHKSharingService sortedServicesForServices:withContext:]`, called by `WKWebView`) does
   `+[NSData dataWithContentsOfURL:options:error:]` with a nil URL (a resource of a skeleton bundle is missing) and the `NSInvalidArgumentException` is not caught.  The exception itself is harmless in the same
   frames of Foundation and libdispatch (`kern nsdata`, `kern nsasync` end with SIGABRT, as on a Mac).  What kills the process is the unwinder: `_Unwind_RaiseException` calls the personality routine of the frame
   `_dispatch_client_callout` (8 bytes at `libdispatch + 0x178ac`) with the pointer `0x0020019008070c10` (SIGBUS, a jump to a non-canonical address).  Measured with `tests/webkit/crash.c` (ptrace, reads
   libunwind's `unw_proc_info_t` on the stack): the frame's unwind encoding is DWARF (`0x04000000`), the FDE is in `libdispatch`'s `__eh_frame`, its CIE is `zPR` with the personality encoding `0x9b`
   (indirect, pcrel, sdata4) and the value `4`, which points to the 8 bytes right after the field: `10 0c 07 08 90 01 20 00` = the R encoding byte and the first CFA instructions.  Those 8 bytes, read as the
   "indirect" slot, are the garbage (the same bytes are in the cache file at `0x2d189d6` and in memory, so it is **not** a slot that the kernel failed to rebase: hypothesis dropped; no word of the cache's data has that value).
   Why a Mac does not trip over the same CIE is not known (the other path of `kern nsasync` goes through the same function and works, so presumably the unwinder takes a different way there (not verified): compact unwind with
   a personality index instead of the DWARF entry).  `./kern unw` walks a dispatch worker's stack with libunwind and shows the same garbage handler for `_dispatch_client_callout` (encoding `0x04000000` = DWARF) in a trivial program, so the data is the same everywhere on our system; what differs is whether phase 1 of an exception reaches that frame.  Next: find out what a Mac's libunwind gives for this frame (`unw_get_proc_info` in the Mac VM, same program), and why `kern nsasync` ends before it.
2. After a run of the whole stack (launchd, daemons, `wkview`) killed with SIGKILL `kldunload darwinator` says `Device busy` (a Mach-O process is still counted); after `kern` and `jsc` alone it unloads.  Cause not found; a reboot of the test VM clears it.
3. `loadHTMLString:` with the three XPC bundles: needs macdeps (`framework-resources.sh`, branch `feature/webkit-xpc`) run against the Mac VM (item 5 of section 3); then the next failure (sandbox extensions, `CAContext`).
4. `EXCEPTION_DEFAULT` / `_STATE_IDENTITY`, `thread_get_exception_ports` (needs the packed MIG reply layout, take it from libsystem_kernel).


## 9. Round 2 (2026-12-15): `loadHTMLString:` and JavaScript through Apple's three XPC services

Result: **a `WKWebView` loads a string, the navigation commits and finishes, and `document.title`, `document.body.innerText`, `typeof fetch` and an arrow function run in Apple's WebContent process**
(`tests/webkit/wk.sh`, 8 checks, 4 of 4 runs on the test VM; the same program written for the Mac, `tests/webkit/wkmac.m`, printed `didFinish`, `js 42` on the Mac VM).
Everything that runs is Apple's: the UI process is our `wkview` with the cache's WebKit; WebContent, Networking and GPU are the Apple executables of
`WebKit.framework/Versions/A/XPCServices` (fetched from the user's Mac, never committed), started by our `launchd` (`d` `feature/webkit-launchd`), one process per `xpc_connection_create`.
Nothing of the fork was built or replaced: **no WebKit code of ours is in place of Apple's** (the fork is the reference for reading and the later no-cache work), and so the LGPL question is not touched.

Branches: tests `feature/webkit-tests` (ef6a628 and the DOM commit), macdeps `feature/webkit-xpc` (8fe4405), iso `feature/webkit-jobs` (e6522ed), d `feature/webkit-launchd`, darwinator `feature/webkit-kernel`.

### What was missing, in the order it showed (each one was one run of `wkview`; the death report of darwinator names the address, `tests/webkit/dl 0xADDR` the image and symbol, `ipsw dyld a2s` the imports)

| # | symptom | cause | fix |
|---|---|---|---|
| 1 | the three services were not found | the bundles were not on the disk | `macdeps/framework-resources.sh` run against the Mac VM (reims, `snapshot=on` overlay, 6 GB, under `flock /tmp/macvm.lock`, powered off after): 6 `.xpc` bundles (WebContent, `.CaptivePortal`, `.Development`, `.EnhancedSecurity`, Networking, GPU), 5.8 MB of Resources, `jsc` |
| 2 | UI process dies (SIGBUS, personality pointer `0x20019008070c10`) after `loadHTMLString:` | **not the unwinder**: `WKWebView`'s init reads ShareKit's `Resources/SHKServicesOrder.plist`; the file was missing, `+[NSData dataWithContentsOfURL:]` raised, and the exception ran through `_dispatch_client_callout`.  A real Mac has the same garbage "handler" for that frame (`tests/webkit` `unw.c` built and run on the Mac VM: `frame 1: _dispatch_client_callout ... handler 0x20019008070c10 encoding 0x4000000`, identical), it only never raises there | `framework-resources.sh` brings the plist; the item "why a Mac does not trip" of round 1 is closed: it would trip too |
| 3 | all three services die at once, SIGSEGV in `_CFGetNonObjCTypeID` (NULL) from `XPCServiceEventHandler` | WebKit's entry point does `CFBundleCreate(file:///System/Library/Frameworks/WebKit.framework)` then `CFBundleGetFunctionPointerForName`; the bundle is not found because the cache disk has no `Resources -> Versions/Current/Resources` link | real copies of `Resources` (and `XPCServices`) at the top of WebKit, WebCore and ShareKit (the way QuickLookUI is done) |
| 4 | Networking dies in `CFBundleGetInfoDictionary(NULL)` from `NetworkConnectionToWebProcess::checkInWebProcess` | it does `CFBundleCreate(file:///System/Library/Frameworks/WebKit.framework/XPCServices/com.apple.WebKit.WebContent.xpc)` (the string was read from the cache's data mapping) | the `XPCServices` copy of item 3 |
| 5 | Networking dies in `WTF::URLParser::internationalDomainNameTranscoder` (`RELEASE_ASSERT` after `uidna_openUTS46`) | no ICU data: `/usr/share/icu/icudt78l.dat` was not on the test VM (`macdeps/system-resources.sh` brings it; the image has it) | file copied from the cache disk image (`mcopy`), nothing to change in the repos |

Things that look like errors and are not: `Sandbox directory couldn't be created` and `Task policy set failed: 78` (both explained and fixed in section 10) (WebContent: `task_policy_set` is not
implemented; harmless so far), `Audit token does not have required entitlement com.apple.private.webkit.use-xpc-endpoint` (Networking refuses an endpoint request of a process that has no entitlements; csops answers ENOENT for every
signature question, so **every** entitlement check of WebKit says "no").   Whether a Mac prints the same lines was not checked (its log was not read).

### What is really implemented, measured

* Path "load a string, run JavaScript, read the title": works, 8 of 8 checks.  Not tried: a URL load (Networking has not fetched anything: no network on the test VM), drawing (no `CAContext`/`CALayerHost` yet: the view
  is never put in a window, so **no pixel of the page has been drawn**), the GPU process (looked up and started, nothing asked of it), media, WebGPU, WebAssembly in a page, cookies, the sandbox (accepts everything).
* Entitlements: not implemented, only unneeded so far; the first thing that needs one (sandbox extensions, `use-xpc-endpoint`) will show.  Item 9 stays "partial".
* The kernel side of round 1 holds: `kern` 24 checks, `jsc` on both threads, run on the rebuilt module of HEAD.

### Open

1. Put the view into a window and draw it: remote layers (`CAContext` in WebContent, `CALayerHost` in the UI process) against our WindowServer (`ca_scene.c`).  This is the next real step; it needs the GPU VM (do not touch it) or a window server on the test VM.
2. `kern` was seen hanging once on a fork child in `recv_msg` (a `mach_msg` receive that never returns: the exception-handler test's child, 1 run in about 6; not reproduced in `run.sh` afterwards, cause not found).
3. Entitlements: decide what `csops(CS_OPS_ENTITLEMENTS_BLOB)` should answer (the signature blob of Apple's own binaries is in their Mach-O files: `LC_CODE_SIGNATURE`; darwinator could read the entitlements of the executable of a pid like XNU does).  That is what Apple does and it would make the checks of WebKit see what a Mac sees.
4. `EXCEPTION_DEFAULT` / `_STATE_IDENTITY`, `thread_get_exception_ports` (round 1, unchanged).
5. The `jobs` of WebKit need the `.CaptivePortal`, `.Development` and `.EnhancedSecurity` variants only when WebKit asks for them; only three jobs exist.

## 10. Round 2, continued (2026-12-15): entitlements, `/.nofollow/`, `pid_for_task`, the first URL load

Branches: darwinator `feature/webkit-kernel` (c038fa0 csops, then `/.nofollow/` + `pid_for_task`), tests `feature/webkit-tests` (kern checks, `wkview` with `WKURL`).  Test VM, module rebuilt from the branch; `wk.sh` 8 of 8 after every change, `kern` 0 failures (39 checks).

| # | what | cause / fix | proof |
|---|---|---|---|
| 1 | entitlements (round 2, open item 3) | `csops(CS_OPS_ENTITLEMENTS_BLOB 7)` and `(CS_OPS_DER_ENTITLEMENTS_BLOB 16)` now read slot 5 / slot 7 of the SuperBlob in `LC_CODE_SIGNATURE` of the process's executable (fat files: the x86_64 slice), as XNU's `cs_entitlements_blob_get`.  Too small a buffer: 8 byte header (magic `0xfade7171`, big endian length) and `ERANGE`, as XNU.  No signature or no slot: `ENOENT` (unchanged for unsigned programs) | `kern` forks and execs WebContent's executable and asks: header, then the full blob of 10258 bytes starting with `<?xml`, its keys are WebContent's (`com.apple.QuartzCore.webkit-end-points` ...); an unsigned program still gets `ENOENT`.  Not done: the `CS_OPS_BLOB`/`IDENTITY`/`TEAMID` answers, validation of the signature (nothing is checked, as AMFI off), the `CS_OPS_STATUS` flags (still 0) |
| 2 | `Sandbox directory couldn't be created` (round 2 item 3, all three services) | **found**: WebKit makes its per-process directories through the path `/.nofollow/var/folders/zz/.../C/com.apple.WebKit.X.Sandbox` (XNU: the prefix means "absolute path, no symbolic link in any component"); darwinator did not know the prefix, `stat`/`open` gave ENOENT (ktrace of the services: `NAMI "/.nofollow/var/folders/..."`, `RET [5] -1 ENOENT`).  Fix: in `darwin_fetch_syscall_args` the prefix is stripped for the calls whose first (the `*at` calls: second) argument is a path (open, stat/lstat in both inode sizes, access, mkdir, rmdir, unlink, chdir, chmod, chown, readlink, xattr calls, `*at` family).  **Approximation**: the lookup afterwards follows links like an ordinary one, the "no link" check is not made | `kern` 5 checks (stat, open O_DIRECTORY, mkdir, mkdir seen without the prefix, missing path still ENOENT); the log lines of the three services no longer have the line |
| 3 | `Task policy set failed: 78` | 78 is Darwin's `ENOSYS`: a Mach trap that darwinator did not have came back from `nosys`.  It was trap 46, `pid_for_task` (4 calls in WebContent).  Added (own task port, a task port from `task_for_pid`, or one received in a message).  Now WebContent prints `Task policy set failed: 5 ((os/kern) failure)` once: another call; **not yet found** which | `kern` 2 checks; log line changed from 5 x 78 to 1 x 5 |
| 4 | `kldunload` "Device busy" after a stack run | not a leak of the module: the Darwin processes of the stack (launchd, its daemons, stale `lsd-stub` and `svc-stub` of earlier runs, 30 of them on the test VM) hold it.  `kill -9` every process with a pid above 1000 that is not sshd, then `kldunload` works | done on the test VM 3 times |

### First URL load (`WKURL=http://127.0.0.1:8080/ sh wk.sh`, a `python3 -m http.server` on the test VM): **does not work yet, cause found**

`loadRequest:` returns a navigation, the Networking service starts, and the delegate gets `NSURLErrorDomain -1003` ("A server with the specified hostname could not be found").
`ktrace` (all processes under our launchd) shows **no `socket`, `connect` or `bind` call by Networking at all**: it fails before it tries.  What it does ask, and darwinator answers `ENOSYS`:
`necp_open` (BSD syscall 501), 11 times, `necp_client_action` (502) twice, `os_fault_with_payload` (550) once.  This is **NECP** (Network Extension Control Policy), the kernel interface that Network.framework
uses to evaluate paths, resolve and create flows; CFNetwork's URL loading sits on Network.framework.  So `loadRequest:` needs NECP in darwinator (client ids, `NECP_CLIENT_ACTION_ADD`/`COPY_PARAMETERS`/`COPY_RESULT` with the result TLVs for a local path, flows over normal sockets) plus the helper services Network.framework asks for
(`com.apple.networkd` / `nehelper`, `mDNSResponder`/DNS for names).  XNU's `necp_client.c` is Apple open source (APSL): read for the format, not copied.  Nothing of it exists in darwinator; **fraction done: 0**.  This is the next big item for network loads; it is independent of drawing.

### Other findings

* (2026-12-17) The entitlement blobs of row 1 are **off by default now**: `sysctl kern.darwinator.entitlements=1` turns them on (the WebKit `kern` / `wk.sh` runs need it).  On ISO 36 every program with `com.apple.security.app-sandbox` (QuickLookUIService)
  asked `com.apple.secinitd` for its sandbox and aborted in libsecinit, because pearOS has no secinitd (QUICKLOOK.md, last section).
* (fixed in section 11) `kern` hung on the **first run after every `kldload`** (4 of 4), later runs pass (11 of 11): the main thread is in `dlopen(Foundation)` inside `t_objc`, in `recv_msg_sz` (a `mach_msg` receive with no sender; no launchd is running).  This is the hang of round 1 (cause there: wrong test, it is not the exception child).  Open: which message Foundation's first load sends and why the second does not.
* Cold or not, `run.sh` should run `kern` twice after a module load until this is fixed.

### Open (replaces the list of section 9)

1. Draw: `CAContext`/`CALayerHost` against our WindowServer; needs a window server on a VM that is free.
2. NECP (above) and DNS for a URL load.
3. Which call prints `Task policy set failed: 5`.
4. Whether a Mac prints the lines of the three services at start: still not read (the Mac VM needs 10 GB of free RAM; the laptop had 8 GB available).  The two lines that are left after this round: `Task policy set failed: 5`, nothing else.
5. `EXCEPTION_DEFAULT` / `_STATE_IDENTITY`, `thread_get_exception_ports` (round 1, unchanged).
6. The `.CaptivePortal`, `.Development` and `.EnhancedSecurity` jobs: still only if WebKit asks.

## 11. Round 3 (2026-12-15): the first-run hang, NECP, and a URL load over TCP

Test VM 2230, module rebuilt on the build VM 2222.  Proof of each step: `kern` 49 of 49 (10 new checks), `wk.sh` 8 of 8 (string load), `WKURL=1 sh wk.sh` 5 of 5 (URL load, the request is in the web server's log).

### The first `kern` run after `kldload` (round 1 and 2 hang): found and fixed

* Cause: the **forked child's names**.  After `fork` the child has a new, empty port name space, but its memory still holds the parent's names (libxpc keeps the pipe to launchd, `bootstrap_port`).  darwinator numbered the child's first ports (`0x2303, 0x2403, ...`) from the same start as the parent, so the stale name of the parent's launchd port became a **new port of the child itself**.  The `objc_exception_throw` child of `kern` sent its look-up (`0xcf`) to that port and waited for a reply for ever.  Later runs passed only because the stale name happened to equal the child's reply port, where the send fails at once.  On a Mac a stale name is invalid in the child (names carry a generation).
* Fix (`mach_ipc.c`, `darwin_mach_fork`): the child counts its names from `parent->next + 0x40`, above everything the parent used.  4 of 4 first runs after a `kldload` pass.  This is an approximation of the generation: it is enough because a child never holds a name above its parent's counter at fork time.
* Found with: `ktrace -i` (last call = `mach_msg2` with send and receive), `kern.darwinator.debug=2` (the message went to a port whose receiver is the child), debug lines for `task_get/set_special_port`.

### NECP and a URL load: what is done, what fraction

`loadRequest:` of `http://127.0.0.1:8080/` now works: the Networking service gets the page over a real TCP connection, WebContent shows it, JavaScript reads the title and body (`served:from http`).  What it needed, in the order the logs showed it:

| Piece | State |
|---|---|
| `necp_open` (501) | a descriptor (a handle on `/dev/null`; clients are kept per process, not per descriptor).  Real: no kqueue/poll behaviour of the descriptor. |
| `necp_client_action` (502) | **6 of 27 actions really done**: ADD (copies the parameter TLVs, makes a v4 UUID), REMOVE, COPY_PARAMETERS, COPY_RESULT (also UPDATED_RESULT and _FINAL: the same data every time), COPY_LIST, COPY_INTERFACE (name, index, generation 1, functional type, MTU, routable flags; signatures and addresses zero).  **5 accepted without effect**: CLAIM, AGENT, UPDATE_CACHE, ADD_FLOW, REMOVE_FLOW.  The other 16 fail with `ENOTSUP` (MAP_SYSCTLS, SIGN, VALIDATE, ...). |
| The result of a client | 6 TLVs: client id, policy result PASS, parameter, filter unit, flags (SATISFIED, FLOW_ASSIGNED, FLOW_VIABLE, QOS, IPV4 or IPV6, IS_LOCAL for the loopback), interface {generation, index}, MTU.  The interface is `lo0` for a loopback remote address, else the first interface that is up and no loopback.  No agents, no policy, no flow divert, no local/remote endpoint TLVs, no gateway, no DNS result.  Measured, not compared with a Mac. |
| `connectx` (447), `disconnectx` (448) | done for TCP: bind of the source address, connect, the data of the vectors after a connect that finished (none after `EINPROGRESS`), connection id 1.  `srcif` and the association id are ignored. |
| `EVFILT_SOCK` (-13) | **only NOTE_CONNECTED**: an `EVFILT_WRITE` (one shot) tagged in `ext[3]` that comes back as filter -13 with `NOTE_CONNECTED`.  Network.framework waits for exactly this note after `connectx`; a failed connect also gives it (the next read shows the error).  NOTE_CONNRESET, READCLOSED, WRITECLOSED, TIMEOUT, DISCONNECTED are not delivered. |
| Mach trap 61 `thread_switch` | yield / pause up to 10 ms.  Networking called it 8 times; before it returned `ENOSYS`. |

Guess of the whole NECP surface that Network.framework uses for a plain TCP/loopback connection: about the half is there; UDP, listeners (`NECP_CLIENT_PARAMETER_FLAG_LISTENER`), browse/resolve, Bonjour (mDNSResponder), proxies, TLS agents and path monitoring (`nw_path_monitor` needs interface updates and the `COPY_UPDATED_RESULT` push) are **not done and not tested**.  The constants and layouts are those of Apple's public `bsd/net/necp.h` (APSL, read for the numbers, no code copied; this is a new file `syscalls_necp.c`).

Not tested: a host name (needs DNS: `mDNSResponder`/`getaddrinfo` over the real resolver; `localhost` may work through `/etc/hosts`), HTTPS, a second request on the same connection, `nehelper`, `networkd`.

### Findings on the way

* launchd starts the Networking job **twice** for one WKWebView (two pids in the logs, two `necp_open` calls); only one does the load.  That is the "multiple instances of an XPC service" item: launchd side (`d`), not looked at yet.
* `kevent filter -17 is not implemented` is logged 144 times in 30 s by Networking (EVFILT_WORKLOOP changes through `kevent` instead of `kevent_id`); they are answered as errors and WebKit works, so it is noise until proven otherwise.
* The kernel message buffer is too small for `kern.darwinator.debug=1` with the stack up (the `lsd` directory scans fill it in seconds): capture with a loop `dmesg -c >> file` every 0.2 s.  New `sysctl kern.darwinator.necp_trace=1|2` logs only NECP (and, at 2, the kevent changes that are not Mach ports or workloops).

### Open

1. Draw: `CAContext`/`CALayerHost` against our WindowServer (needs a free VM with a window server).
2. Compare the log lines and the NECP result with a Mac (`wkmac.m`): the Mac VM could not start (7 GB available, 10 needed).  The NECP result bytes are from reading the header, not from a Mac.
3. DNS and a host name; HTTPS; `nw_path_monitor` (updates); UDP.
4. `launchd` runs two Networking instances.
5. Round 1 leftovers: `EXCEPTION_DEFAULT` and `_STATE_IDENTITY`, `thread_get_exception_ports` variants; `/.nofollow/` that really refuses symlinks; `csops` `CS_OPS_BLOB`, `IDENTITY`, `TEAMID`, `STATUS`.
6. Owner: review/merge of the branches; the LGPL question before building or shipping the fork (not touched: only the cache binaries run).

## 12. Round 4 (2026-12-15)

### launchd: the "two Networking instances" item

Not reproducible with the multi-instance launchd: one `WKWebView` load gives one instance each of GPU, Networking and WebContent and one `necp_open` (checked with `necp_trace=1` and the launchd log).  The earlier "two pids" came from the time before `_MultipleInstances` was implemented.  What the log did show: the UI process sends request **0x32c** (`xpc_connection_kill`: name `<bundle identifier>.<instance UUID>`, `signal` 9) to kill the first GPU instance, and launchd answered "no handler"; WebKit then starts a second GPU instance.  Fixed in `d` `feature/webkit-launchd` (bb40f91): the look-up (0x324) keeps the `instance` UUID (type 0xa, the key WebKit sets with `xpc_connection_set_instance`, flags 0x20), 0x32c finds the instance with that UUID and sends the signal.  Test: `multi-instance.sh` has 2 new checks (`xpcmulti ... kill` kills one of three instances, the others live); 6 of 6.  Still unknown why WebKit kills the first GPU process (needs the Mac to compare).

### SCM_RIGHTS (darwinator 83c80ac)

Darwin's `cmsghdr` data starts at a multiple of 4 (12-byte header), FreeBSD's at a multiple of 8 (16): a Mac program's `sendmsg` with a descriptor arrived with data length 0.  `sendmsg`/`recvmsg` (and the nocancel forms) now convert the control data both ways (`syscalls_compat.c`).  Found with `ktrace` of mDNSResponder: "failed to get errsd via SCM_RIGHTS".  Effect: `getaddrinfo("example.com")` of the Mac's libSystem now resolves through FreeBSD's package `mDNSResponder` (`/var/run/mDNSResponder` -> `/var/run/mdnsd`); before, error 8.  `kern` has 51 checks (2 new: `scm`).  `tests/webkit/gai.c` is the probe.  `localhost` through `getaddrinfo` works (libinfo, /etc/hosts); the package daemon answers "no such record" for `localhost` over dns_sd (Apple's own daemon special-cases it): open.

### Host names in WebKit: not done, protocol captured

`loadRequest:` of `http://localtest.me:8080/` (or `localhost`) still fails with -1003.  Networking looks up the Mach service `com.apple.dnssd.service` (libdns_services, an XPC protocol of Apple's mDNSResponder that is not in the open source) and gets "not found".  `tests/webkit/xpcdump.c` (a listener that prints what it gets) shows the request:

    {command: "getaddrinfo", id: uint64 1, params: {flags: uint64, log_privacy_level: int64 1, use_failover: bool,
     interface_index: uint64, hostname: string, delegate_id: data(32), protocols: uint64, service_scheme: "_443._https"}}

The reply format was unknown when this was written; it is found and the daemon exists (2026-12-18): see "Host names: mdnsresponder" at the end of section 13.

## 13. Pafari (our Safari) needs this of the web view (2026-12-18)

`apps/pafari` uses only public API: `WKWebView`, `WKWebViewConfiguration`, `WKWebsiteDataStore` (`nonPersistentDataStore` for a private window), `WKNavigationDelegate` (policy for navigation and responses, downloads through `WKDownload`), `WKUIDelegate` (new windows, JavaScript panels, file panel), `takeSnapshotWithConfiguration:` (tab overview thumbnails), `pageZoom`, `reload`, `reloadFromOrigin`, `goBack` / `goForward`, KVO of `title`, `URL`, `loading`, `estimatedProgress`, `canGoBack`, `canGoForward`.  It builds against the Mac's WebKit; the same source compiles against the port when WebKit.framework has these symbols.

What pearOS lacks today for Pafari's page view (from sections 3, 9-12):

| need | state |
|---|---|
| WebContent, Networking and GPU services start and answer | **works** for `loadHTMLString:` and JavaScript (section 9) |
| a URL load by IP address over TCP | **works** (section 11: NECP, `connectx`) |
| a URL load by host name | **daemon written and tested with Apple's client** (`d` `darwin/mdnsresponder`, see "Host names: mdnsresponder" below); a WKWebView load by name through it is **not yet run** (needs a pearOS VM) |
| HTTPS | **not tested** (TLS agents of Network.framework, `trustd`, certificate store) |
| drawing the page into a window | **works** (2026-12-18, section 14: four causes found and fixed, none of them in the remote layer path; `takeSnapshot` is still unproven) |
| `WKDownload` | untested (needs the file coordination and `quarantine` calls of Networking) |
| `WKWebsiteDataStore` persistence and the private store | untested (`com.apple.WebKit.Networking` sandbox directories work, section 10) |
| entitlements | `csops` blobs are off by default; WebKit's cross-process checks need `sysctl kern.darwinator.entitlements=1` |
| media, WebGPU, WebRTC | GPU process starts, nothing asked of it |
| `sqlite3` (Pafari's History.db), `libicucore`, `Security` | from the cache; `/usr/share/icu/icudt78l.dat` must be on the disk |

Pafari itself needs, besides WebKit: NSToolbar (unified style, `NSMenuToolbarItem`, `NSToolbarItemGroup`, `NSSharingServicePickerToolbarItem`), `NSSplitViewController` sidebar items drawn as the floating glass panel, `NSPopover`, `NSTabViewController` with toolbar style, system symbols (CoreGlyphs).  Whether each of these draws on pearOS's AppKit was not tried; the Mac VM run (apps `feature/pafari`) used Apple's AppKit.

### Host names: mdnsresponder (2026-12-18)

What Apple does (evidence): a host name load of WebKit's Networking process goes through Network.framework (`nw_resolver`), which links `libdns_services` (weak) and asks the Mach service `com.apple.dnssd.service` with `dnssd_getaddrinfo_*()` (the same string and the import `DNSServiceGetAddrInfo` of libsystem_dnssd, which uses the socket `/var/run/mDNSResponder`, are also in Network.framework).  The service belongs to the launchd job `com.apple.mDNSResponder.reloaded` of `/System/Library/LaunchDaemons/com.apple.mDNSResponder.plist` (program `/usr/sbin/mDNSResponder`, user `_mdnsresponder`, MachServices `com.apple.dnssd.service`, `com.apple.mDNSResponder.control`, `com.apple.mDNSResponder.log_utility`, socket `/var/run/mDNSResponder`).  The wire format is not private: Apple's open source `mDNSResponder-2600.140.3` (`mDNSMacOSX/dnssd_xpc.[ch]`, `dnssd.c` = the client, `dnssd_server.c` = the daemon, Apache-2.0) has it, and the strings and branches of the client in the dyld cache of 26.7.2 (`libdns_services`) match it (same keys, `error` -65554 for a negative answer, `negative_reason` accepted below 6).  It is a normal XPC connection (not an xpc pipe):

| message | keys |
|---|---|
| client to server `getaddrinfo` | `command` "getaddrinfo", `id` uint64, `params` {`hostname` string, `flags`, `interface_index`, `protocols` (the three must be there, else BadParam -65540: seen on the Mac), `service_scheme` ("_443._https" asks for the HTTPS record of the host, another scheme for the SVCB record of "scheme.host"), `delegate_id`, `use_failover`, `log_privacy_level`, `need_encryption`, ...} |
| the reply to it | `error` int64 (0 = started) |
| server to client, later, any number | `id`, `error` 0, `results` array of {`error` (0 or -65554 = no such record), `flags` (2 = Add), `interface_index`, `rname` (the name after the CNAMEs, **with its trailing dot**), `rtype` (1, 28, 65, 64), `rclass` 1, `rprotocol` (1 = unicast DNS, 0 = not DNS), `rdata` (4 / 16 bytes, or the SVCB record), `cname_update` (array of the CNAMEs, only when they changed), `negative_reason`, ...}; a failed request: `id`, `error` |
| client to server `stop` | `command` "stop", `id`; reply `error` 0, or BadReference |
| server to client `keepalive` | `command` "keepalive" (the client replies); our server never sends it |

Seen on the Mac VM (macOS 26.7.2, snapshot, the real daemon and Apple's client `dnssd_getaddrinfo_*` run by `darwin/mdnsresponder/test/dnssdgai`): `localhost` gives the A and AAAA results with interface index 4294967295 (LocalOnly) and protocol 0, and an HTTPS result `error -65554 negative_reason 3` (query suppressed); `pearos.xyz` with the HTTPS scheme gives the two A results with protocol 1 and a positive HTTPS record (type 5 in the client); a name with no answer (`nx-pear-test.pearos.xyz`, `.invalid`) gets **no result at all** with `flags` 0 (the daemon delivers negative results only when the client asks for intermediate results; ours always sends them, which every client takes); `www.apple.com` gives `rname` `e6858.dsce9.akamaiedge.net.` (the end of a CNAME chain of three).  Not known: the numbers 1, 2, 4 and 5 of `negative_reason` (3 is seen; 1 no data, 2 nxdomain, 4 no dns service, 5 server error follow the order of the cases in `dnssd_xpc_result_get_negative_reason`), and what `nw_resolver` sends in `flags` (the number was not captured).

What we have: `d` branch `feature/mdnsresponder`, `darwin/mdnsresponder` (BSD-2-Clause, plain C, our own code; Apple's open source only read).  The service name is `com.apple.dnssd.service`, job label `com.apple.mDNSResponder.reloaded` (`launchd/com.apple.mDNSResponder.plist`, started at the first look-up).  The names are resolved inside the daemon (`resolve.h`): `localhost` and `*.localhost` (127.0.0.1 and ::1, LocalOnly), a literal address, `/etc/hosts`, then unicast DNS to the servers of `/etc/resolv.conf` (up to 3, IPv4 or IPv6, two tries of 2 s, the search list for a single label), the queries A, AAAA and HTTPS / SVCB sent together on one socket with EDNS0, CNAME chains followed, the real rcode (NXDOMAIN = 2, no data = 1, no answer or a server error = 5).  It does **not** use `getaddrinfo(3)` of the system library: on the Mac that goes to the system's mDNSResponder socket, and on the lab VM the package daemon (`/var/run/mdnsd`, FreeBSD `mDNSResponder` 2881.120.11) closed the connection after the request of a Mac program (the `getaddrinfo` of a plain Mach-O returned EAI_NONAME 8 for every name, `localhost` too; not investigated: the earlier note in section 12 says it worked).  Not done: DNS over TCP (an answer that does not fit 1232 bytes is cut), mDNS (`.local`), DNSSEC, DoH / DoT, `need_encryption`, the entitlement check of `delegate_id`, `interface_index` scoping, tracker data, `validation_data`, the keepalive, `com.apple.mDNSResponder.control` and `.log_utility`, `queryrecord`-like commands (Apple's service has only getaddrinfo, keepalive and stop).

Tests: `darwin/mdnsresponder/test/dnssdgai` is Apple's own client (the SPI of `libdns_services`, dlopen'ed from the cache) as a program that prints every result.  (1) Mac VM: with the real daemon booted out and our job in its place, Apple's client and a system process of the Mac (pid 701, asking for `gateway.icloud.com`) were served by our daemon through `launchd`; (2) lab VM (FreeBSD, darwinator, our launchd, `darwin/mdnsresponder/test/labtest.sh`): our job is started on demand and the same client gets `localhost`, `/etc/hosts` names, a CNAME chain (`www.freebsd.org`, `www.apple.com`), IPv6, the HTTPS record of `pearos.xyz`, NXDOMAIN, IPv4-only and IPv6-only requests, all as the Mac's real daemon gives them (same types, `rname` with the dot, negative reasons).  Not verified: a real `WKWebView` / Pafari load of `https://pearos.xyz/bsd` (needs a pearOS VM with the stack and the TLS of Network.framework, section 13 table); the other `nw_resolver` paths (SRV / TXT through `DNSServiceQueryRecord` of libsystem_dnssd and `/var/run/mDNSResponder`); traffic of a real Networking process to our daemon.

## 14. Drawing the page (2026-12-18)

Test VM: the GPU VM (dv18.iso, cache5.img, virgl, ssh 2224), the Mac VM for every measurement (reims, snapshot, vGPU).  Programs and checks: `tests/webkit/calayerhost` (branch `feat/remote-layer-host`).  Result: a `WKWebView` that loads an HTML string or a `data:` URL **is drawn in its window** on pearOS (picture `~/.pear/pics/apps/wkwebview-pearos.png`, the Mac's own is `wkwebview-mac-window.png`: same red page, same blue box, same text).

### The premise was half right: what the Mac does

**Remote contexts (measured on the Mac VM with `catrace`, a tiny pair `ctxa` / `ctxb`).**  A process makes `+[CAContext remoteContextWithOptions:]` and puts a layer into it; nothing is special on the wire.  It sends the normal `CASRegisterClient` (0x9d0a: five port descriptors), the render server answers 0x9d6e with the context id as a **random 32-bit number** (`-[CAContext contextId]`, e.g. 2599761119, the same value that is in the header of every commit of that context, 0x9c42: `u32 seed, u32 context id, u64 time`) and the three notices 0x9dd0 / 0x9dd1 / 0x9dd2; commits go to the port of the answer.  Nothing is sent to the window server: the context is bound to no window.  The other process makes a `CALayerHost`, sets `contextId`, and its commit holds the layer object of class 0x1f (`flags u32, port (no bytes), i32 context id, u8`); the render server composites the hosted tree inside the host layer.  There is no further message between the two clients.  On the Mac the window showed the red layer with the blue sub-layer at the host layer's place.  `catrace` output of both processes: `~/.pear/tmp/web/out1/a.err`, `b.err`.

**What pearOS did.**  The hosting path existed (status items) and worked for this pair at once: the host window showed the layers.  One bug: a remote context commits before its host layer exists, and WindowServer gives a context that is bound to no window a render window of its own (the Dock's contexts are painted like that), so a **second copy** of the context stayed on the screen (bottom left, 300 x 200).  Fix (`SkyLight` `fca99a7`, `server/sls_carender.c` `repaint`): when a `CALayerHost` names a context that has a render window, the scene is shown again and `ca_show` releases the window ("shown only inside its CALayerHost, as on the Mac").  `tests/webkit/calayerhost/check.py SHOT pair` fails on the old build (100 red samples at the bottom left) and passes on the new one; `--selftest` runs in CI.

**WebKit on macOS 26 does not use a remote context for the page.**  The cache has `RemoteLayerTreeDrawingAreaMac`, `RemoteLayerTreeDrawingAreaProxyMac` and no `TiledCoreAnimationDrawingArea`: WebContent builds layer-tree transactions, the UI process builds `WKCompositingLayer`s (dump of the layer tree of the view in `wkwin`: an identical tree on the Mac and on pearOS after the fixes) whose `contents` are IOSurfaces made by the GPU process.  `LayerHostingContext` exists in WebKit for hosted media / model content only.  WebContent and GPU never look up `com.apple.CARenderServer` for a plain page (launchd log of the look-ups per pid).  So no change to `QuartzCore` (Apple's, from the cache) was needed; our parts are `carender-stub` (unchanged: it already forwards IOSurface ports as ids) and WindowServer's `ca_scene.c`.

### Four causes, in the order they showed (each found by a measurement, none in the remote layer code)

| # | symptom | cause | fix |
|---|---|---|---|
| 1 | the WebKit services are not started at all ("WK terminated"), UI dies in `-[NSData initWithContentsOfURL:]` | the ISO has no WebKit XPC bundles (the jobs exist, their program does not; launchd skips such a job at start) | dev only, as in round 2: the bundles and resources fetched from the Mac VM (`framework-resources.sh` list: XPCServices, Resources, ShareKit's plist) into `/System/Library`, stack restarted |
| 2 | WebContent hangs in a window (not without one): main thread in `ulock`, one thread in `thsusp` | **darwinator `thread_suspend`**: libpas' scavenger (bmalloc) suspends every thread that has a local cache through the name `pthread_mach_thread_np` gives; the MAIN thread's name is `0x103` = `NAME_THREAD_SELF`, which darwinator read as "the calling thread", so the scavenger parked itself for ever while it held the heap lock.  Found with dtrace (`thread_suspend` callers with the target name: `0x103` from tid 102241) and a probe (`tests/webkit/thr.c`: fails before, passes after) | darwinator `fix/thread-name-main` (fd3b752): another thread's use of the name means the oldest thread of the process (thread_suspend, thread_resume, thread_get_state).  `thread_suspend` of another thread still does nothing (libpas assumes it stops the thread: not done) |
| 3 | the page never renders: the layer tree of the view has no `WKCompositingLayer`, `requestAnimationFrame` runs once per 5 s (60 a second on the Mac) | the UI process's own log (`WKOSLOG=1`, `os_log_set_hook`) shows `ProcessThrottler::assertionWasInvalidated` over and over and `Error acquiring assertion: originator doesn't have entitlement com.apple.private.runningboard.roles` 72 times: **runningboardd refused every assertion**, so WebKit saw its processes suspended and froze their layer trees | `d` `feat/rbs-webkit-assertions` (d31df97): runningboardd grants a descriptor whose attributes are all `RBSDomainAttribute` of the domain `com.apple.webkit` (measured on the Mac VM, unsigned program, `xpclog.c`: reply `{"return-value": {bsx_class RBSAssertionIdentifier, clientPid, serverPid, count}}`, counts 177, 178, ...); every other assertion is still refused as on the Mac.  `research/docs/RUNNINGBOARD-WIRE.md` updated |
| 4 | the page's red background is drawn, the tiles (blue box, text) are not | the tiles are `layer.contents = IOSurface`: a type 0x39 `Surface` of **mode 1** that wraps another Surface; `ca_scene.c` skipped the inner object, so the layer looked like a 0 x 0 image with no pixel source and the IOSurface ids the stub had forwarded were never taken (WindowServer log: `attached 0 0x0`, two 12-byte out-of-line records per commit) | WindowServer `feat/surface-wrapper` (ca3daaf): the inner Surface's pixel source (`shm`) is the outer's |

### Things that are not the cause (looked at, measured, left)

Screens and display id (`[NSScreen screens]`, `CGMainDisplayID`: 1 on pearOS vs 836014528 on the Mac, both non-zero), window occlusion state (8194 on both), `CVDisplayLink` (60 Hz on pearOS: `tests/webkit/calayerhost/dltest.c`, also with display 0), `UseGPUProcessForDOMRenderingEnabled` off (same result), GPU process crash (it stayed up once cause 2 was fixed), `DYLD_INSERT_LIBRARIES` (does not work for programs that load frameworks from the cache: dyld falls back to the disk, "slice is not valid mach-o").

### State and what is not verified

* Verified on the GPU VM: `wkwin` with `loadHTMLString:` (page, colours, text identical to the Mac), with a `data:` URL, the layer tree equal to the Mac's.  Needed in the VM: `sysctl kern.darwinator.entitlements=1` (WebKit's cross-process checks) and the WebKit bundles from the Mac (cause 1).
* Not verified: an `http://IP/` page in `wkwin` or Pafari (no web server on the ISO: no python; the Networking path itself was proven on the lab VM in section 11), HTTPS, host names (mdnsresponder, another agent), `takeSnapshotWithConfiguration:`, scrolling and input, video / canvas / WebGL, the full e2e (not run: the e2e run belongs to the ISO work), the effect of the entitlements sysctl on Quick Look (it is off by default for that reason, section 10), a rebuilt ISO.
* The rAF rate on pearOS is about 10 a second against 60 on the Mac: the rendering loop is not as fast (not investigated; the GPU process draws through the Metal path of `metal2vulkan`).
* Ordered ISO rebuild: `darwinator` `fix/thread-name-main`, `d` `feat/rbs-webkit-assertions`, `SkyLight` `feat/remote-layer-host`, `WindowServer` `feat/surface-wrapper`, plus `macdeps` `feature/webkit-xpc` (the bundles; dev only, the product must not carry Apple's files) for anything that runs WebKit.

## 15. A page over http, a host name, https (2026-12-18)

Test VM: the GPU VM (dv18.iso, cache5.img, 9 GB, ssh 2224).  Tools: `tests/webkit/calayerhost/wkwin` (a `WKWebView` that loads a URL), `tests/webkit/calayerhost/httpd.c` (a tiny web server that serves every connection from its own child: the ISO has no usable python or perl standard library, and a server that handles one connection at a time hangs when WebKit first opens an idle second connection, a preconnect that sends nothing).

### Root cause of the Networking crash: `NECP_CLIENT_ACTION_ADD_FLOW` did nothing

Every `http://` load of a `WKWebView` killed the Networking process (SIGSEGV or SIGTRAP, a different place on every run: `objc_retain` of a freed object, a "class" that was a heap pointer in what the first report took for `class_createInstance`, libpas `deallocation did fail ... Alloc bit not set`).  Evidence, in the order it came:

* The death reports of darwinator gave the registers; the faulting code was in `nw_hash_table_get_node` users (a lookup by a 16-byte UUID, then `objc_retain` of the node's value, which was garbage), and the earlier reading "class_createInstance" was a mis-symbolized `objc_retain` (the a2s symbol table has only exported names).  Garbage in different heap objects on every run is memory written through a bad pointer.
* `sysctl kern.darwinator.necp_trace=1` shows what the process asks of the kernel before it dies: `necp_client_action` action 17 (ADD_FLOW) with a buffer of 60 bytes (a `struct necp_client_add_flow` of 36 bytes and one `necp_client_flow_stats` request of 24 bytes), then 18 (REMOVE_FLOW), 11 (COPY_ROUTE_STATISTICS, ENOTSUP) and so on.  Apple's header (`bsd/net/necp.h`, "Add a flow. Input: client_id; Output: struct necp_client_add_flow") says the kernel **writes** `registration_id` and, for every statistics request, `stats_addr`, the address of a block of the caller's memory (`necp_all_stats`, started with the type and version) that Network.framework keeps (`nw_path_flow_registration_get_stats_area`) and writes the flow's counters to.  darwinator accepted the call and wrote nothing, so `stats_addr` stayed whatever the caller's buffer held (stack or heap garbage) and the counters went through it into other objects.  It worked on the lab VM in round 3 only because that memory happened to be zero.
* Fix (`darwinator` `fix/necp-add-flow`, `syscalls_necp.c`): ADD_FLOW makes a v4 registration id, maps a zeroed block (`kern_mmap`) per statistics request, writes the type and version at its start and gives the address in `stats_addr`; REMOVE_FLOW (the registration id as the id) unmaps it; the flows of a process are dropped at exit; a client that does not exist, a buffer smaller than the header and more than 4 requests are refused.  The layout of the structures is Apple's public header (read for the numbers only).
* A / B on the GPU VM, the same stack, the same server: the ISO's own module (without the fix): 3 of 3 loads of `http://127.0.0.1:8080/` ended with the Networking process dead (SIGSEGV, status 0xb) and a failed provisional navigation; the module with the fix: 4 of 4 consecutive loads gave `didCommit` + `didFinish`, the page is drawn (pictures `pafari-pearos-wkwebview-http-ip.png`, `-full.png`).  `tests/webkit/kern` has 6 new checks (`necp ADD_FLOW` / `REMOVE_FLOW`: registration id, `stats_addr` is a writable block with the header, too small a buffer refused, a removed flow is gone): 0 failures.
* No Ghidra, no rea.  Only `objdump -D` of a few hundred bytes of the cache at the addresses of the death reports, to read the register usage (the lookup and the retain); no code was reconstructed.

Two things on the way that are not bugs of the fix but make a run look broken: `runningboardd` of the ISO refuses the WebKit assertions (the `d` fix of section 14 must be in the image: `RBS assertion ... Error acquiring` in the UI process log shows it), and WebKit's Networking opens a second, idle preconnect before the real request (a one-connection server hangs).

### Host names: mdnsresponder as a job

The ISO (dv18) was built before `d` `darwin/mdnsresponder`, so the job is not in it: installed by hand (the Mach-O built with clang + ld64.lld, a nullfs copy of `/usr/libexec/pearos/jobs` with the plist, the stack restarted; scripts in `tests/webkit/calayerhost/README.md`).  launchd starts `com.apple.mDNSResponder.reloaded` at the first look-up of `com.apple.dnssd.service` by the Networking process ("started the job", "serving com.apple.dnssd.service").  `http://localhost:8080/` and `http://pear-web.test:8080/` (a name of `/etc/hosts`) load: `didCommit`, `didFinish`, the request is in the server log.  DNS to the VM's resolver works (`pearos.xyz` gives its A records and the HTTPS record).

### https

The root certificates and the trust daemon were not on the ISO either ("Not in the ISO yet" in `Security/README.md`): `trustd` built from the repo (`sh build.sh`, 158 anchors) with its two jobs and `Certificates.bundle`.  Before it the load failed at once with `-1202 The certificate for this server is invalid` (a `SecTrust` evaluation without `com.apple.trustd`: the launchd log shows the Networking process looking up `com.apple.trustd.agent`, "NOT FOUND").  With it:

| site | result |
|---|---|
| `https://www.freebsd.org/`, `https://www.wikipedia.org/`, `https://www.google.com/` (HTTPS record `alpn=h2,h3`), `https://www.apple.com/`, `https://tls-v1-2.badssl.com:1012/` | `didCommit` (badssl: `didFinish`) |
| `https://pearos.xyz/bsd` **when the name comes from `/etc/hosts`** (no HTTPS record) | `didCommit` |
| `https://pearos.xyz/bsd`, `https://example.com/` (Cloudflare: the HTTPS record has `ech=`) | **hangs**: the TLS 1.3 handshake and the HTTP/2 connection preface complete (the server's SETTINGS are acknowledged), the request is never sent, after about 28 s `-1005 The network connection was lost` |

What was excluded for the Cloudflare case: QUIC (blocking UDP 443 with `ipfw` changes nothing; Google's record also offers h3 and loads), the trust evaluation (the error carries the chain pearos.xyz, WE1, GTS Root R4 that trustd built; trustd is idle), the HTTP server, a crash (the Networking process stays up and idle: only mach_msg and workq waits).  What is left that is specific to these hosts is **Encrypted Client Hello** (the `ech=` parameter of the HTTPS record that our mdnsresponder passes through as Apple's does).  Not analysed further: what Network.framework waits for after an ECH handshake (an answer of a service, an HPKE call?).  Open.

### Pafari

`Pafari file:///...` opens and draws a local page (window, toolbar, page) and a click on its link to `http://127.0.0.1:8080/index.html` reaches the server (the request is in the log), but the window stays at about 10 %: the UI process starts two new WebContent processes for the cross-origin load (a process swap) and both sit idle in `mach_msg`.  Not investigated.  Pafari given an `https://` URL on the command line shows no window (it takes a file path there).

### State and what is not verified

* Verified on the VM: `http://IP:port/`, `http://localhost:port/`, `http://name:port/` in `wkwin` (drawn); https for the sites of the table.
* Not verified: https with ECH (Cloudflare), Pafari loading a page over the network, `takeSnapshotWithConfiguration:`, `WKDownload`, cookies and the network cache across runs, the first-request latency (about 6 s for the preconnect and the Networking start).
* ISO rebuild needed for: `darwinator` (`fix/necp-add-flow`), `d` (`darwin/mdnsresponder` and its job are in `main` but not in dv18), `Security` (trustd, `Certificates.bundle`, the two jobs: `iso/build.sh` does not install them yet), plus the earlier list of section 14.  The WebKit XPC bundles are still dev only (`macdeps` `feature/webkit-xpc`).

## 16. https://pearos.xyz and Pafari, second round (2026-12-19)

### The DNS answer is not the cause (compared record by record with the Mac)

`d/darwin/mdnsresponder/test/dnssdgai` (Apple's client of `com.apple.dnssd.service`) now also prints what Network.framework reads from an HTTPS result (service priority, target name, port, `ech` size, the `alpn` values, the address hints; the `ech` accessor takes a second argument, a `size_t *`).  Run on the Mac VM (real mDNSResponder, macOS 26.7.2) and on the pearOS VM (our daemon), `pearos.xyz` with `_443._https`:

| field | Mac | pearOS |
|---|---|---|
| A results | 104.21.35.200, 172.67.179.26, protocol 1, ifindex 0 | the same |
| HTTPS result (type 5) | priority 1, name `pearos.xyz`, port 0, alpn `h3`, `h2`, hints 104.21.35.200, 172.67.179.26, 2606:4700:3036::6815:23c8, 2606:4700:3036::ac43:b31a | identical; `ech` 71 bytes |
| AAAA results | none (the Mac VM has no IPv6) | 2 (the VM has no IPv6 either; the real daemon does not report them) |

The only difference is the AAAA rows.  Experiments with our daemon on the load of `https://pearos.xyz/bsd` (each checked with `dnssdgai` that it took effect): without the AAAA rows; without `ech`; with `alpn` = `h2` only; without the hints; with `ech` and `h3` both removed: **no change**.  Also without any HTTPS record (the name from `/etc/hosts`): the same.  The one success of that case in the first round was not reproducible.  The Mac loads the same page with the same wkwin (`didCommit`, `didFinish`).

### What was fixed on the way: Darwin's IPPROTO_IP option numbers

A dtrace of `kern_setsockopt` of the Networking process showed `setsockopt(IPPROTO_IP, 28)` failing with ENOPROTOOPT on every UDP socket: Darwin's `IP_RECVTTL` 24, `IP_RECVTOS` 27, `IP_DONTFRAG` 28 are FreeBSD's 65, 68, 67.  `darwinator` `fix/ip-sockopts` (e51a733): setsockopt / getsockopt and the control-message types of `sendmsg` / `recvmsg` at level IPPROTO_IP are converted; `tests/webkit/kern` has 4 checks.  It did not change the load of `pearos.xyz`.

### What was excluded for the load that does not start

* QUIC / HTTP/3: with UDP 443 dropped (ipfw `deny`) or answered with ICMP unreachable (`unreach port`), and with `h3` removed from the record, the same.  `www.google.com` (record `alpn=h2,h3`) also tries QUIC and loads.
* Trust: `trusteval` of the chain pearos.xyz, WE1, GTS Root R4 gives TRUSTED, chain 3, in 0.08 s; trustd makes the same number of calls for `pearos.xyz` (6) and for `www.freebsd.org` (7).
* The HTTP/2 connection: the TLS 1.3 handshake, the connection preface and the SETTINGS acknowledgement complete.  That first connection carries no request on any site (github.com, www.python.org show the same preface-only connection); the request goes over a second connection that WebKit opens about 5 to 6 s later (github: 381 bytes of HEADERS in the first flight, the answer follows).  For `pearos.xyz` and `example.com` that second connection does not appear within 45 s; `www.microsoft.com` and `www.cloudflare.com` also have no commit in a 24 s window, `github.com`, `www.python.org`, `duckduckgo.com`, `www.wikipedia.org`, `www.freebsd.org`, `www.google.com`, `www.apple.com`, badssl commit.  So the question is not the TLS or the answer of the server but **what delays or withholds the request of the page load** (the 5 to 6 s are also the time of the WebContent process's own start); not found yet.  The Mac packet trace for comparison could not be taken (the Mac's `sudo` asks for a password).

### Pafari

* A click on an http link now loads the page (picture `pafari-pearos-http-link-full.png`), but only after several minutes: Pafari spins on the Mach service `com.apple.SafariPlatformSupport.Helper` (launchd log: **106 485** "NOT FOUND" look-ups in 15 minutes), the VM's load average is 5, and every UI event takes minutes.  The helper is a launch agent of Safari; a service of that name that accepts the connection (or answers) would stop the spin.  Not written.
* The address field: a click into it ends the process with SIGABRT: `+[NSXPCSharedListener endpointForReply:withListenerName:replyErrorCode:]: ... listener 'com.apple.view-bridge': Connection invalid` and `Connection Invalid error for service com.apple.hiservices-xpcservice`, a ViewBridge endpoint that ViewBridgeAuxiliary (running) does not hand out (the job's comment names only 'HostCallsAuxiliary' and 'ClientCallsAuxiliary').  Keys do reach Pafari (`cmd+t` opens a tab); the app must be active first (a click on the page), and the field cannot be used until the ViewBridge listener answers.
* The Pafari window of `https://pearos.xyz/bsd` is therefore not done; `https://www.freebsd.org/` in a WKWebView is (picture `pafari-pearos-wkwebview-https.png`).

## 17. Open / Save panel, ViewBridge and Pafari's helper (2026-12-19)

### What `'com.apple.view-bridge' Connection invalid` was (measured)

* The `com.apple.view-bridge` listener of `NSXPCSharedListener` is reached through the *view service's own name*: the connection that fails is the one to the service, which is missing.  The look-ups of Pafari's pid in the launchd log show `com.apple.TextInputUI.xpc.CursorUIViewService` and `com.apple.hiservices-xpcservice` "NOT FOUND" right after the click into the address field.  ViewBridgeAuxiliary itself runs and answers (Quick Look through it works, QUICKLOOK.md).
* The cache disk's `AppKit.framework/Versions/C/XPCServices` holds, for `com.apple.appkit.xpc.openAndSavePanelService.xpc`, **our old GNUstep stand-in** (an ELF program with a hand-written Info.plist: the JSON protocol of DESKTOP-SERVICES.md row 3), and nothing but empty directories for the other XPC services (CursorUIViewService, ...).  There is no job for it in the image.  Apple's bundle was taken from the Mac VM (dev only, `macdeps` should carry it like the WebKit ones: 348 KB, Info.plist `XPCService { JoinExistingSession, RunLoopType _NSApplicationMain, ServiceType Application }`, `LSBackgroundOnly`).
* Job added (`d` `feat/openpanel-service`, `darwin/appkit-xpc/launchd`, NOT merged): label and Mach service = the bundle identifier, as the Quick Look service's.  Two facts on the way: launchd's `access(X_OK)` of the program under `/System/Library/Frameworks/AppKit.framework/Versions/C/XPCServices/...` failed with ENOENT (dtrace of `kern_accessat` of launchd) although the file is there for every shell: the job started once the bundle lived under `/root/pf`; the reason of the difference is not found.
* Test program: `tests/webkit/calayerhost/openpanel.m` (`openpanel [seconds] [save]`, `PANEL_OSLOG=1` prints the process's own os_log lines).  **On the Mac VM** `+[NSOpenPanel openPanel]` gives an `NSOpenPanel`, the panel is visible with two windows and key (picture `~/.pear/pics/apps/openpanel-mac.png`); ViewBridgeAuxiliary (2 instances) and `openAndSavePanelService` are running.  **On pearOS** with Apple's bundle and the job: the program asks launchd for the service and for ViewBridgeAuxiliary (twice), the service starts, but **`+[NSOpenPanel openPanel]` returns nil**.  The program's own log gives the order: "SavePanel" strings loaded, ViewBridge keys read, `failed to lookup endpoint for mach service ... com.apple.windowserver.remote-view-events`, connections to `com.apple.ViewBridgeAuxiliary` and to the panel service activated, both then cancelled by the process itself, `Unable to get a connection to the delivery manager server` (BackBoard `BKHIDEventDeliveryManager`), **`Unable to obtain entitlements for process (NSPOSIXErrorDomain Code=2)`**, **`Unable to display open panel: your app is missing the User Selected File Read app sandbox entitlement`**.  The service shows almost no activity (5 `mach_msg2`, 6 `kevent_id`): the client never sends it a real message.  So the panel is refused on the client side, after the entitlement look-up of its own process fails with ENOENT; the decision "this process is sandboxed" (what makes a missing entitlement fatal) was not found (not `kern.darwinator.entitlements`, 0 or 1; a result written for `__mac_syscall("Sandbox", 2)` did not change it: reverted).  A static look at the AppKit code was not possible (the string is a CFString with a chained pointer).
* Needs next: AppKit's route to "sandboxed" (which libsystem call: `sandbox_check`, `csops`, an `LSApplication` flag), by tracing the calls of `openpanel` between "SavePanel" and the message, then the second look-up `com.apple.windowserver.remote-view-events` (a WindowServer service for remote views).

### `com.apple.SafariPlatformSupport.Helper`

`SafariPlatformSupport.framework` (in the cache; Safari and Pafari link it) looks the name up; without it the look-up failed at once and was repeated in a tight loop: 106 485 "NOT FOUND" in 15 minutes, launchd and the VM busy (load 5), Pafari's events taking minutes.  On the Mac the name belongs to no launch agent (`/System/Library/LaunchAgents` has no such plist): it is an XPC service of the framework, found by its bundle identifier.  `d` `darwin/xpcstub` (merged, `faab5f7`): a Mach service that takes every connection and answers every message that has a reply with an empty dictionary (`-v` prints what clients send), plus the job.  Verified on the VM: a click on a link of the local page loads the served page in about 30 s (minutes before), the helper look-ups succeed, and a click into the address field no longer ends Pafari (the SIGABRT of section 16).  No message was seen to reach the stub.  Typing into the address field still does nothing (keys reach Pafari: `cmd+t` opens a tab; characters do not enter the field; `BKHIDEventDeliveryManager` and the input services are not there), so Pafari still cannot be given a URL on pearOS.

## 18. Why `+[NSOpenPanel openPanel]` is nil: the window server's remote-view-events service (2026-12-19)

Not secinitd, not entitlements.  Measured by comparing the os_log of the same test program on the Mac VM and on pearOS (`openpanel` with `PANEL_OSLOG=1`, the Mac's log copied out: 2 519 lines):

* The Mac's log has **no** "Unable to obtain entitlements" line.  Before the panel service is contacted it has: `BSXPC(com.apple.backboard.hid-services.xpc[C:2])-as(com.apple.windowserver.remote-view-events)`, "Got activation reply from server WindowServer:211", "Established", "Remote proxy: <CPXRemoteViewEventProtocolClientCallsServer>".  pearOS has `failed to lookup endpoint for mach service (on behalf of BSService name: com.apple.windowserver.remote-view-events)` and the launchd log shows `com.apple.backboard.hid-services.xpc` and `com.apple.backboard.BKSEndpointProviderService` NOT FOUND.  The later "Unable to obtain entitlements ... missing the User Selected File Read entitlement" is the fallback of AppKit when this connection (BoardServices, BSXPC) cannot be made; the unsigned program is "not signed at all" on the Mac too.
* `csops` was checked: CS_OPS_STATUS flags (0 or 0x20020003), `kern.darwinator.entitlements` 0 or 1: no change.  `__mac_syscall("Sandbox", 2)` is only `mach-lookup` / `file-read-data` / `user-preference-read` / `process-info` checks.  No secinitd look-up is made by the test program (libsecinit is silent for a program without the app-sandbox entitlement); secinitd is needed for App Sandbox programs (QUICKLOOK.md), not for this.
* On the Mac the service is served by the window server (SkyLight: `CPXRemoteViewEventServer` with `CPXRemoteViewEventServerDefaultConfig`, `CPXRemoteViewEventManager`, protocols `CPXRemoteViewEventProtocolClientCallsServer` (`passEventUpstreamToHost:fullDispatch:reply:`) and `...ServerCallsClient` (`sendEventToHost:fullDispatch:reply:`)); the job is `com.apple.WindowServer` (`com.apple.backboard.hid-services.xpc` is one of its Mach services, `_ExperimentalNonLaunching`).  The BoardServices server of pearOS's WindowManager (wm-stub) is the model: it answers a BSXPC connection and the clients see "Got activation reply".
* `d` `feat/hid-services` (**not merged, work in progress**): an Objective-C program (built on a Mac) that starts SkyLight's own `CPXRemoteViewEventServer` with its default configuration (domain `BKSHIDServices`, service `com.apple.windowserver.remote-view-events`, interface `BSMutableServiceInterface` with the two protocols) and the job for the name.  With only a stub (`xpcstub`) on `com.apple.backboard.hid-services.xpc` the client's BSXPC connection activates but is never "established".  With the program the server dies at `BSServiceConnectionListener.m:197: failed to find domain 'BKSHIDServices'`: the domain is not known in a process that is not the window server.  The domain list of BoardServices (`BSServiceManager`: `bootstrapDomains`, `dynamicDomains`, `registerDynamicDomainsFromPlist:`, `registerDynamicConfiguration:`) is filled in the window server (the string `BKSHIDServices` is in `SkyLight.framework/Resources/WindowServer` and in SkyLight only; no plist of the Mac has it).  Dynamic domains "may not specify a mach name" and must be `ManualSession`, so a plain registration does not give the name `com.apple.backboard.hid-services.xpc`.
* Next: (a) find how the window server declares the domain (the `BSServiceDomainSpecification` it builds: `identifier`, `machName`, `services`; `bootstrapDomains` is read by `BSServiceManager` at its first use, a subclass or a registration before that may be enough), try it in `hid-services`; or (b) serve the name from our own WindowServer in C with the BSXPC wire (the NSXPC-like encoding `bsxpc_SEL`, `bsxpc_CID`), which wm-stub / WindowManager show how to read.
* Tools: `tests/webkit/calayerhost/openpanel.m`, `bsprobe.m` (class and protocol dump by the Objective-C runtime).  Pafari's address field has the same cause as the panel (it also asks the remote view services first).

## 19. The HID services domain: how BoardServices gets it, how far `hid-services` got (2026-12-19)

* **Where BSServiceManager's domain list comes from (found).**  `BSServiceDomains` in the **Info.plist of the process** (or in its environment; both at once is an error: "BSServiceDomains cannot be defined in both the environment and the Info.plist").  The WindowServer's own Info.plist (`launchctl plist __TEXT,__info_plist .../Resources/WindowServer`, Mac VM) is: `BSServiceDomains = { BKSHIDServices = { MachName = com.apple.backboard.hid-services.xpc; Services = { BKHIDEventDeliveryObserver = {}; BKHIDEventDeliveryManager = {}; com.apple.windowserver.remote-view-events = {}; } } }`.  `d/darwin/wm-stub/Info.plist` is the same form for `com.apple.windowmanager`.  So the domain, its Mach name and its three services are declared by the window server's own bundle; no plist elsewhere has the name (the earlier "failed to find domain 'BKSHIDServices'" was this).
* **`d` `feat/hid-services` (not merged; the open panel is still nil).**  An Objective-C program (built on the Mac VM, `-Wl,-sectcreate,__TEXT,__info_plist,Info.plist` with the plist above, BoardServices / BackBoardServices / SkyLight from the cache) with three `BSServiceConnectionListener`s on the domain.  Verified on the pearOS VM: the listeners come up ("listening for ..."), launchd starts the job at the first look-up, and the clients' BSXPC connections arrive ("connection to com.apple.windowserver.remote-view-events", "connection to BKHIDEventDeliveryManager", "... DeliveryObserver" from the open panel's process).
* **What stops it.**  (1) SkyLight's own `CPXRemoteViewEventServer` / `CPXRemoteViewEventManager` abort outside the window server (`WSMainThreadBlockHoistCreate`: `pthread_main_np() != 0` in a connection callback; created on the main thread they abort in `BSMachPortTaskNameRight` / an assertion with a private message): replaced by our own object that answers `passEventUpstreamToHost:fullDispatch:reply:` with nil.  (2) The other two services need a `BSServiceInterface` with their protocols (`BKSHIDEventDeliveryManagerServerInterface` / `ClientInterface`, `BKSHIDEventObserverServerInterface` / `ClientInterface`: methods in `hid-services -dump`): `+[BSServiceInterface interfaceWithServer:client:]` asserts `[proto isKindOfClass:BSObjCProtocolClass]` for the Protocol objects of `objc_getProtocol` (pearOS: the isa of protocols of the cache is not what BoardServices expects; SkyLight's own interface for remote-view-events, made from its own `@protocol`, passes); with `interfaceWithIdentifier:` only the connection is accepted and the delivery manager's connection fails with a private message `{ <private> }.`.  (3) After activation each connection is **invalidated at once** ("connection ... invalidated"): the Mac's client log has "Got activation reply from server WindowServer:211", "Established", "Remote proxy: <CPXRemoteViewEventProtocolClientCallsServer>"; ours stays at "Pending event until connection established" and the open panel still returns nil.  The reason of the invalidation was not found (the os_log of the server has no error line for it).
* **Not tried (the ~1 h of option (a) is used):** the BSXPC wire from our own WindowServer (option (b)); making the `Protocol` objects acceptable (find why `isKindOfClass:` fails: `protocol_t.isa` of the cache's protocols, or take the protocol from a class that adopts it: `class_copyProtocolList` of a loaded class); reading what the Mac's WindowServer does when it accepts (the Mac's server side log, a shim in a process of the Mac that loads the same classes and runs the same listener: the stack in `-[CPXRemoteViewEventServer listener:didReceiveConnection:withContext:]` configures the connection with `setInterface:`, a target and a queue as `hid-services` does).
* Tools: `tests/webkit/calayerhost/bsdomains.m` (the manager's ivars and methods on a Mac), `hid-services -dump PATTERN`.

## 20. Open panel: the BSXPC connection works; two real causes found, a third one is open (2026-12-19)

Measured on the pearOS GPU VM with `hid-services` (d `feat/hid-services`) as the job of `com.apple.backboard.hid-services.xpc`, and on the Mac VM.  The open panel still does not appear (`+[NSOpenPanel openPanel]` is nil), but the chain has moved a long way.

* **The BSXPC connection is fine (corrects section 19).**  The server log shows "Activation message received", "Established", "connection to com.apple.windowserver.remote-view-events"; the client log shows "Got activation reply from server hid-services", "Established", **"Remote proxy: <CPXRemoteViewEventProtocolClientCallsServer>"** (and the same for `BKHIDEventDeliveryManager`: "Remote proxy: <BKSHIDEventDeliveryManagerServerInterface>"): the lines of the Mac.  The "invalidated at once" was the client process exiting at the end of the test ("invalidated because the client process (pid N) either cancelled the connection or exited").  The delivery manager's target only logs "Dropping message. No method found for @selector" because its interface was made with `interfaceWithIdentifier:`.  The `Protocol` question is settled: `PANEL_PROTO=1 openpanel` prints `PROTO NSObject isa Protocol (same) Protocol class Protocol isKindOfClass 1` on the Mac **and** on pearOS: pearOS's protocol objects are of class Protocol, libobjc is not the problem (the assert of `interfaceWithServer:client:` needs another look, it is not needed for the panel).
* **Cause 1 (fixed in darwinator, branch `fix/csops-entitlements-einval`, commit 78dfb62, VM-verified, not merged): `csops` 7 / 16 answered ENOENT.**  `PANEL_STACK=1 openpanel` (the call stack of every "Unable ..." log line) shows the refusal comes from `-[NSSavePanel _initBridgeAndStuff]` -> `+[NSSavePanel(SharedWithService) _clientWithSecurityTaskRef:hasEntitlement:sandboxPermissions:]` ("Unable to obtain entitlements for process") and `REPORT_APP_ENTITLEMENTS_INSUFFICIENT` ("your app is missing the User Selected File Read ... entitlement").  `csprobe` (tests `webkit/calayerhost/csprobe.c`) on the Mac: for an unsigned program `csops(pid, CS_OPS_ENTITLEMENTS_BLOB / DER, ...)` = -1 / **EINVAL** (flags 0, not CS_VALID); `SecTaskCopyValueForEntitlement` = NULL without an error; `SecTaskCopyValuesForEntitlements` = an empty dictionary.  darwinator gave ENOENT, which SecTask turns into an error.  With EINVAL pearOS prints exactly the Mac's `csprobe` lines and the two "Unable ..." lines are gone.  (It does not need `kern.darwinator.entitlements`: both values give EINVAL for an unsigned program.)
* **Cause 2 (open): the panel's view service dies.**  With cause 1 fixed AppKit goes on, connects to `com.apple.appkit.xpc.openAndSavePanelService` (the job of `d` `feat/openpanel-service`) and waits in `_initBridgeAndStuff` for the service to "advance to the configuration phase" ("Advance to configuration phase semaphore timed out", NSSavePanel.m:448: the 60 s wait; the panel is nil after it).  The service never answers because **it crashes (SIGSEGV)** a few seconds after it starts: `darwinator: com.apple.appkit.xp[PID] died of signal 11 at 0x7ff821c0f620 (... fault address 0x260)`, always at the same place, with the three file-system layouts tried below.  The faulting code (objdump of the cache: 0x7ff8088035ec unslid, 16 bytes) is a block of DesktopServicesPriv's `TNode` code (called from a `TNode` function: `TNode::RemoveChildrenDeep`'s neighbourhood by the nearest exported symbol, the names of the cache's symbol file are only hints): the block calls a helper with the node's `FSNode` (`this+0x20`), gets a `TNodePtr` (a shared_ptr, two words) that is **null**, and reads `node->+0x260` without a check.  So a TNode that must exist (a volume or a sidebar place) was not made.  Before the volume fixes below the first crash was a different one, `TNode::GetPath` (fault 0x40) from `NodeContextOpen` / `TFENode` / `FI_FinderURLResolver`, i.e. also a missing volume node.  The `d` `darwin/diskarbitrationd` README says what is probably missing: **the descriptions of DiskArbitration have no volume name and no volume kind** (`dacheck` on the VM: `appeared disk3s4s1: description yes, volume "-", kind -, path /`; on a Mac: name "Macintosh HD", kind apfs, a UUID); the TNode volume list is built from them (`DADiskCopyDescription`).  Not tested yet: give the root and data volumes a name, a kind (`apfs`) and a UUID in DiskArbitration (the upstream `_DAFileSystemCopyNameAndUUID` asks `getattrlist(ATTR_VOL_NAME | ATTR_VOL_UUID)`; the unit state `_kDAUnitStateHasAPFS` and the probe stage of DAStage.c set kind/name, they need the apfs file system module, which pearOS does not have), then run again.  A second suspect is a FileProvider node (`-[FIDSNode_FPProvider isFPv2]` is the nearest symbol of the helper): there is no `fileproviderd`.
* **Two real bugs found on the way (darwinator, same branch, commit 783da38, NOT verified against regressions: Finder e2e was not run):** (a) the files of every **tmpfs** mount (the ISO's home, /tmp, /var) had an `st_dev` that no `getfsstat` entry had (stat 0xff00ff0c, getfsstat 0x8700ff0c, statfs of a path "apfs data volume" 0x1000009): `FileIDTreeGetVRefNumForDevice(dev) returned -35` for every file of the home directory (measured with `fsprobe`, tests `webkit/calayerhost/fsprobe.c`; on a Mac `st_dev` of a file = `f_fsid[0]` of its volume).  Now the tmpfs devices are the data volume's (16777225) and the tmpfs mounts are hidden from `getfsstat`.  (b) tmpfs mounts number their root directory 2 and the files from a small number, so after (a) the file ids of two mounts collided: `fsgetpath(fsid data volume, id 2)` gave "/" for the home directory (the table of ids and the rule "id 2 is the root"), and the service built the paths "/Desktop", "/Documents".  The id of a tmpfs file now carries the mount number (stat, getattrlist, fsgetpath's table).  The crash of Cause 2 is the same before and after both.
* **Mach services the clients ask for and that nobody serves** (launchd log, this run): `com.apple.coreservices.sharedfilelistd.xpc` (the Finder sidebar's favourites), `com.apple.window_proxies` (16), `com.apple.fonts` (14), `com.apple.linkd.autoShortcut`, `com.apple.sharingd.nsxpc`, `com.apple.storagekitd.dm`.  Which of them the service needs was not tested (an `xpcstub` job per name is the quick test).
* **What is missing for the panel, in order:** (1) merge Cause 1 (needs the Finder e2e run); (2) find which TNode the service cannot make: the next step is a build of the crash helper's caller chain with names (the `FSNode` / `TNode` symbols of DesktopServicesPriv are partly local; a Mac-side `lldb`/`atos` run of the same `openAndSavePanelService` with the real classes gives the names at once: start it by hand on the Mac VM and break at `TNode::FindFolder`), and give DiskArbitration the volume name / kind / UUID; (3) then the ViewBridge host window (the panel's remote window in the window server) is the next thing to meet.  Time box (2 h) used up at step (2); `tests/webkit/calayerhost/openpanel.m` (`PANEL_STACK=1`, `PANEL_PROTO=1`, `PANEL_OSLOG=1`) is the harness; dtrace scripts used: `fbt:darwinator:darwin_fsgetpath`, `darwin_getattrlist`, `darwin_stat64` entry with `copyinstr`, filtered on `execname == "com.apple.appkit.xp"`.

## 21. Open panel, second round: DiskArbitration keys done, the crash is named, still not solved (2026-12-19)

* **DiskArbitration descriptions (done, `d` `feat/da-volume-keys` fd02b70, VM-verified, not merged).**  `tests/webkit/calayerhost/dadump.c` dumps `DADiskCopyDescription` for `/`, `/System/Volumes/Data` and BSD names.  Mac (macOS 26.7 VM): `DAVolumeKind = apfs`, `DAVolumeName` ("Untitled", "Untitled - Data"), `DAVolumeUUID` (= `DAMediaUUID`), `DAVolumeMountable = 1`, `DAVolumeNetwork = 0`, `DAVolumePath`, the data volume also `DAVolumeType = APFS`, plus the media keys.  pearOS before: all the media keys but none of kind / name / UUID / type, `DAVolumeMountable = 0`.  `darwin/diskarbitrationd/src/volfill.c` (a main-queue timer; the daemon ends in `dispatch_main`, not a run loop) fills them from `getattrlist(ATTR_VOL_NAME | ATTR_VOL_UUID)` (the daemon's own `_DAFileSystemCopyNameAndUUID`) and the media name.  Result on the VM: boot volume `apfs`, "Untitled", UUID of darwinator's table; data volume `apfs`, "Data", `APFS`; the data volume's UUID is still zero (darwinator's getattrlist gives none for it) and `DAMediaUUID` of the boot volume is set.  **The panel's service crashes exactly as before**: DiskArbitration was not the missing piece.
* **The crash, named.**  `tests/webkit/calayerhost/symaddr.c` (dladdr in a process of the same cache; the a2s names of section 20 were wrong, they come from another symbol file) gives the real names: the fault (0x7ff821c0f620, reading `[node+0x260]` of a null pointer) is in `___ZZN5TNode24RemoveExtendedPropertiesEvENK3$_0clEv_block_invoke`, called from `ExceptionSafeBlock` in `___ZN5TNode24RemoveExtendedPropertiesEv_block_invoke`, run by a libdispatch root-queue worker: `TNode::RemoveExtendedProperties()` queues a block that gets the node's own `TNodePtr` (a shared_ptr copied under a lock from a member of the captured FSNode wrapper) and dereferences it; the pointer is null, i.e. the TNode was already gone.  On the Mac VM `lldb` attaches to the panel's view service (the VM's SIP has Debugging Restrictions disabled: `csrutil status`), and a breakpoint on all 7 `RemoveExtendedProperties` locations of DesktopServicesPriv is **never hit while the panel opens normally** (85 s).  So on pearOS this function runs on an abnormal path: a TNode is created and thrown away at once (a node that fails a check), then its async clean-up finds the wrapper empty.  Which node and which check is not known.
* **Eliminated** (each tried on the VM, the crash does not move): the `csops` answer (fixed, section 20), the tmpfs volume / file id bugs (fixed, same branch), the DiskArbitration name / kind / UUID, the home folder's `Documents` (renamed away), xattr calls (the service makes none), a missing `fileproviderd` is **not** proven (no lookup of a FileProvider name is seen).  Lookups of `/Documents`, `/Desktop`, `/Developer`, `/Developer/Applications`, `/.localized`, `/System/Cryptexes/App` fail with ENOENT in the service: they are the per-volume special-folder probes and a Mac's volume root has none of them either.
* **Tools learned:** `dtrace` with `fbt:darwinator:darwin_*` and `copyinstr(*(uint64_t *)arg1)` shows every path a Darwin process uses (scripts in section 20); `DYLD_INSERT_LIBRARIES` cannot be used on a pearOS process (dyld then does not use the cache: "slice is not valid mach-o file" for Foundation; `tests/.../svclog.m` is therefore useless); a job's environment is read when the stack starts (a plist edit needs `service wsbsd_macstack` restart); the Mac VM has `lldb` working on system processes and DTrace restrictions disabled: that is the way to compare (next: on the Mac, break on `TNode::TNode` / `TNode::TNode(FSNode)` constructors and on `TNodeEvent` posts while the panel opens, and on pearOS log the same through `dtrace`'s `pid` provider if it exists, to find the first node that is made and dropped).
* **Sanity (Finder with the new darwinator module, csops + tmpfs changes, DiskArbitration keys):** the Finder starts and a new window (cmd+N) opens with its sidebar (Favorites, iCloud Drive, the "Untitled" volume): picture `~/.pear/pics/apps/finder-sanity-csops-tmpfs-1.png`.

## 22. Open panel, third round: the TNode crash is a missing volume for nullfs files; the service now runs, a nib lookup is next (2026-12-19)

* **Root cause of the view service's crash (fixed, darwinator `fix/csops-entitlements-einval` 390ac0d, VM-verified, not merged).**  `/System/Library`, `/usr/lib` and `/System/Applications` are **nullfs** mounts on pearOS, and a nullfs vnode's `st_dev` is the mount's own device.  `tests/webkit/calayerhost/attrprobe.c` (every single `getattrlist` attribute bit of a path) showed `ATTR_CMN_DEVID` 0xff000006 for `/System/Library` against 0x01000009 for `/System`: no volume has that device (FileIDTree: "no volume"), so the service's TNode code looped (`lstat /`, `getattrlist /System`, `getattrlist /System/Library`, `statfs /System/Library`, about 50 times, `tests/webkit/calayerhost/svcfull.d`), made nodes that failed and was killed in `TNode::RemoveExtendedProperties` (the null `TNodePtr` of section 21).  The same rule as for tmpfs (section 20): nullfs devices are the data volume's number, the ids carry the mount number, and nullfs mounts are not listed by `getfsstat` (a Mac lists none).  After it **the service no longer dies, the 60 s wait is gone (the panel answers in 3 s) and `+[NSOpenPanel openPanel]` is still nil for a new reason**.
* **How it was found.**  The Mac's own sequence was recorded with dtrace on the Mac VM (its SIP has DTrace restrictions off; `sudo` with the password `pear`): `macpaths.d`; the service there does not walk the volumes at all, pearOS did (volume list first).  The comparison of single `getattrlist` bits (`attrprobe`) Mac against pearOS is in `~/.pear/tmp/web/mac-attr.out` and `pear-attr.out`: pearOS lacks `ATTR_CMN_OBJPERMANENTID`, `EXTENDED_SECURITY`, `UUID`, `GRPUUID`, the dir bits 0x8/0x10/0x20, the volume bits 0x800, 0x80000..0x800000 and 0x10000000/0x20000000 (FSTYPENAME, FSSUBTYPE, SPACEUSED, QUOTA, RESERVED sizes) and answers EINVAL to file attributes asked of a directory, where a Mac answers with an empty result (len 4).  None was needed for the crash; they are the next gaps of `getattrlist`.
* **Other facts of the dev VM (not product bugs).**  The cache disk `cache5.img` had no `Data` directory, so the rc's `mkdir -p /System/Volumes/Data` failed and the nullfs mount of "/" at the data volume's path was missing (statfs and getattrlist of that path: ENOENT; a Mac answers both): `mmd -i cache5.img ::Data` on the laptop (cache builder: `macdeps` / `iso` should create it).  Mounting a unionfs over `/System/Volumes` to get that directory **deadlocks the kernel** (every access to /System/Volumes hangs, dyld cache included): do not; reboot with the VM script instead (`system_reset` of the QEMU monitor leaves sshd off: use `qemu quit` and start again).
* **What stops the panel now.**  The service starts, answers the bootstrap and then throws `-[NSNib _initWithNibNamed:bundle:options:] could not load the nib 'TagEditorView' in bundle NSBundle </tmp> (not yet loaded)` from `-[FI_TViewController loadView]` (FinderKit) in `-[NSViewServiceMarshal bootstrap:withReply:]`; the error comes back to the client as ViewBridge error 14 and `+[NSOpenPanel openPanel]` gives nil.  The dev cache disk had only `Info.plist` in `FinderKit.framework/Resources`; the nibs (2.4 MB, `Base.lproj/*.nib`) are `Versions/A/Resources` of the Mac (tar made on the Mac VM, copied into the running VM's /System/Library in the three places a `FinderKit.framework` has its Resources), and the error is the same: the bundle the nib is looked up in is `/tmp` (the main bundle of the host program), not FinderKit.  `bfc` (tests) shows `+[NSBundle bundleForClass:]` and `class_getImageName` are right on pearOS for FinderKit classes, and so are `+[NSBundle bundleWithIdentifier:@"com.apple.FinderKit"]` and `bundleWithPath:` + `pathForResource:TagEditorView ofType:nib` (same lines on the Mac and on pearOS, `bfc`).  So FinderKit can be found; the view controller of the panel gets no bundle (nil, then AppKit takes the main bundle, which in a ViewBridge service is the host's: /tmp) where a Mac passes FinderKit.  Next: on the Mac VM break with lldb on `-[NSNib _initWithNibNamed:bundle:options:]` in the service while the panel opens and print the bundle argument and the caller chain; then find what differs on pearOS in that caller (the view controller subclass in FinderKit sets its `nibBundle` from a class or an identifier lookup).
* **State of the VM tools** (all in `~/.pear/tmp/web`): `vmrestart.sh` (restart the GPU VM and sign in), `prov.sh` (tools, the service bundle from `vbpanel.tar` (Apple's, dev only, from the Mac VM), jobs, diskarbitrationd), `reload-dk.sh MODULE`, `buildvm.sh` (the FreeBSD build VM on 2222 must be running to build the module), `serial_raw.py` (root shell over the serial console when ssh is down; root login needs `PermitRootLogin yes` and the key in `/var/run/wsbsd_authorized_keys`).

## 23. Open panel, fourth round: the nib lookup is not about the bundle, pearOS takes another path than the Mac (2026-12-19)

* **The Mac, with lldb on the view service while the panel opens** (SIP debugging off; breakpoints on `-[NSViewController initWithNibName:bundle:]` and `-[NSNib _initWithNibNamed:bundle:options:]`): the first nib is `ColumnView` with the bundle `NSBundle </System/Library/PrivateFrameworks/FinderKit.framework>` (made by `FI_TBrowserContainerController createBrowserViewWithViewStyle:`), then browser column controllers with nil names.  **`TagEditorView` is never loaded there during the opening.**  `-[FI_TViewController initWithNibName:]` (disassembled with lldb on the Mac) is: bundle = `[self nibBundle]`, then `initWithNibName:bundle:`; `+[FI_TViewController nibBundle]` gives the FinderKit bundle on pearOS too (`bfc`: `nibBundle -> NSBundle </System/Library/PrivateFrameworks/FinderKit.framework> (loaded)`, the same line on the Mac).  So the nil bundle is not a bundle-lookup bug of the dyld-cache frameworks: on pearOS the service asks for a controller (the tag editor of the panel) that the Mac does not build at this moment, and that controller has no bundle.
* **Open: which controller and why.**  On pearOS the nib error comes out of `-[NSViewServiceMarshal bootstrap:withReply:]` (the first message of the remote view, before any `ColumnView`); the service makes no file-system call for `TagEditorView` (dtrace `svcfull.d`: the last calls are the special-folder probes, then the exception), so it fails before AppKit looks for a file: the bundle object is the host's main bundle (`/tmp`).  The exception text in the os_log line is cut at about 1000 characters (frame 7 of the stack); the class of the controller and its creator are not known.  Next: print the whole exception on pearOS (the client's `-[NSRemoteView]` error: a patched `openpanel` that installs `NSSetUncaughtExceptionHandler` is useless, the exception is in the service: run the service by hand with `NSDebugEnabled` / an `NSExceptionHandler` through the job's environment, which is read at stack start) and compare with the Mac's first bootstrap (lldb: `-[NSViewServiceMarshal bootstrap:withReply:]` and the objects it creates).
* **Kernel module to merge first (for the coordinator).**  darwinator branch `fix/csops-entitlements-einval` is `fix/csops-entitlements-einval` (three commits on top of main e51a733: `78dfb62` csops EINVAL, `783da38` tmpfs as the data volume, `390ac0d` nullfs the same).  Module built from that head, not an ISO: `~/.pear/tmp/web/dk/darwinator-390ac0d.ko` (sha256 `e5cfe81794593fa4629215c6c7fc1838a57cfc6f85b18922f77288ffbb68cd72`, 563968 bytes, built on the FreeBSD build VM from the worktree `~/.pear/tmp/dar-cs`).  It runs on the GPU VM now with the Finder up and a window opening (picture `finder-sanity-csops-tmpfs-1.png` was taken with the first two commits).  **The Finder e2e has not been run**: the changes touch `stat`, `getattrlist`, `statfs` and `getfsstat` for every program, so run it before main.  For the panel itself these three are the necessary kernel part; the rest (DiskArbitration keys `d` `feat/da-volume-keys`, the jobs of `feat/hid-services` and `feat/openpanel-service`, the dev cache disk with a `Data` directory and FinderKit resources) is dev setup.
