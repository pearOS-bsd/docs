# libobjc.A.dylib as Mach-O (round 1 of stream libdispatch-objc4, 2026-12-16)

Repository `pearOS-bsd/libobjc`, branch `feat/objc4` (not merged).  Built on FreeBSD from objc4-951.1 (`tools/build.sh`), exports the same 409 names as Apple's libobjc 228 of macOS 26.7.2, no Apple binary used.  README of the repository has the build and the differences from Apple's.

## What was done this round
* **`faultLeaks` and `methodCacheLeaks` of Apple's objc4 suite** failed only with our library: `leaks(1)` reported one 32-byte block.  Cause found with `test/memtrace.c` (interposes malloc, remembers the backtrace of every live block) and `test/leak-count.m` on the Mac VM: it is libobjc's own `header_info`.  Apple's libobjc is in the shared cache and takes a preoptimised `header_info` from it; ours is loaded from disk, so `addHeader` calloc'd one.  A `header_info` is reachable from the one before it only through packed `next` bits in `header_info_rw`; a conservative scan cannot see them, so the block in the middle of the list looks leaked.  Fix: our own `header_info` is a static in `__DATA` (`src/runtime/objc-os.mm`).  Measured on macOS 26.7.2: before 1 leak / 188 nodes, after 0 leaks / 178 nodes (Apple's 179, 0 leaks).  CI: `methodCacheLeaks` passes with ours now; `faultLeaks` hit the 60 s per-test limit of the suite runner (`leaks(1)` needs 5-35 s on the VM with Apple's library too), the limit is 150 s now.
* **In place of Apple's on the Mac VM** (`test/session-mac.sh`; snapshot VM, `mac-boot` with `snapshot=on`, under `/tmp/macvm.lock`, powered off after): Calculator, Preview, System Settings, Safari and Terminal start with `open --env DYLD_LIBRARY_PATH=DIR`; `vmmap` shows `libobjc.A.dylib` and `libobjc-trampolines.dylib` from DIR; Safari draws its start page (screenshot kept in `~/.pear/wf/objc4/tmp/sessout`, not in a repository).  About 20 daemons (cfprefsd, lsd, mdworker, trustd ...) also mapped ours with `launchctl setenv`.
  **Correction for LIBDISPATCH.md:** Finder, Dock, SystemUIServer, ControlCenter and NotificationCenter, restarted with `killall`, did NOT get the variable (launchd restarts them without it; `launchctl kickstart` is refused in this VM: "Domain does not support specified action").  They still map Apple's libraries.  Only what `open --env` starts and the daemons were verified.  ControlCenter's BoardServices crash loop and TextEdit's "Launch failed" also happen with an empty override directory (control run).
* **Under darwinator** (FreeBSD VM, Mac cache mounted, `kern.darwinator.dyld=1`): `diff` and `foundation` programs (built on the Mac) give the same output with the cache's libraries, with our libobjc, with our libdispatch and with both (ours is the image dyld loaded in each case).  The no-cache run (our libSystem, libc++, libdispatch, libobjc, `use_cache=0`) is done by stream no-mac-m2 (CI `no-Mac M2`); not repeated here.

## Not done
* Run in the no-cache root (our libSystem plus libc++): left to stream no-mac-m2.
* Dispatch timing under load (workloops, kqueue) on darwinator with 6-7 GUI processes on ours: not done.
* Apple's whole objc4 suite is 208 runs, 38 fail with Apple's own library too (internal build settings); ours fails the same set plus flaky ones.  Not every runtime function is compared one by one.
* No arm64, no DTrace probes, classic fixups (see the repository README).

# Round 2 (2026-12-16)

