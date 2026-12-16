# Roadmap: running without the owner's Mac (written 2026-11-20)

Inventory of what comes from the disk, coverage numbers and order of work: [NO-MAC-INVENTORY.md](NO-MAC-INVENTORY.md) (2026-12-15).

**Goal:** the image must not need any file taken from a Mac.  The Mac stays only as the *oracle* for tests (compare our behaviour with Apple's, wire and ABI), never as a build or runtime dependency.  Same rule as always: do what Apple does (same protocols, ABI, file formats), no own protocol as a shortcut, no Apple file in any repository, no GPL/LGPL code copied.

## What comes from the Mac today (the `MACCACHE` disk, made by `macdeps`; mounted by `iso/overlay/etc-rc.d-wsbsd_macdeps`)
| file | used for | replaced by |
|---|---|---|
| `dyld` (thin x86_64 slice of `/usr/lib/dyld`) | runs every Mach-O program (the kernel module `darwinator` hands the file to it) | step 2 |
| dyld shared cache (`Preboot/Cryptexes/OS/System/Library/dyld/`) | all the libraries and frameworks of the Mach-O programs | step 3 (a cache is only an optimisation, step 5) |
| `cfprefsd` | preferences (CFPreferences / NSUserDefaults of every Mach-O program; without it each read waits) | step 1: done, `d/darwin/cfprefsd` (2026-11-28) |
| `Fonts/` (SF, Helvetica, LastResort ...) and SF Symbols data | text and symbols of the Mac programs | step 4 |

## Steps, in order
1. **`cfprefsd` of our own** (small, high value).  A daemon in `d` that speaks the same XPC protocol as Apple's (`com.apple.cfprefsd.daemon` / `.agent`), the same plist files under `~/Library/Preferences` (and `ByHost`), the same change notifications.  Measure Apple's with the Mac VM (message ids, keys, replies), check both ways: Apple's clients against ours, ours against Apple's tools (`defaults`).  Test: Control Center's layout files, `defaults read/write`.
2. **dyld built from source.**  `dyld/upstream/dyld` (dyld-1378, APSL 2.0) built with `clang` + `ld64.lld` for a Mach-O target.  It needs no shared cache here (`dyld/docs/OWN-CACHE.md` section 1: the "no cache" halts are only in the pid 1 ignition path; `kern.darwinator.use_cache=0`).  Then `/usr/lib/dyld` is ours.
3. **The libraries, one by one, on disk, `use_cache=0`.**  libSystem, libdispatch, libobjc, libc++/libc++abi, libxpc, CoreFoundation, Foundation, CoreGraphics, CoreText, ImageIO, Security, SystemConfiguration, CFNetwork, CoreServices, LaunchServices, IconServices, CoreUI, QuartzCore, HIToolbox, AppKit ... (the layers of `DEPENDENCIES.md`).  `/open` already builds AppKit, Cocoa and stand-ins from the open sources (`dyld/tools/sdk/build-open-sdk.sh`).  Method: put our dylib first in the search path, run the program, compare with the Mac (differential tests in `tests`); goal for the first milestone: Dock, Finder and Control Center run on our libraries only.
4. **Fonts and symbols.**  Apple's fonts and SF Symbols cannot be redistributed.  Needed: free substitutes (e.g. Inter or similar for text, an open icon set mapped to the SF Symbol names for the glyphs) with the same metrics where possible.  **Open decision for the owner:** "exactly like Apple" and the licence collide here.
5. **A dyld shared cache of our own** (last; optimisation for start time and memory).  Either port Apple's `cache_builder` (needs xnu external headers, a replacement for `mach_vm.h`, hash functions) or write a minimal writer from `dyld_cache_format.h`.

CoreAudio / AudioToolbox / AVFoundation (own implementations, wire-compatible `coreaudiod` in `d`) are part of step 3 and are planned in `CoreAudio/README.md`.

## Step 1 done (2026-11-28)
`d/darwin/cfprefsd` is our cfprefsd: both roles (`com.apple.cfprefsd.agent` per user, `com.apple.cfprefsd.daemon` for the system), the operations of Apple's (read/write, multi-message, observe, flush, path, user deleted, synchronize), the shared memory counters with Apple's slot formula, change notifications, deferred atomic writes of the Mac's plist files.  The protocol comes from decompiling CoreFoundation-5026.6.7.5 and recording the Mac's traffic (`research/docs/CFPREFSD-WIRE.md`).  Checked both ways on the Mac VM in Apple's test mode (Apple's CoreFoundation, Foundation and `defaults` against ours: the same messages, slots and files as against Apple's) and on the FreeBSD lab VM (the Mac's CoreFoundation from the dyld cache against ours, started on demand by our launchd).  The image now starts ours (`iso/overlay/etc-rc.d-wsbsd_macstack`); the Mac's copy on the cache disk is only a fallback.  Apple's agent was also replaced inside a real macOS session (GPU VM, SIP off): Finder, Dock, Calculator, TextEdit and `defaults` run on ours.  `PlistDiff`/`PlistFD` are sent like Apple's.  Open: cloud sources, the quarantine xattr on macOS.

