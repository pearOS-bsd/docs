# CoreFoundation of our own: can it take Apple's place? (2026-12-15)

Repository: `CoreFoundation` (branch `feature/cf-mac-parity`).  Goal of the owner: ours must be able to replace Apple's CoreFoundation on the macOS VM and nobody notices (same names, install path, exports, behaviour).

## Method
1. **Inventory.**  Load our library in place of Apple's on a Mac (`DYLD_FRAMEWORK_PATH`, verified with `dladdr`): dyld names every symbol of Apple's library that another cached library binds and ours lacks (`symbol 'X' missing from root that overrides ...CoreFoundation`).  That is the list of what the system really needs (203 names at the start, 124 now), better than the 3,074 exports.  The programs of ours on the lab VM import 133 CoreFoundation symbols (`llvm-nm -m -u`); 125 exist now.
2. **Source.**  The 6.0 base of swift-corelibs plus Apple's own CF files for Mach ports, message ports and XML (APSL) plus our own `src/` (BSD-2-Clause: `CFPearSPI.c`, `CFURLEnumerator.c`) written from observed or decompiled behaviour (`rea`, Ghidra on the CoreFoundation of the owner's cache; the pseudocode stays in notes, not in the repository).
3. **Test.**  `tests/parity`: eleven C programs, the same binary runs with Apple's library and with ours, the outputs are compared line by line (addresses masked).  CI `parity`: ours is built on FreeBSD against the open header tree (as for pearOS), then a `macos-15-intel` runner compiles the programs with Apple's SDK, runs both and prints crash reports.  One turn takes about 4 minutes.
4. **In place.**  `DYLD_FRAMEWORK_PATH` on the runner (SIP does not matter for an unsigned program of ours).  The Mac VM was locked by another run and had 5 GB free: not used (rule: macOS CI then).

## Result
547 of 578 output lines identical (94.6 %); exports 2232 of 3074 (72.6 %).  By program: types 83/92, strings 81/95, property lists 23/27, collections 39/40, dates 32/34, URLs 43/43, run loop 38/38, bundle and preferences 15/16, private interfaces 86/86, CFURLEnumerator 97/97, file calls 10/10.  Details and the list of what is not done: `CoreFoundation/README.md`.

## Findings that matter beyond this repository
* In the Mac paths of the 6.0 base nothing calls `__CFInitialize` at load: CF objects had no Objective-C class until some later call; static objects had none at all, and `CFAllocator` then took itself for a malloc zone (endless recursion).  Fixed: constructor priority 101, static class references through `compat/apple/prelude.h`.
* `__CFTSDInitialize` made a key that stayed 0 on the Mac paths; `pthread_getspecific(0)` answers the thread itself.  Fixed with the Mac's reserved slot 55 (`__PTK_FRAMEWORK_COREFOUNDATION_KEY5`) read through `%gs`.
* Apple's `CFURLEnumerator` behaviour (order, depth first, post order, skip rules, error 260 for a missing directory) is in `src/CFURLEnumerator.c`'s header comment, taken from the output of Apple's own library.
* Apple's CF defines classes Foundation needs (`NSPort`, `NSMachPort`, `NSOrderedSet`, `NSBlock`, `NSDateComponents`, `NSFileSecurity`) and the new notification centre (`_CFXNotification*`, 11 functions): not in ours yet; Apple's Foundation cannot run on ours until they are.

## Not verified
Mac VM (locked), arm64, macOS 26, any real program (Finder, Dock) on ours; ours was only run under Apple's Foundation in the test programs, which load Foundation through the cache.
