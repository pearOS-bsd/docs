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

## String encodings (2026-12-16, `tests/parity/encodings.c`)
The first parity program that walks every encoding macOS lists (85 of them, with 5 texts each: lossy conversion with `?`, strict, to data and back, a 3 byte buffer) found, in ours:
* **`CFStringGetMaximumSizeForEncoding` answered `length` for everything but Unicode.**  macOS: 1 for the 8-bit set, 2 for the double byte ones, 3 for EUC-JP, 4 for ISO 2022-KR, 9 for ISO 2022-JP and **6 for every encoding it serves through ICU** (also Shift JIS X0213, GBK, GB 18030, ISO Latin 3/4/16, many DOS pages), even where ICU's own largest character is 1 or 4.  A buffer made from our answer was too small, so `CFStringCreateExternalRepresentation(..., Shift JIS / EUC-JP / GB 18030)` gave 2 bytes, nothing, 3 bytes instead of 6, 8, 7.  Now a table taken from Apple's answers (`src/CFPearEncodings.c`, patch of `CFString.c`).
* **After `U_BUFFER_OVERFLOW_ERROR` the 6.0 code backed up one character too many** (written for an ICU whose pointer was past the overflowing character).  ICU 78 moves the pointer only past characters it took, and a double byte character whose first byte fitted counts as taken (the rest sits in ICU's buffer).  Now the first try is the text up to the pointer, then the old back-up (`patches/CFICUConverters.c.patch`).
* Probe of the system's ICU on both libraries (identical, so the difference is CF's): at an unmappable character `ucnv_fromUnicode` stops with U_INVALID_CHAR_FOUND, the source pointer **behind** the character, `ucnv_getInvalidUChars` 1 unit; with `ucnv_setSubstChars` it substitutes per code point.

Result on the macOS 15 runner: strings 81/95 to 86/95 lines; encodings (new) 368 of 636 lines identical.  **Not done, measured:**
* 35 encodings that macOS lists and ours does not (Mac Japanese, Traditional/Simplified Chinese, Korean, Arabic, Hebrew, Farsi, Thai, Tibetan, Celtic, Gaelic, Croatian, Icelandic, Romanian, Symbol, Dingbats, ISO Latin 6/7, ... `enc1 2 3 4 5 9 a b 15 19 1a ...` in the CI artifact).  Not a name-table problem: the probe in the same program shows that the system's ICU (233 converters) cannot open any `x-mac-*` name, so macOS serves them from converters of its own inside CoreFoundation.  Source to rebuild them: Apple's published mapping tables (unicode.org MAPPINGS/VENDORS/APPLE, for the 8-bit Mac scripts); the double byte Mac scripts and ISO Latin 6/7/Celtic/Gaelic need tables from elsewhere.
* Lossy conversion: macOS writes one `?` per UTF-16 unit for the encodings it converts itself (8-bit tables, cp932, cp949, GB 2312, EUC-KR: an emoji gives `??`), one per code point through ICU (GBK); for the single byte encodings it serves through ICU it first drops the accent (`e` for é, `o` for ó in cp855, cp862, ISO Latin 4 ...).  Ours always substitutes per code point and does not drop accents: 58 lines.
* ISO 2022 (stateful) with a 3 byte buffer loops in both libraries (test skips it); UTF-7 likewise.

## Not verified
Mac VM (locked), arm64, macOS 26, any real program (Finder, Dock) on ours; ours was only run under Apple's Foundation in the test programs, which load Foundation through the cache.