## M1 done (2026-12-15): first Mach-O pixels with no Apple byte

![a window drawn by a Mach-O program with no Apple file](img/nomac-m1-window.png)

`pearwindow` (WindowServer `demo/`), a C program linked to our `libSystem.B.dylib` and `libwsclient.dylib`, draws a window in our WindowServer on the FreeBSD lab VM, under darwinator, with `kern.darwinator.use_cache=0`.  Branches `feat/no-mac-m1` of `libsystem`, `WindowServer`, `docs` (not merged).

### How it was run, and the proof
The program ran in a `chroot` that holds exactly these files, all written by the build (nothing copied from a Mac): `/usr/lib/dyld` (dyld-1378, built by `dyld/tools/sdk/build-dyld.sh`), `/usr/lib/libSystem.B.dylib`, `/usr/lib/system/libdyld.dylib`, `/usr/local/lib/libwsclient.dylib`, `/usr/local/bin/pearwindow`; plus `devfs` and the server's socket.  `ktrace` of the run: after the `chroot`, dyld looked for `/System/Library/dyld/dyld_shared_cache_x86_64(h)` (the chroot has no `/System`); the files it found and mapped are the ones above (other lookups: the socket, `/var/run/syslog`, paths that do not exist there).  `procstat -v` of the running program: the named mappings are these files.  The lab VM has no MACCACHE disk mounted.  The WindowServer is our FreeBSD ELF program outside the chroot.
Reproduce (FreeBSD, root, darwinator loaded):

```sh
sh libsystem/tools/build.sh dyld /root/oss /root/m1root          # fetches Apple's open sources into /root/oss
sh WindowServer/demo/build-macho.sh /root/m1root /root/oss SkyLight
sh WindowServer/demo/m1.sh /root/m1root /root/m1out               # window, screenshot, list of paths
sh libsystem/test/run.sh /root/oss /root/m1root                   # 14 checks of libSystem
```

`libsystem/test/run.sh` on that build: printf/snprintf (also doubles), strtod, argv, setenv/getenv, malloc/realloc/free, qsort, stdio files, errno, time, pthread create/join/mutex, fork/waitpid, dlopen/dlsym: 14 of 14 pass.

