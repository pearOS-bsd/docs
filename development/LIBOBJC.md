# libobjc.A.dylib as Mach-O

Repository `pearOS-bsd/libobjc`. Built on FreeBSD from objc4-951.1 (`tools/build.sh`), with no Apple binary. It exports
the same 409 names as Apple's libobjc 228 of macOS 26.7.2, none missing and none extra. The names say nothing about
behaviour; the tests below do. The README of the repository lists the differences from Apple's.

## In the image

`iso/build.sh` builds libobjc, libdispatch, libc++, libc++abi and libunwind (`tools/runtime-libs.sh`; libc++ links
`libcompiler_rt` of `libsystem/tools/compiler-rt.sh`) into `/usr/local/lib/pear-runtime`. `wsbsd_runtime="own"`
(default, `/etc/pearos.conf`; `mac` uses the cache's; `RUNTIME=mac` leaves them out of the image) does this:

* The boot task `macdeps` moves the ELF stand-ins at the framework paths aside (to `/tmp/big/elf`, known to
  `ldconfig`): with any `DYLD_*` path dyld reads the disk before the cache and fails on an ELF file. It writes the
  library path once to `/tmp/big/dyld-library-path`.
* The session launchd, `macdesktop` and `wsbsd_macstack` read that file and set `DYLD_LIBRARY_PATH`, after `dyldcheck`
  passes with it. `runningboardd` adds its own `DYLD_LIBRARY_PATH` to a launch request that has none.

In a VM, Finder, Dock, the menu bar agents, TextEdit, Calculator, System Settings, Terminal and Notes map
`/usr/local/lib/pear-runtime`. `macdeps` logs the exit status of `dyldcheck` (124: not finished in 20 s); a failed
check was seen once and not reproduced.

## Differences from Apple's that matter

* Apple's libobjc is in the shared cache and takes a preoptimised `header_info` from it. Ours keeps its own
  `header_info` as a static in `__DATA` (`src/runtime/objc-os.mm`), so `leaks(1)` reports no leak.
* Up to about 15 % slower in the SPI test: no shared-cache preoptimisation.
* No arm64, no DTrace probes, classic fixups.

## Tests

* `test/mac-test.sh` (CI and a Mac VM): the `diff`, `foundation`, `spi`, `spi-core` and `swift` programs give the same
  output with Apple's libobjc 228 and ours, and Apple's objc4 suite runs on both. Of 208 runs, 38 fail with Apple's own
  library too (internal build settings); ours fails the same set plus flaky ones.
* `test/spi.m`: weak references across threads, associated objects, autorelease pools (7,680,000 deallocs),
  side-table retain counts, tagged pointers, class list, `resolveInstanceMethod:`,
  `objc_copyClassNamesForImage`, `objc_copyImageNames`, `objc_setHook_getClass`, 12,000 exceptions through 16 frames.
  `spi-core.m` is the same without Foundation.
* Same behaviour in both libraries: `objc_storeWeak` into an instance whose class returns NO from
  `allowsWeakReference` aborts; `objc_loadWeak` autoreleases.
* No-cache root on darwinator (our libSystem, libc++, libdispatch, libobjc, `kern.darwinator.use_cache=0`): `diff` and
  `spi-core` print the same as with Apple's libraries.

## What a no-cache root needs

* `libSystem.B.dylib` must re-export `libunwind.dylib`, as Apple's does; otherwise a program with `@finally` or C++
  cleanups dies in dyld on `__Unwind_Resume`.
* libc++abi must export the typed `operator new` names (`__ZnwmSt19__type_descriptor_t`,
  `__ZnamSt19__type_descriptor_t`, LLVM's `vendor/apple/shims.cpp`): dyld binds them for any executable with weak
  definitions.

## Open

* `dispatch_test` run 6 times in parallel on darwinator hangs sometimes (main thread in `ulock_wait`, workers in
  `darwin_psynch_rw_wait` / `darwin_workq_kernreturn`), with Apple's libdispatch at least as often as with ours, so it
  is a darwinator problem. "after 50ms" and "parallel workgroup" fail there with both. Script:
  `libdispatch/test/darwinator-root.sh`. Not re-run since the workqueue fixes ([WORKQ.md](WORKQ.md)).
* Not every runtime function is compared one by one.
