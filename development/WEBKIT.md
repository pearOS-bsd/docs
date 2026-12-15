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
| same, second thread, `JSC_useJIT=false` | **works**: `6*7`, a 30 million call loop (1.5 s), a WebAssembly module |
| second thread, JIT | dies in `WTF::registerThreadForMachExceptionHandling`: `thread_set_exception_ports` returns `MACH_SEND_INVALID_DEST` |
| second thread, JIT, `JSC_usePollingTraps=true JSC_useWasmFaultSignalHandler=false JSC_useWasmFastMemory=false` | **works**, with Baseline, DFG and FTL compiles |
| `WKWebView initWithFrame:configuration:` | **works** (object returned) |
| `loadHTMLString:` | looks up the three XPC services, then dies in `XTCopyPropertiesForAllFontsWithOptions` (font registry; the lab VM had no daemons running) |

The `jsc` command line tool was not tried: it is a file of macOS (`JavaScriptCore.framework/Versions/A/Helpers/jsc`), not in the cache.

## 3. What must work, in order

| # | item | state | evidence / note |
|---|---|---|---|
| 1 | `mach_vm_map` with `VM_FLAGS_OVERWRITE` and no memory object | **missing** | libsyscall sends it as MIG 4811 when the maximum protection is not `ALL`; `mach_ipc.c` case 4811 uses `VMFS_NO_SPACE` for fixed addresses.  The trap path (`mach_anon`) handles the flag.  Same case also maps with `MAP_INHERIT_SHARE` and ignores the `inherit` argument (read, not tested) |
| 2 | main thread stack bounds | **wrong** | `pthread_get_stackaddr_np` = `0x7ff7bff00000` while `sp` is `0x7ff7bffff367`.  `macho_add_apple` gives no `main_stack=` string (likely cause, not proven).  `RLIMIT_STACK` is 512 MB (8 MB on a Mac) |
| 3 | `thread_set_exception_ports` (MIG 3613) from a secondary thread | **fails** | log: `send to the name 0x1c46503: no such name`; cause not isolated.  After it: exceptions must really be delivered (`mach_ipc.c` accepts the calls and does nothing), or Wasm fault handling and signal traps stay off |
| 4 | JIT memory (`mmap` RWX, `mprotect`) | **works** | Baseline/DFG/FTL ran.  x86_64 has no `pthread_jit_write_protect` |
| 5 | XPC bundles of WebKit on disk | **missing** | `WebKit.framework/Versions/A/XPCServices/com.apple.WebKit.{WebContent,Networking,GPU}.xpc` are not in the cache; `macdeps` must bring them, and `Resources` of WebKit and WebCore (sandbox profiles, strings, media controls).  The lab VM's `WebKit.framework` has only `Frameworks/` |
| 6 | launchd: XPC services inside a framework, started on demand, **many instances** | **partial** | look-up by bundle id and the `XPCService` dictionary exist (`d` c943b7c, Quick Look).  WebKit's `Info.plist` says `_MultipleInstances`; our `launchd` runs one instance per job label.  Also used: `xpc_connection_set_oneshot_instance`, `xpc_connection_set_bootstrap`, `xpc_copy_bootstrap`, endpoints |
| 7 | font registry (`com.apple.fonts`) | to check on the full stack | `lsd-stub` answers the name; whether that is enough for `XTCopyPropertiesForAllFontsWithOptions` is unknown |
| 8 | sandbox | accepts everything | `__mac_syscall("Sandbox")` succeeds.  WebKit compiles `.sb` profiles and passes sandbox **extensions** between processes; whether empty or fake tokens pass its asserts is unknown |
| 9 | entitlements (`csops`, `SecTask*`, audit tokens) | partial | the processes check each other (`com.apple.private.webkit.*`, `com.apple.QuartzCore.webkit-limited-types`, `...jit-write-allowlist`, `com.apple.runningboard.assertions.webkit`); `Source/WebKit/Scripts/process-entitlements.sh` is the list.  Apple's binaries carry their signatures |
| 10 | remote layers: `CAContext` in WebContent/GPU, `CALayerHost` in the UI process, fences | partial | `ca_scene.c` draws a `CALayerHost` (status items) and `carender-stub` has fences.  Not tried with WebKit |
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