### What was needed
* **dyld needs two libraries, not one**: `libSystem.B.dylib` (by install name) and `/usr/lib/system/libdyld.dylib` with the sections `__TPRO_CONST,__dyld_apis` and `__DATA_CONST,__helper`.  libdyld is the open `dyld/libdyld` plus `lsl/`, `mach_o/`, `common/`.  No change to dyld itself and none to darwinator or WindowServer's server.
* `libSystem.B.dylib` is **one image** for now (Apple's is an umbrella over `/usr/lib/system/libsystem_*`): libsyscall (xnu), libplatform, libpthread, Libc, libmalloc, the Blocks runtime (`src/libclosure`), our `src/libsystem/init.c` in the order of Apple's `Libsystem/init.c` (libkernel, libplatform, pthread, Libc, malloc, dyld).  Exports are **on demand**: what `src/libsystem/exports.txt` and libdyld ask for, with what that pulls in (1,670 symbols), not the whole API.
* Two changes of behaviour made at build time (copies, the sources stay pristine): libpthread's `_pthread_set_self(NULL)` returns (libsyscall's `mach_init` calls it before `__pthread_init`; only the dyld variant of the function accepts it), and its private `memset`/`bzero`/`memcpy` are renamed (one image with libplatform).  atfork handlers must be given to Libc or `fork` jumps to 0.
* Headers the open sources do not have, written by us (`src/libsystem/include`): `os/log.h`, `os/feature_private.h`, `vproc_priv.h`, `AppleFeatures.h`, `uuid/uuid_types.h`, `fenv.h`, `pthread_workqueue.h`, `_liblibc/_asan_runtime.h`; `magmallocProvider.h` is generated as empty probes.
* The programs are compiled against the header tree of `dyld/tools/sdk` with `-DXNU_PLATFORM_MacOSX` (without it every call gets a wrong `$UNIX2003` suffix).