* **Finder, Dock, SystemUIServer, ControlCenter and NotificationCenter now run on our libobjc AND our libdispatch** on the Mac VM (snapshot, `/tmp/macvm.lock`, powered off after).  Way: `launchctl bootout` of Apple's job in `gui/501`, then `launchctl bootstrap` of a copy of the same plist (same Label, same Program, same Mach services) with `EnvironmentVariables:DYLD_LIBRARY_PATH` set, kept in `/tmp`; nothing under `/System` changes, a reboot brings Apple's jobs back.  `launchctl kickstart` works for a user-domain job (Dock and SystemUIServer wait for demand otherwise).  Script: `test/session-agents.sh` in libobjc.  Proof: `vmmap` of each process lists 5-8 mappings of `libobjc.A.dylib` and of `libdispatch.dylib` from our directory; the desktop (menu bar, widgets, Dock with 20 tiles, desktop icons), a Finder window, Calculator, Safari and System Settings are drawn (screenshot kept in `~/.pear/wf/objc4/tmp/shot2.png`).  After a 4 minute soak the five agents were still the same PIDs, no crash report except ControlCenter's BoardServices loop (it loops with Apple's libraries as well, control run of round 1).  Apps started with plain `open` are NOT on ours (no variable inherited): only the five agents, the daemons, and `open --env` apps are.
* **SPI differential test `test/spi.m`** (now part of `test/mac-test.sh`, run on the Mac VM against Apple's libobjc 228 and ours, outputs identical, ours really loaded): weak references (initWeak, copy, move, retarget, loadWeakRetained, 6 threads x 3000 create/destroy, 6 threads racing on one object), associated objects (RETAIN, COPY, ASSIGN, nil, removeAll, object released with associations), autorelease pools (6 threads x 2000 nested pools of 640 objects = 7 680 000 deallocs, outer pop frees inner, `objc_autoreleaseReturnValue` hand-off), side-table retain counts (1001 and back), tagged pointers, class list, `resolveInstanceMethod:` and unknown-selector exceptions.  Timing of the whole program (3 runs): Apple 1.17-1.48 s, ours 1.41-1.53 s, i.e. up to about 15 % slower (ours has no shared-cache preoptimisation).
* Found while writing it, same in both libraries: `objc_storeWeak` into an instance whose class returns NO from `allowsWeakReference` is fatal (abort); `objc_loadWeak` autoreleases, so the object stays alive until the pool drains (a test bug of mine, not a difference).

# Round 3 (2026-12-16)

* **No-cache root on darwinator, our libraries only.**  Root = the no-mac-m2 root (`m2root.tar`: dyld, our libSystem + libsystem_* + libdispatch + libxpc, our libc++/libc++abi/libunwind) with the libobjc of CI run 49806448741 put in.  FreeBSD VM, `kern.darwinator.dyld=1`, `kern.darwinator.use_cache=0` only for the run (restored), `chroot`.  `diff.x86_64` (built on the Mac by CI) prints exactly the 26 lines it prints on darwinator with Apple's cache libraries (`diff` empty).  `dispatch_test` (libdispatch repo) in the same root: same output as with the cache's libraries; "dispatch_async is in /usr/lib/system/libdispatch.dylib", libobjc/libc++/libc++abi/libunwind listed by `DYLD_PRINT_LIBRARIES`, no file of Apple's in the root.
* **Two findings in the root (stream no-mac-m2 owns the fixes; first one has a branch):**
  1. `libSystem.B.dylib` of the m2 chain does NOT re-export `libunwind.dylib`, Apple's does.  A program with `@finally`/C++ cleanups (`__Unwind_Resume`) dies in dyld: `Symbol not found: __Unwind_Resume ... Expected in libSystem.B.dylib`.  Re-running `libsystem/tools/umbrella.sh` with `libunwind` added to EXTRA fixes it (done on the VM in a private copy, works).  Chain order: libcxx build first (libunwind), then umbrella with libunwind.
  2. Any main executable with weak definitions (every C++ program; Objective-C ones with `@interface`-weak EH types) makes dyld bind the typed `operator new` names (`MachOFile::forEachTreatAsWeakDef`: `__ZnwmSt19__type_descriptor_t`, `__ZnamSt19__type_descriptor_t`) and fail when no loaded dylib exports them (Apple's libc++abi does).  LLVM carries Apple's shims in `libcxxabi/src/vendor/apple/shims.cpp`; `libcxx` branch `feat/typed-new` adds them to `tools/build.sh` (libc++abi exports them now).  Verified: the 26-line `diff` run needs both fixes.
* **`dispatch_test` in the no-cache root, under load.**  6 copies in parallel, 25 rounds: ours hung in 8 rounds, the cache's Apple libdispatch in 15 rounds.  The hangs are after "barrier sees what came before" (main thread in `ulock_wait`, workers in `darwin_psynch_rw_wait` / `darwin_workq_kernreturn`), so they are not caused by our libraries: same program, Apple's binaries, same hang, even more often.  Darwinator issue (psynch rwlock / workqueue), reported here for the darwinator stream.  Also the same on both sides: "after 50ms" and "parallel workgroup" FAIL on darwinator.  Timing of one run: 0.39 s Apple, 0.41 s ours.  Script: `libdispatch/test/darwinator-root.sh` (branch `feat/dispatch-r3`).
* **More SPI diffs** (`test/spi.m`, same diff against Apple's libobjc on the Mac): `objc_copyClassNamesForImage` (own image, NSObject's image, bogus path), `objc_copyImageNames`, the `objc_setHook_getClass` hook (chained, name made up by the hook, unknown name still nil), exceptions: 6 threads x 2000 throws through up to 16 frames with `@finally`, `objc_exception_throw` direct, rethrow.  `test/spi-core.m` is the same without Foundation (own exception class), so it runs in the no-Foundation root; `mac-test.sh` keeps Apple's output of `diff` and `spi-core` as `*.ref` in the `programs` artifact.
* **CI:** the suite step failed once with `leaks[...]: [fatal] Process exists but _dyld_process_info_create() failed` in `faultLeaks` (leaks(1) could not attach on a loaded runner, library not involved; passed in two earlier runs).  `mac-test.sh` now reports that case as a note and does not count it.  Real leak failures still fail the job.

## Not done (round 3)
* The apps and the whole login session on ours (only the five agents, round 2); needs a user-domain environment that launchd hands to every job.
* spi-core in the root: waits for the CI run that builds it (see STATE.md).
* Dispatch workloops/kqueue timing with 6-7 GUI processes: the GUI processes cannot run in the no-cache root (no Foundation/AppKit of ours there yet).
* The darwinator hang above is not analysed further (kernel side).

# Round 4 (2026-12-16)

* **CI green** (libobjc run 49813774719, branch `feat/objc4`): build, `macos` (diff of `diff`, `foundation`, `spi`, `spi-core`, `swift` against Apple's libobjc 228 plus Apple's objc4 suite on both libraries, including the new `objc_copyClassNamesForImage`, `getClass` hook and exception sections and the leaks-attach note) and `leakdebug`.  The earlier red runs were a missing `objc-exception.h` include in `spi.m` (fixed) and the leaks attach case.
* **`spi-core` in the no-cache root.**  `spi-core.x86_64` (built on the Mac by that run) in the no-mac-m2 root with our libSystem (+libunwind), libc++/libc++abi (+typed new), libdispatch and libobjc, `kern.darwinator.use_cache=0` only for the run (restored to 1): exit 0, output equals `spi-core.ref` (Apple's libobjc output on the Mac) line for line, except the first line, which is the library path that `mac-test.sh` strips (`loaded /usr/lib/libobjc.A.dylib`: ours, from the root).  `DYLD_PRINT_LIBRARIES` lists libobjc, libobjc-trampolines, libSystem, libc++abi, libc++ and libdispatch from the root.  The run covers weak refs, associated objects, 7.68 million pool deallocs, side tables, image lists, the getClass hook and 12000 exceptions through 16 frames with 6 threads, on darwinator.
* **Hand-off to stream no-mac-m2** (not done by this stream, their chain): (1) add `libunwind` to the EXTRA list of `libsystem/tools/umbrella.sh` as called from `chain.sh`, so `libSystem.B` re-exports `__Unwind_Resume`; (2) take libcxx branch `feat/typed-new` (builds LLVM's `vendor/apple/shims.cpp`; libc++abi exports `__ZnwmSt19__type_descriptor_t`, `__ZnamSt19__type_descriptor_t`).  Without both, every program with `@finally`/C++ weak defs dies in dyld in the no-cache root.
* **Hand-off to stream darwinator:** `dispatch_test` x 6 in parallel hangs (main thread in `ulock_wait`, workers in `darwin_psynch_rw_wait` / `darwin_workq_kernreturn`) in 8 of 25 rounds with our libdispatch and 15 of 25 with Apple's from the cache.  Repro: `libdispatch/test/darwinator-root.sh` (branch `feat/dispatch-r3`) or the loop in it.  Kernel side, not libdispatch.

## Not done (round 4)
* Apps and the login session on ours (needs the Mac VM and a launchd-wide environment; the bootout/bootstrap per job method of round 2 covers only the agents).
* Workloop/kqueue timing with GUI processes (no Foundation/AppKit of ours in a no-cache root yet).
* Merging `feat/objc4`, `feat/macho-dylib`, `feat/dispatch-r3`, libcxx `feat/typed-new`: waits for the owner or the release.

# Round 5 (2026-12-16, libdispatch-objc4 stream)

* **libdispatch CI (`feat/dispatch-r3`) red then green.**  Run 49813817442 failed on macos-26: `dispatch_readsync: FAIL with ours (exit 142)` (the 120 s `alarm` of `corelibs-tests.sh`; the test runs 64 threads in busy loops).  The same commit passed on macos-15, and the rerun of the failed job on macos-26 passed (`dispatch_readsync: ok`, "39 ok with both, 0 fail only with ours, 6 not comparable").  Verdict: runner load, not a library difference.  No code change.
* libobjc `feat/objc4` stays green (run 49813774719); both branches already contain `main`.
* **Not done: whole login session on ours (apps started with plain `open`).**  The Mac VM lock `/tmp/macvm.lock` was held for the whole round (3 h) by the libsystem stream (`macrun.sh ... while [ -e .../libsystem/tmp/macvm/hold ]`), so no VM run was possible; I did not take the VM from another agent.  Prepared, not run: `~/.pear/wf/objc4/tmp/r5/exp1.sh` (used with `flock /tmp/macvm.lock sh mac-up.sh r5/exp1.sh`): (A) `launchctl setenv DYLD_LIBRARY_PATH` in the system domain as root and in `gui/501`, then plain `open -a Calculator`, check `vmmap` and `ps -E`; (B) if apps still do not inherit, bootout/bootstrap the `runningboardd` and `launchservicesd` jobs from plist copies with `EnvironmentVariables` (same method as `session-agents.sh`; SIP is off in the lab VM, nothing under /System changes), because LaunchServices/RunningBoard builds the app environment.  Cost: about 20 minutes of VM time.

# Round 6 (2026-12-16, libdispatch-objc4 stream)

* **Implemented fraction, measured (export surface).**  `llvm-nm -gU --defined-only` on the built dylibs versus Apple's name lists:
  * libobjc.A.dylib: 409 of 409 Apple exports defined (`tmp/apple.exports`, read from the Mac's library), 0 missing, 0 extra.
  * libdispatch.dylib: 408 of 408 (`libdispatch/tools/libdispatch.exports` is the list read from macOS 26.7.2's library), 0 missing, 0 extra.
  * Caveat: this counts names, not behaviour.  Both are built from real upstream sources (objc4-951.1, libdispatch), so the code behind the names is the real implementation, not stubs; behavioural proof is the A/B test suites (objc4 tests, corelibs-tests: 39 ok with both, 6 not comparable) and the runs of real programs under darwinator.  Behaviour of whole apps on ours is not yet measured.
* **Mac VM still unavailable.**  `/tmp/macvm.lock` is still held by the libsystem stream's hold loop (since 18:20, a second `flock` waiter queued).  The `launchctl setenv` experiment (`tmp/r5/exp1.sh`) did not run.  Not taking the VM from another agent.  Next step is unchanged.

## In the image, used by default (2026-12-24)

`iso/build.sh` builds libobjc, libdispatch, libc++, libc++abi and libunwind (`tools/runtime-libs.sh`; libc++ links against
`libcompiler_rt` of `libsystem/tools/compiler-rt.sh`) into `/usr/local/lib/pear-runtime`.  `wsbsd_runtime="own"` (default in
`rc.conf`; `mac` = the cache's; `RUNTIME=mac` leaves them out of the image) does two things:

* `rc.d/wsbsd_macdeps` moves the ELF stand-ins at the frameworks' paths (copy of `/System/Library` in memory) to `/tmp/big/elf`,
  known to `ldconfig`.  With any `DYLD_*` path dyld reads the disk before the cache and fails on an ELF file there.
* `rc.d/wsbsd_macstack` sets `DYLD_LIBRARY_PATH` for its launchd, after `dyldcheck` passes with it.

Tested: a UFS copy of the image of 2026-12-19 with the current darwinator module, rc scripts and these libraries, private VM, no
ISO built.  Desktop up; Dock, Control Center, Notes and System Settings map ours.

| program that died once at login | with ours | with the cache's (`wsbsd_runtime=mac`) |
|---|---|---|
| `lsd` (SIGABRT) | yes | yes |
| `WindowManager` (SIGILL, "release of a locked queue" state) | yes | seen before |
| `ControlCenter` (SIGILL, restarted) | yes | yes, same address |
| `Finder` (SIGBUS, restarted) | yes | yes, same address |

Not covered: programs of the session launchd (`Finder`, `SystemUIServer` started at login) do not get the variable and keep the
cache's libraries.  The full Finder scenarios were not run on this setup.

### pearOS' dyld and `dyldcheck`

A failed check (pearOS' dyld replaced by the Mac's, empty log) was seen once on a UFS copy by another run.  Not reproduced: the
image as booted with a module reloaded, a UFS copy with the module loaded by rc and by the loader, and 200 runs of `dyldcheck`
all pass.  The cause is not known; `wsbsd_macdeps` now logs the exit status (124 = not finished in 20 s).

## Every program of the session (2026-12-24, night)

Two paths still loaded the cache's libraries: the session's launchd (Finder) and applications opened through Launch Services
(`runningboardd` builds their environment from the request).  Now `rc.d/wsbsd_macdeps` writes the list once
(`/tmp/big/dyld-library-path`); `rc.d/wsbsd_launchd`, `rc.d/macdesktop` and `rc.d/wsbsd_macstack` read it, and `runningboardd`
adds its own `DYLD_LIBRARY_PATH` to a launch request that has none.  Checked in a VM (UFS copy of an image): Finder, Dock, the
menu-bar agents, TextEdit, Calculator, System Settings, Terminal and Notes map `/usr/local/lib/pear-runtime`.

### Deaths at login

`lsd` aborted in malloc (two registrations built the database at once; fixed in LaunchServices).  The deaths of WindowManager
(SIGILL "release of a locked queue", or SIGSEGV in CSStore) happened in the same second as the lsd abort and are gone with it:
nine boots in a row without any death.  ControlCenter and Finder did not die in this run, also with the old lsd, so their
link to lsd is not proven.  Still open:

* the dispatch crash itself (a workloop queue disposed while `ENQUEUED`) still exists when a service dies under its client;
  it comes back with the old lsd.  Thread-request log of one case: add by thread A, served to thread B, delete by thread A
  with the queue locked by A, then B crashes.  darwinator, `syscalls_workq.c` / `syscalls_event.c`.
* Finder's SIGBUS at `0x100096628` is inside its own crash handler (the AttributeGraph block reads a bad pointer), so it
  hides the first fault; the first lines of `/tmp/finder-crash.txt` have it.
* `QuickLookUIHelper` aborts in `libsecinit` (App Sandbox initialisation) when an application is opened.
