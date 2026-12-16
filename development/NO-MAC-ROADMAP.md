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
3. **libxpc**: to be written (Apple's is closed; `libxpc` repository has stubs; PureDarwin-XPC defines 62 of the 91 names our programs import).  Mach messaging and the bootstrap port go through it: the biggest item of M2.
4. `libsystem_info` (getpwuid: needs opendirectoryd or files), `posix_spawn`, `libsystem_notify`, asl/trace; `libc++`/`libc++abi` from LLVM.
5. Daemons that link only libSystem today (notifyd, wsbridge, distnoted, opendirectoryd, runningboardd, tccd, the `-stub` ones) built against these libraries and started by our launchd in the same kind of root.
6. A whole root for the boot test: a lab boot with **no MACCACHE disk** (M0/M1 in the image needs `iso` to install these files and the rc script to leave `use_cache` at 0 when there is no cache disk).

## libSystem split layout and the first libraries that replace Apple's on a Mac (2026-12-15, `libsystem`, branch `feat/no-mac-m1`)
* **Split layout** (step 1 of M2 below): `libSystem.B.dylib` re-exports `libsystem_{kernel,platform,pthread,malloc,c,blocks,info}` and `libdyld` under `/usr/lib/system`; 34 checks under darwinator.  Exports of macOS 26.7.2 covered by name: kernel 1326/1581, platform 181/192, pthread 200/209, malloc 118/118, c 1196/1360, blocks 19/19, info 249/431 (Libinfo answering from `/etc`; no XPC modules).  `libsystem_m` is not built.  Apple's per-file compiler flags are read from its `.xcodeproj` files at build time.
* **Replaces Apple's on macOS** (GitHub macOS runners and the Mac VM with macOS 26.7.2; same binary with Apple's and with ours, `DYLD_LIBRARY_PATH`, `dladdr` proves which was loaded): `libiconv.2` + `libcharset.1` + 25 i18n modules (989 identical lines on macOS 26; macOS 15's library differs in UTF-7 and `//TRANSLIT`), `libresolv.9` (155/155 exports, 389 identical lines on macOS 15 and 26), `libsystem_blocks` (19/19, the Blocks test on macOS 15 and 26).  These are shared-cache dylibs on the Mac: nothing under `/System` is modified; the override is per process.
* Found: Apple's `locale_charset()` answers "UTF-8" in every locale unless `CHARSETALIASDIR` is set (disassembly of libcharset.1, confirmed by the differential test).
* Gap in darwinator found by the tests: `clock_get_time()` on the clock service fails, so `sleep()` and `nanosleep()` with a remainder fail.  **Closed (2026-12-16):** darwinator main already answers it (`mach_ipc.c`, MIG 1000 on the clock port); the failure was an old module on the lab VM (Nov 18).  With the current module `sleep(1)` and `nanosleep()` pass in `libsystem/test` (41 checks, 0 failed).

## libSystem round 2: libsystem_m, libsystem_info with XPC modules, three more replacements on a Mac (2026-12-16, `libsystem`, branch `feat/no-mac-m1`)
Fractions are measured, not hoped: exports are checked by name against the export tries of macOS 26.7.2 (`libsystem/exports/*.exp`); behaviour by running one program against Apple's library and ours.
* **libsystem_m (new)**: Apple's open Libm (x86_64, `Source/Intel`, 123 objects, built by `tools/build-m.sh`) plus our own `src/libm` for what the open source lacks (`extra.c`: the out-of-line `<math.h>` macros, `sinpi`/`cospi`/`tanpi`, `exp10`, `_Float16` forms; `simd.c`: the 234 `_simd_*` lane functions, written as a loop over the scalar function, built three times for SSE, AVX and AVX-512 register widths; `matrix.c`: `matrix_identity_*` and `__invert_*`).  **828 of 846 exports (97.9 %)**; the 18 missing are the `_simd_orient/incircle/insphere` predicates, whose semantics are not documented (to be read from Apple's binary).  Not bit-for-bit Apple's: the vector functions and `sinpi` family are ours (lane loops), and Apple's shipped `tgamma` differs from the open source by up to 60 ulp (lgamma 4 ulp).
* **Differential test on macOS 15 and 26** (`src/libm/mac.sh`, `test/libm_test.c`, `test/ulpdiff.py`; the same program with Apple's `libsystem_m` and ours, `DYLD_LIBRARY_PATH`, `dladdr` proves which was loaded): 115 functions, 21,904 results; **21,206 (96.8 %) identical bit for bit**, every other result within 2 ulp except tgamma/lgamma above.  Scalar functions from Apple's source agree exactly except the last-place cases of hypot (83), sin/cos/tan, pow, cbrt; the vector and `__sinpi` family are within 2 ulp.
* **libsystem_info**: all of Libinfo now builds: `lookup`, `gen`, `membership`, `rpc`, `nis`, `dns`, `util` subprojects.  The XPC modules (`ds_module`, `muser_module`, `darwin_directory`, `membership`, `configuration_profile`) need private headers that we do not have; they are written as small shims in `src/libsystem/include` (`xpc/private.h`, `opendirectory/odipc.h`, `bootstrap_priv.h`, `os/activity.h`) from the wire that was observed (pipe flags 0xa, keys `rpc_name`/`rpc_version`/`result`/`error`, port names, matching `d/darwin/opendirectoryd`).  On FreeBSD (no libxpc in the test root) 368 of 431 exports; with `PEAR_EXTERNAL="_xpc __xpc _bootstrap_ _os_ _dispatch_"` (a root that has libxpc and libdispatch) all XPC objects link and `libsystem_c` regains `psort*`.  **On macOS 15 and 26: our `libsystem_info` built from the same sources, 431 of 431 Apple exports, in place of Apple's, answers 31 lines identically to Apple's** (getpwnam/getpwuid/getgr*/getgrouplist, `mbr_uid_to_uuid`, `mbr_check_membership` through the real opendirectoryd, getaddrinfo/gethostbyname/getservbyname), which also proves the shim headers speak the real wire.  Left out: the mDNS module and `res_query` (need `libsystem_dnssd`/mDNSResponder, not ours yet), the yp XDR files that need rpcgen output on FreeBSD.
* **libsystem_c/kernel**: objects left out 17 -> 14 (default root) -> 5 (with libxpc): `posix1e` (ACL), `gmon` (`moncount`), `host_reboot`/`panic` fixed; still out: `arc4random.c` (needs corecrypto's generator: a stub answers from `getentropy`), `utmpx` (needs asl's private header), `filesec`/`*x_np` (need `mbr_*`, i.e. the XPC `libsystem_info`).  Exports: kernel 1332/1581, platform 181/192, pthread 200/209, malloc 118/118, c 1205/1360, blocks 19/19, info 368/431, m 828/846.
* **libmalloc on a Mac** (`src/libmalloc/mac.sh`): Apple's libmalloc sources (812.100.31) build as `libsystem_malloc.dylib` on macOS 15 and 26 with no object left out and 118 of 118 exports, **but dyld does not let `DYLD_LIBRARY_PATH` replace it** (`dladdr(malloc)` still says the cache image); so no differential result yet.  Round 3: `src/libmalloc/interpose.c` + mac.sh put ours in by interposing (DYLD_INSERT_LIBRARIES, our entry points aliased `pear_*`, the table in its own image); the dylib loads (18 aliases) but `dladdr(malloc)` still says Apple's image.  Found from runs 49814863254, 49818368450, 49819838536: (1) the table's replacee bound to OUR `_malloc` (our dylib exports the real names too), fixed by linking the table against a copy that exports only `pear_*` (the replacee is now `_malloc (from libSystem)`); (2) ld leaves the `__interpose` section type 0, fixed by setting S_INTERPOSING (0x0d) in the section header (otool shows `flags 0x0000000d`); even so dyld prints no interposing lines on macOS 15 and 26, cause open (a plain `DYLD_INTERPOSE` getpid probe is added to mac.sh to tell whether the runner interposes at all).  Fallback now in mac.sh: the test program is linked against ours (`mode: linked`), `dladdr(malloc)` then says our dylib; it segfaults in our first `malloc` (run 49833309783, macOS 26: `libpearmalloc.dylib`malloc+29`, `movq (%rax),%rdi` = the default-zone pointer, still zero): our `__malloc_init` is never called because Apple's libSystem initializer calls its own copy.  Next: call ours from a constructor in the shim (it takes the `apple[]` vector).  The probe (`getpid` through the documented `DYLD_INTERPOSE` form) dies with SIGILL on the runner, so whether dyld interposes there at all is still open.  Still `continue-on-error`, so there is no differential result yet.  The job is `continue-on-error`.
* Under darwinator (`test/run.sh`): 41 checks, 0 failed (new: `sleep`, `nanosleep`, libm exactness, `nearbyint` reading the comm page capability word, split layout of `libsystem_m`).
* Not done: replacing `libSystem.B.dylib` itself on a Mac (needs our dyld; Apple's dyld calls Apple's initializer), the 18 simd predicates, `libsystem_dnssd`, `libsystem_trace`/`os_log`, `libsystem_asl`, `corecrypto`.  CI: `.github/workflows/mac.yml` (iconv, resolv, closure, libm, libinfo, libmalloc on macOS 15 and 26), `macho.yml` (FreeBSD build and darwinator run).

## libSystem round 4: external libraries, select, more Mac replacements (2026-12-16, `libsystem`, branch `feat/no-mac-m3`, darwinator `feat/libsystem-clock`)
The branch is `feat/no-mac-m2` plus the unpushed round-2/3 branch `wf/libsystem` (libm, libinfo XPC modules, libmalloc mac.sh), merged; CI on `feat/no-mac-m3`.  Fractions are exports checked by name against macOS 26.7.2 and behaviour from running one program against Apple's and ours.
* **Objects left out: 20 -> 27 -> 5.**  `tools/split.py` with `PEAR_EXTERNAL=1` keeps the objects that need libdispatch, libxpc or libnotify and links each library with a *weak two-level reference* to them (stub `.tbd`, `LC_LOAD_WEAK_DYLIB`).  That brought back `psort`, `filesec`/`*x_np`, `acl_*`/`mbr_*`, the NIS client (`yp_*`; the NIS headers are what rpcgen makes of the YP protocol, taken from the build host's `/usr/include/rpcsvc`, not copied) and the directory-service modules of Libinfo.  Remaining: `arc4random.c` (corecrypto's `ccrng`; a stub answers from `getentropy`) and 4 `utmpx` objects (asl's object API, served by Apple's syslogd).  The dispatch/notify stand-ins in `stubs.c` are not built in that mode (they hid the real libdispatch under flat lookup: psort crashed until they were removed).  Default build is unchanged (no libxpc in the root means no call into it).
* **Measured**: libsystem_kernel 1338/1581 (+4: `_select`, `_pselect`, `_getaudit`, `_setaudit` from `wrappers/legacy`, which Apple exports beside the `$1050`/`$DARWIN_EXTSN` names), libsystem_c 1214 (1255 with externals) / 1360, libsystem_info 388 (427) / 431, libsystem_m 828 / 846 (18 `_simd_orient/incircle/insphere` predicates missing; Apple's code is closed, only a black-box probe exists).  The 243 kernel exports still missing are exclaves (40), nexus/channel/packet networking (about 150), `host_priv` MIG calls, `exc_server`, work-interval instances, zone/reclaim debugging.
* **darwinator bug found by the new test and fixed** (`feat/libsystem-clock`): `select`/`select_nocancel` passed Darwin's timeval (32-bit `tv_usec` plus 4 bytes of padding, not zero in a stack struct) straight to FreeBSD, so libsystem's legacy `select()` (which raises a short timeout to 10 ms in a local struct) failed with EINVAL.  Same class as the earlier setitimer fix.  After the fix the plain `_select` takes 10.7 ms for a 1 ms timeout, as Apple's legacy code does.
* **The `clock_get_time` item is closed**: darwinator main answers it; `sleep()` and a `nanosleep()` interrupted by SIGALRM (EINTR, remainder 1.8-2 s) pass in `test/run.sh`.
* **Under darwinator** `test/run.sh`: default root all checks pass; a full root (our libdispatch, libxpc, libobjc, libc++, libcompiler_rt, small libs, `libSystem.B` re-exporting them via `tools/umbrella.sh`) passes too, built with `PEAR_EXTERNAL=1`.  Notes for that root: libdispatch must be linked `-needed_library libobjc` (its autorelease pool calls bind at load), libunwind and libcompiler_rt must be in the root.  libxpc there implements 157 of 800 names (the others answer 0), libdispatch is the real source.
* **New libraries that replace Apple's on a Mac** (jobs in `mac.yml`; same program with Apple's and ours, `DYLD_LIBRARY_PATH`, `dladdr` shows which one loaded): `libcopyfile` (11/11), `libmacho` (121 exports), `libsystem_dnssd` (45/61 exports from mDNSResponder's client stub; the 16 missing are Apple-private additions that the open source lacks; the daemon answering is Apple's).  Results: see the CI runs of the branch.
* **Still not done**: `libSystem.B.dylib` itself on a Mac (Apple's dyld calls Apple's initializer), `libsystem_c`/`kernel` on a Mac (the sources need the Xcode projects' variants; not tried), `libsystem_malloc` on a Mac (dyld ignores `DYLD_LIBRARY_PATH` for it; the interposing mode passes), mDNS module and `res_query` (need `dnsinfo` from configd), `_simd_*` predicates, `exc_server`/`host_priv` MIG server and client sides, `libsystem_trace`/`os_log`, `corecrypto`, `libsystem_asl` beyond syslog.

## Done / not done (2026-11-20)
* Done: the Mac side starts from the cache disk in the image (macdeps rc script), Control Center of ours runs on it.
* Not started: steps 1, 2, 4, 5.  Step 3: only `/open` (AppKit, Cocoa, stand-ins) and the open sources in `upstream/` of the runtime repositories.  (State of 2026-11-20; steps 1 and 2 are done since, and M1 above.)

## How a new session continues
Start with step 1 (cfprefsd) and step 2 (dyld); record every measurement of Apple's behaviour next to the code; update this file and `pearos-skill/skills/pearos/STATE.md` at each milestone.