### What is stubbed or missing
| thing | state |
|---|---|
| `arc4random*` | ours over `getentropy` (Libc's `arc4random.c` does not compile yet) |
| `os_assert`/`os_crash`, `os_log`, CrashReporter annotations | trap or nothing |
| `mach_vm_reclaim*` | `KERN_NOT_SUPPORTED` (libmalloc) |
| nano zone v2, vouchers, posix_spawn QoS clamp, introspection of other processes | no-ops |
| `__chk_init`, `explicit_bzero`, `ffs`, `flsl`, `__fpclassify*` | small versions of ours |
| `fma` | through x87 extended: not always the correctly rounded result (Libm is not built) |
| `mach_error_string` table | empty (`mach/error_codes.c` needs IOKit headers) |
| SHA digests, `cc_clear` | dyld's `src/digest.c` over FreeBSD's SHA |
| files that do not compile and are left out | Libc 17 (System V IPC control, utmpx/login, some locale and daemon files), libsyscall 2 (`mach_make_memory_entry`, one more) |
| not started in `libSystem_initializer` | libdispatch, libxpc, libtrace, libdarwin, `__malloc_late_init` |
| not tried | locales other than "C", signals, `posix_spawn`, threads beyond create/join/mutex, arm64, the image build |

CI (2026-12-15): `libsystem` "libSystem as Mach-O" builds from a clean runner and passes the 14 checks (6.5 minutes); `WindowServer` "first Mach-O window (no Mac disk)" builds everything and draws the window (about 9 minutes).

### Measured pace (wall clock, one agent, 2026-12-15, local time)
| step | from-to | minutes |
|---|---|---|
| reading docs, code and the VM state | 00:29-00:31 | 2 |
| demo program, client build script, first libSystem build script and `init.c` | 00:31-00:34 | 3 |
| dyld from source (in parallel, machine time) | 00:28-00:36 | (8) |
| libSystem: compile and link until no undefined symbol (about 20 rebuilds) | 00:34-01:06 | 32 |
| run: one crash (`_pthread_set_self(NULL)`), then the window | 01:06-01:09 | 3 |
| screenshot and file-access proof | 01:09-01:10 | 1 |
| libSystem tests, atfork fix | 01:10-01:15 | 5 |
| **M1 window** | 00:29-01:09 | **40 minutes** |

The inventory estimated "weeks" for M1.  The pace does not carry over linearly: M1 reused dyld's source build (done earlier, 2026-11-24 to 12-01) and the header tree, needed one thread of one program, and no behaviour had to be compared with the Mac.

### Next: M2 (libxpc, libdispatch, libc++, the C daemons under launchd)
Measured: the six daemons of `d/darwin` that have a `build.sh` and no framework of their own to build first (distnoted, opendirectoryd, runningboardd, tccd, lsd-stub, cfprefsd) and two stubs import **131 distinct names that our M1 libraries do not even compile** (73 of them `xpc_*`; then CoreFoundation for cfprefsd, libdispatch, sqlite3, `getpwnam`/`getpwuid`/`getgrouplist`, `bootstrap_check_in`, `notify_*`, quarantine `__qtn_*`).  `svc-stub` misses one name, `carender-stub` two.  notifyd, wsbridge, hid-stub and launchd were not measured (built another way).
1. **Split `libSystem`** into Apple's umbrella layout (`/usr/lib/system/libsystem_{kernel,platform,pthread,c,malloc,...}`) with the full export lists of each, checked against the export tries of Apple's libraries (names only, read on the Mac). On-demand exports do not serve other people's programs.
2. **libdispatch** (Apple's source, with the kqueue workloops darwinator already runs) and `__pthread_init` with workqueues; call `libdispatch_init` and the dyld/atfork hooks.
3. **libxpc**: written (`libxpc`, our own: 197 of the 800 names Apple's exports, 87 of the 87 our programs import; first plan said "to be written", state of 2026-11-20).  Mach messaging and the bootstrap port go through it: the biggest item of M2.
4. `libsystem_info` (getpwuid: needs opendirectoryd or files), `posix_spawn`, `libsystem_notify`, asl/trace; `libc++`/`libc++abi` from LLVM.
5. Daemons that link only libSystem today (notifyd, wsbridge, distnoted, opendirectoryd, runningboardd, tccd, the `-stub` ones) built against these libraries and started by our launchd in the same kind of root.
6. A whole root for the boot test: a lab boot with **no MACCACHE disk** (M0/M1 in the image needs `iso` to install these files and the rc script to leave `use_cache` at 0 when there is no cache disk).

## libSystem split layout and the first libraries that replace Apple's on a Mac (2026-12-15, `libsystem`, branch `feat/no-mac-m1`)
* **Split layout** (step 1 of M2 below): `libSystem.B.dylib` re-exports `libsystem_{kernel,platform,pthread,malloc,c,blocks,info}` and `libdyld` under `/usr/lib/system`; 34 checks under darwinator.  Exports of macOS 26.7.2 covered by name: kernel 1326/1581, platform 181/192, pthread 200/209, malloc 118/118, c 1196/1360, blocks 19/19, info 249/431 (Libinfo answering from `/etc`; no XPC modules).  `libsystem_m` is not built.  Apple's per-file compiler flags are read from its `.xcodeproj` files at build time.
* **Replaces Apple's on macOS** (GitHub macOS runners and the Mac VM with macOS 26.7.2; same binary with Apple's and with ours, `DYLD_LIBRARY_PATH`, `dladdr` proves which was loaded): `libiconv.2` + `libcharset.1` + 25 i18n modules (989 identical lines on macOS 26; macOS 15's library differs in UTF-7 and `//TRANSLIT`), `libresolv.9` (155/155 exports, 389 identical lines on macOS 15 and 26), `libsystem_blocks` (19/19, the Blocks test on macOS 15 and 26).  These are shared-cache dylibs on the Mac: nothing under `/System` is modified; the override is per process.
* Found: Apple's `locale_charset()` answers "UTF-8" in every locale unless `CHARSETALIASDIR` is set (disassembly of libcharset.1, confirmed by the differential test).
* Gap in darwinator found by the tests: `clock_get_time()` on the clock service fails, so `sleep()` and `nanosleep()` with a remainder fail.

## M2 first result: launchd, notifyd and distnoted on our own libraries, no Apple file (2026-12-16, `d` branch `feat/no-mac-m2`)
* **What runs** (CI `no-Mac M2`, run 49783053407, green): FreeBSD 14.5 with `darwinator` loaded, `kern.darwinator.use_cache=0`, binmisc handlers off.  `chroot` into a root of 33 files, **all built from source in the same job**: dyld, libSystem.B + split `libsystem_*` (kernel, platform, pthread, malloc, c, blocks, info, notify, collections, ...), libdispatch, libxpc, libobjc, libc++/libc++abi/libunwind, compiler-rt, then our launchd, notifyd, distnoted and two clients.  `m2.sh` fails if `/System` exists in the root, and `assemble.sh` fails if any Mach-O imports a symbol that no dylib of the root exports (none).
* **What was proved**: launchd answers its bootstrap port; `dntest` (a libxpc-only client) registers with distnoted, which launchd starts **on demand** at the first look-up, posts a notification and gets the delivery, and none after unregister (ALL PASSED); `notifytest` runs the real Libnotify (`libsystem_notify`) against notifyd and its shared page (11 checks).  Files opened by the run (ktrace `NAMI`) and the mapped images (`procstat -v`) are in the job's `m2out`.
* **Timings** (GitHub runner, QEMU/KVM FreeBSD 14.5 with 4 CPUs, cold): the whole build of 10 libraries and the daemons 182 s (sources of libsystem etc. already fetched by the same job); launchd up (first look-up answered) 5 ms; dntest including the on-demand start of distnoted 1,037 ms; one notification, first message to delivery, 21 ms; notifytest 101 ms.
* **Compared with Apple's** (same `dntest` binary, macOS 15 and 26 runners, Apple's distnoted against ours): output IDENTICAL except the TIME line (Apple's 1 ms, ours 24 and 15 ms: ours starts the daemon from cold on the first message).
* **How much is real**: libsystem exports by name as in the section above; libxpc 197 of 800 names (the ones the daemons import: 87 of 87); libdispatch is Apple's own source built for darwinator.  **Not done**: cfprefsd (needs CoreFoundation, which is not ours yet), the other six daemons (opendirectoryd, runningboardd, tccd, lsd-stub, wsbridge, hid-stub: need `getpwnam`/XPC modules of Libinfo, sqlite3), a boot of the image with no MACCACHE disk, a Mac-VM run of the same libraries in place of Apple's (only libiconv, libresolv and libsystem_blocks are tried there).
* **Fixed on the way**: the workflow's second LLVM clone failed because `dyld/tools/sdk/build-dyld.sh` already makes `$W/llvm-libcxx`; it now reuses it and widens the sparse set.
* **Next**: the six remaining C daemons in the same root (add to `assemble.sh`/`m2.sh`), then CoreFoundation of ours (M3) for cfprefsd, then a lab boot with no cache disk.

## M2 round 2: opendirectoryd and runningboardd in the same root (2026-12-16, `d` run 49788522317 green)
* **Added to the no-Apple-file root** (now 5 daemons of about 10 C ones: launchd, notifyd, distnoted, opendirectoryd, runningboardd): both are started by our launchd from their job plists at the first look-up.  `odtest` (new, `d/darwin/opendirectoryd/test/odtest.c`, libxpc only) sends the requests Libinfo sends (getpwuid, getpwnam found and not found, getgrgid, an unknown rpc) through `xpc_pipe_create` / `xpc_pipe_routine`.  `m2.sh` checks the replies (root, uid 0, gid 0, group wheel, error 2 for an unknown user, rc 5 = EIO for the call that is not served).
* **Same client against Apple's and ours** (macOS 15 and 26 runners, `opendirectoryd/test/mac.sh`: Apple's service vs our daemon as a system job with other names): output IDENTICAL except TIME (Apple 3-4 ms, ours 19 ms).
* **Two libxpc differences found and fixed** (they were why the first runs failed with rc 32 = EPIPE): (1) a message that arrives at a listener without a handshake (an xpc pipe request) now gets an implicit peer connection that the listener's handler receives, as Apple's libxpc does; before, it was dropped; (2) `xpc_pipe_routine` returns EIO (5), not EPIPE, when the daemon drops the request (send-once notification), as Apple does.
* **Timings** (GitHub runner): odtest including the on-demand start of opendirectoryd 96 ms; launchd up 10 ms; dntest 1,044 ms (unchanged: the cold start of distnoted); notifytest 110 ms; whole build 239 s.
* **runningboardd**: only started on demand and looked up (`lookuptest com.apple.runningboard` = kr 0, process present); no wire client against it yet, so this is a start proof, not a behaviour proof.
* **Not done**: tccd (needs sqlite3), lsd-stub (needs the `__qtn_*` quarantine calls), wsbridge, hid-stub; getpwnam through our own libsystem_info over XPC (Libinfo of ours answers from `/etc`, not from opendirectoryd); cfprefsd (CoreFoundation, M3); a boot of the image with no cache disk; our libraries in place of Apple's on the Mac VM.

## M2 round 3: a libxpc-only wire client for runningboardd (2026-12-16, `d` run 49793891532 green)
* **rbtest** (`d/darwin/runningboardd/test/rbtest.c`, libxpc only, no RunningBoardServices) sends what RBSConnection sends over a connection to `com.apple.runningboard`: handshakeWithRequest:, saveEndowment:withError:, a `void_` selector, lookupHandleForPredicate:error: (nested RBSProcessPredicate) and an unknown selector. In the no-Apple root (`m2.sh`) ours answers: RBSHandshakeResponse with an RBSProcessHandle that names the caller's pid, saveEndowment bool 1, handle of own pid, error reply for the unknown selector (rbtest 9-19 ms). runningboardd is now a behaviour proof for these 5 selectors, not only a start proof.
* **Same client against Apple's runningboardd** (macOS 15 and 26 runners, `runningboardd/test/mac.sh`, our daemon as a system job with another service name; the client is not entitled): Apple answers every selector with an error archive and `__RBSXPCError__` {bsx_index}. Handshake and saveEndowment without an argument: RBSServiceErrorDomain 3 with underlying RBSXPCCodingErrorDomain 1 ("nil argument when nonnil expected", method-name, argument-index 0); lookup: refused (entitlement); unknown selector: RBSServiceErrorDomain **501**, "The server has no implementation for this message".
* **Difference found and fixed**: for an unknown selector ours cancelled the connection (client saw "Connection interrupted"); Apple answers the 501 error. Ours now sends the same keyed archive (generated with plistlib from Apple's decoded structure); the line is IDENTICAL against Apple's for that selector.
* **Differences left, on purpose**: ours handshakes and answers saveEndowment/lookup for a client without the entitlements and without a request argument (every client of pearOS is served; Apple refuses an unentitled client and a nil argument). Handshake with a nil argument could get Apple's code-3 archive; not done (no real client sends it).
* Daemons with a wire client and a differential or a recorded Apple answer: opendirectoryd (identical), distnoted (identical), runningboardd (unknown selector identical, rest recorded). Still not done: tccd, lsd-stub, wsbridge, hid-stub, cfprefsd (M3), libinfo through opendirectoryd, the 1 s distnoted cold start (not examined this round), putting ours in place on the Mac VM (not done: reims VM and the lock were not needed for this step).

## M2 round 4: tccd in the no-Apple root, with a libxpc-only client (2026-12-16, `d` run 49798191722 green)
* **tcctest** (`d/darwin/tccd/test/tcctest.c`, libxpc only, no TCC.framework) sends the dictionaries libTCC sends (`function` TCCAccessRequest, `service`, `preflight`, `TCCD_MSG_ID`; research/docs/TCC-WIRE.md section 2) to `com.apple.tccd.system` and prints the reply fields with their wire types (i = int64, u = uint64). Eleven cases: five unknown/denied preflights, a request, three invalid-service forms, an unknown function and a missing function.
* **In the no-Apple root** (m2.sh, 48 files, none Apple's): our launchd starts tccd at the first look-up and tcctest passes: ListenEvent/Accessibility/ScreenCapture preflight = `preflight_unknown` auth_value 1 auth_reason 5, DeveloperTool and SystemPolicyAllFiles = denied by service policy (0/5), invalid names = auth_error_code 2, unknown or missing function = empty dictionary. 13 ms including the on-demand start of tccd. libsqlite3 is absent from the root: tccd links it weakly and answers from the entitlement and service-policy rules; so **TCC.db rows are not read in the no-Apple root** (needs our own sqlite3, a later step). assemble.sh now reports weak imports as notes, not as missing symbols.
* **Same client against Apple's tccd** (`tccd/test/mac.sh`, macOS 15 and 26 runners, our daemon as a system job under another name; printed, a difference is a finding). Identical on this machine for DeveloperTool, SystemPolicyAllFiles, unknown and missing function. Different by machine state: the runner's TCC.db has rows that allow ListenEvent, Accessibility, ScreenCapture, PostEvent (Apple: result 1, auth_value 2, reason 4); ours has no rows, so it answers unknown or denied. Different in the wire: for an invalid service (and a missing service) Apple's reply to this unsigned root client has 7 keys: it also sends `auth_version` 0 and `prompt_type` 0, and the error string is "Error in evaluateUserIndependentEntitlementsForAccessByAttributionChain for: ..." (same code 2); ours sends 5 keys and "Invalid Service Name: ...". The 2026-11 capture (ssh session, signed responsible process) had the second shape, so the shape depends on the client's attribution chain; not changed, to be examined with a signed client.
* Daemons with a wire client: opendirectoryd (identical to Apple), distnoted (identical), runningboardd (unknown selector identical, rest recorded), tccd (shapes recorded, 4 of 11 cases identical on the runner, rest machine state or the finding above). 6 of about 10 C daemons now run under our own libraries. Not done: lsd-stub (needs the `__qtn_*` calls), wsbridge, hid-stub, cfprefsd (M3), libinfo through opendirectoryd, our sqlite3, the 1 s distnoted cold start, putting ours in place on the Mac VM.

## M2 round 5: lsd-stub in the no-Apple root; the "1 s cold start of distnoted" explained (2026-12-16, `d` run 49874167714 green)
* **The 1,037 ms of dntest is not a slow cold start.** `dntest` ends with a deliberate 1 s quiet wait (`dispatch_after` 1,000,000,000 ns) that proves no delivery after unregister. Subtract it: first message to delivery (which includes launchd starting distnoted) is 15-24 ms (the TIME line), and the whole dntest is about 1,040 ms in this run because 1,000 ms of it is the wait. Nothing to speed up; the number is only misleading and is now read as "1,000 ms wait + 42 ms".
* **lsd-stub** (the stand-in for `com.apple.coreservices.launchservicesd`, freestanding Mach-O) is the 7th daemon in the root (52 files, none Apple's), started on demand by our launchd from `lsd-stub/launchd/com.apple.coreservices.launchservicesd.plist`. `lsdtest` (new, `lsd-stub/test/lsdtest.c`, libxpc only) sends commands 100 (check-in: success, serverversion echoed as uint64), 110 (info page as an xpc shmem) and 505 (unknown application: success false); all pass, 16 ms including the on-demand start. The qtn_* calls were not needed: libquarantine of ours is already in the root and the stub does not use them.
* **Honest limits**: the answers are the ones recorded from the Mac's launchservicesd (research/docs/LAUNCHSERVICES-WIRE.md), not a run of the same client against Apple's daemon in this round (no differential job for lsd). The real LaunchServices daemon (`LaunchServices/launchservicesd`) is not in the root: it needs CoreFoundation of ours (M3).
* **Counts**: 7 of about 10 C daemons run under our own libraries with a wire client (launchd, notifyd, distnoted, opendirectoryd, runningboardd, tccd, lsd-stub). Whole build in CI 260 s; launchd up 10 ms; notifytest 111 ms; odtest 106 ms; rbtest 20 ms; tcctest 18 ms; lsdtest 16 ms.
* **Not done**: wsbridge, hid-stub, cfprefsd (M3), libinfo through opendirectoryd, our own sqlite3, a lsd differential, a boot of the image with no cache disk, and putting our libraries in place of Apple's on the Mac VM (reims; needs the lock and 10 GB free; not run this round).

## M2 round 6 (2026-12-16): wsbridge and hid-stub in the no-Apple root
* **hid-stub** (IOKit repo, branch `feat/no-mac-m2`: `hid-stub/launchd/com.apple.iohideventsystem.plist`, `hid-stub/test/hidtest.c`) is the 8th daemon, **wsbridge** (d `darwin/wsbridge/launchd/com.apple.windowserver.active.plist`, `darwin/wsbridge/test/wstest.c`) the 9th. Both are freestanding Mach-O programs started on demand by our launchd (`assemble.sh` takes a fifth argument, the IOKit checkout; `m2.sh` lists the two jobs; the CI workflow builds hid-stub and checks IOKit out). Nothing of Apple's is in the root (60 files).
* **hidtest** (Mach calls of libSystem only): the open (70000, reply port) gets a complex reply id 70100 with one port descriptor (disposition 17, a send right); routine 70001 gets a plain reply id 70101, size 36, code 0. This is the shape that IOKit's `io_hideventsystem_open` expects (recorded in `IOKit/hid-stub/README.md`). 12 ms including the on-demand start.
* **wstest** plays SkyLight's client and, in a forked child, a stand-in for WindowServer on `/tmp/WindowServer.sock` (SOCK_SEQPACKET, the wsbsd wire). Checks: (1) no WindowServer on the socket: wsbridge answers the MIG error (id 29100, size 36, code -303); (2) with the stand-in: 29000 and 29010 are forwarded and the stand-in's answer comes back unchanged (version 0x1234); (3) the hello that wsbridge sends first carries the pid of the client (otherwise the stand-in answers 0xbad). 13 ms including the on-demand start.
* **Honest limits**: wstest proves that the bridge carries the bytes both ways and fails the way it should; it does NOT show what the real WindowServer answers (the stand-in's answer is invented) and no Apple comparison was run (nothing to run it against: SkyLight's server side is WindowServer, not a daemon of the Mac we could drive with a Mach-only client). hid-stub is a stub (everything but the open gets a plain success); only the shape of the answers is checked. wsbridge here forwards only the plain requests (complex requests with ports and out-of-line memory are in the code but not exercised by wstest).
* **Run** (build VM, libs of `/root/nm2/root` with a fresh libxpc): `m2.sh` OK, 60 files in the root, 9 jobs/daemons, launchd up 8 ms, odtest 96 ms, rbtest 10 ms, tcctest 13 ms, lsdtest 13 ms, hidtest 12 ms, wstest 13 ms (dntest still ends with its 1,000 ms quiet wait).
* **Counts**: 9 of about 10 C daemons now run under our own libraries with a client of their own (launchd, notifyd, distnoted, opendirectoryd, runningboardd, tccd, lsd-stub, hid-stub, wsbridge); identical to Apple's with the same client: distnoted and opendirectoryd only. cfprefsd (CoreFoundation, M3) is the one left.
* **Not done**: cfprefsd (M3), libinfo through opendirectoryd, our own sqlite3, an lsd differential, a boot of the image with no cache disk, ours in place of Apple's on the Mac VM (reims; lock and 10 GB free needed; not run).

## Done / not done (2026-11-20)
* Done: the Mac side starts from the cache disk in the image (macdeps rc script), Control Center of ours runs on it.
* Not started: steps 1, 2, 4, 5.  Step 3: only `/open` (AppKit, Cocoa, stand-ins) and the open sources in `upstream/` of the runtime repositories.  (State of 2026-11-20; steps 1 and 2 are done since, and M1 above.)

## How a new session continues
Start with step 1 (cfprefsd) and step 2 (dyld); record every measurement of Apple's behaviour next to the code; update this file and `pearos-skill/skills/pearos/STATE.md` at each milestone.
