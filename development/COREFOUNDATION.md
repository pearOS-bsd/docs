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
The first parity program that walks every encoding macOS lists (104 of them, with 5 texts each: lossy conversion with `?`, strict, to data and back, a 3 byte buffer) found, in ours:
* **`CFStringGetMaximumSizeForEncoding` answered `length` for everything but Unicode.**  macOS: 1 for the 8-bit set, 2 for the double byte ones, 3 for EUC-JP, 4 for ISO 2022-KR, 9 for ISO 2022-JP and **6 for every encoding it serves through ICU** (also Shift JIS X0213, GBK, GB 18030, ISO Latin 3/4/16, many DOS pages), even where ICU's own largest character is 1 or 4.  A buffer made from our answer was too small, so `CFStringCreateExternalRepresentation(..., Shift JIS / EUC-JP / GB 18030)` gave 2 bytes, nothing, 3 bytes instead of 6, 8, 7.  Now a table taken from Apple's answers (`src/CFPearEncodings.c`, patch of `CFString.c`).
* **After `U_BUFFER_OVERFLOW_ERROR` the 6.0 code backed up one character too many** (written for an ICU whose pointer was past the overflowing character).  ICU 78 moves the pointer only past characters it took, and a double byte character whose first byte fitted counts as taken (the rest sits in ICU's buffer).  Now the first try is the text up to the pointer, then the old back-up (`patches/CFICUConverters.c.patch`).
* Probe of the system's ICU on both libraries (identical, so the difference is CF's): at an unmappable character `ucnv_fromUnicode` stops with U_INVALID_CHAR_FOUND, the source pointer **behind** the character, `ucnv_getInvalidUChars` 1 unit; with `ucnv_setSubstChars` it substitutes per code point.

* **Replacement per UTF-16 unit.**  For the encodings macOS converts itself (every size except 6 in the table) a lossy conversion writes one replacement byte for each UTF-16 unit (an emoji gives `??`); ICU writes one per code point.  A surrogate pair is turned into two unmappable units before the ICU call (`__CFPearICUToBytes`, patch of `CFStringEncodingConverter.c`).

Round 2, second part (2026-12-16):
* **19 eight-bit encodings from tables** (Mac OS Arabic, Hebrew, Devanagari, Gurmukhi, Gujarati, Thai, Symbol, Dingbats, Croatian, Icelandic, Romanian, Celtic, Gaelic, Farsi, Ukrainian, Inuit; ISO 8859-11, 14, 16): `src/CFPearEightBitTables.c`, written by `tools/gen-eightbit-tables.py` from the Unicode Consortium's published mapping tables (unicode.org MAPPINGS, VENDORS/APPLE and ISO8859; only the numbers are kept).  A table converter (`CheapEightBit` class) is served before ICU (`patches/CFPlatformConverters.c.patch`, `src/CFPearEncodings.c`) and listed by `CFStringGetListOfAvailableEncodings`.  New program `tests/parity/enc8.c` (bytes in and out, step by step): **77 of 77 lines identical to Apple's.**  Entries of the tables with two characters (Thai positional marks, Gujarati halant) decode to their first character and are not used to encode; Mac Greek, Cyrillic, Central European, Turkish still go through ICU.
* **Accent dropping**: in the encodings where macOS does it (ISO Latin 4, DOS Greek 737-type, DOS Hebrew, KOI8-U, ... list measured: `0x204 0x411 0x413 0x417 0x419 0x41c 0x931 0xa08`) a lossy conversion writes `e` for é and `o` for ó (Latin-1 letters only; ą, ż give `?`).  It is a property of Apple's converters, not of the character set: ISO Cyrillic, DOS Cyrillic and Windows Cyrillic write `?`.
* A mistake worth remembering: the first hook patch was made against Apple's `upstream/CF/CFPlatformConverters.c`, the build uses the 6.0 base file; the patch applied only in part, the converters were listed and never reached (`available 1`, bytes `0/0`).  Found by the new step-by-step program and by disassembling the CI artifact (`llvm-objdump` on the Mach-O).

Result on the macOS 15 runner (CI `parity`, run 49824594711, no crash, status 0 for all 13 programs): encodings **546 of 663 lines** (it was 431), enc8 77/77, strings 86/95, **all programs 1175 of 1318 lines (89.2 %)** (the figure was 983 of 1241 at the start of the round; the percentage is lower than the old 94.6 % only because the harsher programs are counted).  **Not done, measured:**
* Encodings that macOS lists and ours still lacks: Mac Japanese, Traditional and Simplified Chinese, Korean, Tibetan (double byte or large, no mapping table of ours: the ones of Apple's CF are in macOS), Keyboard Symbols, Shift JIS and Big 5 under their CF numbers (`0xa01 0xa03 0x628 0x631 0x920 0x931 0xa02 0xa04 0xa05 0xa09 0xc01 0xc02 0x840`: ICU of the runner does not name them the way CF's database looks them up).  About 117 lines.
* Emoji in the table encodings with maximum size 6 (Arabic, Hebrew, Devanagari, Gurmukhi, Gujarati, Celtic, Gaelic, Farsi, Inuit): macOS writes one `?` for the pair, ours two (the lossy-byte path of the generic converter loop goes by UTF-16 unit); 2 lines each.  Needs a converter of the `Standard` class.
* Lossy conversion: the per-UTF-16-unit rule is done for the converters macOS has of its own; one `?` per code point through ICU (GBK).
* ISO 2022 (stateful) with a 3 byte buffer loops in both libraries (test skips it); UTF-7 likewise.

## Not verified
Mac VM (locked), arm64, macOS 26, any real program (Finder, Dock) on ours; ours was only run under Apple's Foundation in the test programs, which load Foundation through the cache.

## Round 3 (2026-12-16): encodings through explicit ICU names

* CF's database names for Shift JIS (0xA01), KOI8-R (0xA02), Big 5 (0xA03), GBK (0x631), EUC-JP (0x920), EUC-TW (0x931), HZ (0xA05), ISO 2022-KR (0x840) and EBCDIC Latin 1 (0xC02) are not aliases of the runner's ICU, so the open-source lookup found no converter and the list lacked them.  `src/CFPearEncodings.c` now has a small table (CF number, ICU name), used as a fallback by `__CFStringEncodingGetICUName` (hunk in `patches/CFICUConverters.c.patch`) and for the encoding list (only entries that ICU can open are listed).
* Not done: Shift JIS X0213 (0x628), Big 5-E (0xA09), EBCDIC Latin Core (0xC01), Mac Mail Western (0xA04), Mac Japanese/Chinese/Korean/Tibetan (no ICU converter, no table).  That is 4 + 4 families of the 117 missing lines still open.
* Result of the parity run for this change: see the CoreFoundation repo (branch feature/cf-mac-parity, workflow parity); the build job (Linux paths) passed.  The parity job was held up by the shared FreeBSD build VM step ("Build ours on FreeBSD (Mac paths)"), so the line count was not measured in this round.

## Foundation: NSNotification isEqual (found with a short probe on both runners)

On macOS 15.8 (macos-15-intel) Apple's `-[NSNotification isEqual:]` answers NO for two notifications with the same name, object and both userInfo nil; on macOS 26.7 (macos-latest, the reference version) it answers YES, as ours.  So it is an OS-version difference, not an architecture one.  The differential test accepts the old answer on macOS before 26 (prints "KNOWN") and still fails on every other difference.  x86_64 job: success at this change.

## Round 4 (2026-12-23, branch `feat/cf-in-use` of CoreFoundation): ours as the CoreFoundation real programs run on

Goal (cache-removal plan, item 7): our CF in place of the cache's under darwinator, 1:1 with Apple's.  **Not reached; this round made the mechanism and the first measurements.**

### How ours takes the place of the cache's
* Build on the lab VM: `CC=/usr/local/llvm21/bin/clang python3 tools/build.py out --apple-branches --work /root/oss --cflag -DPEAR_APPLE_FOUNDATION` (114 files compile, 3008 exports).
* Run: `DYLD_FRAMEWORK_PATH=<dir>` holding `CoreFoundation.framework/Versions/A/CoreFoundation` (darwinator default `amfi_dyld_flags` 0x3df; CoreFoundation is not one of the four protected paths, so no extra sysctl).  dyld rebinds Apple's Foundation and the other cached images to ours.
* `PEAR_CF_TRACE=1` prints `cf-stub: NAME` on the first call of each of the 464 stubs (names of Apple's CF that nothing defines; `stubs/functions.txt`).  A stub returns 0: it is loud, never an invented value.

### What replacing CF alone implies for Apple's Foundation from the cache
* Foundation is built on CF internals; the two images must agree on classes, layouts and private functions.  Measured:
  1. **Duplicate classes.**  Our `NSClasses.m` (Foundation-lite of reef-src, BSD-3) defines `NSString`, `NSMutableString`, `NSValue`, `NSNumber`, `NSCharacterSet`, `NSMutableCharacterSet`, `NSError`, `NSConstant{Integer,Float,Double}Number`, `__NSCFCalendar`; Apple's Foundation defines them too (objc: "Class X is implemented in both").  `-DPEAR_APPLE_FOUNDATION` leaves out those 11 implementations (the interfaces stay so `__NSCFString : NSString` etc. subclass Foundation's).  With it the warnings are gone.  Apple's CF itself does define NSArray, NSDictionary, NSSet, NSData, NSDate, NSURL, NSTimeZone, NSLocale, NSRunLoop, NSStream, NSTimer, NSException, NSCache, NSInvocation, NSOrderedSet, NSDateComponents, NSPort, NSMachPort, NSUserDefaults (list from the ObjC metadata): these must be real, not the reef stubs.
  2. **Classes with Apple's layout**: `NSUserDefaults` (ivars `_kvo_`, `_identifier_`, `_container_`, `_volatileDomainNames`; the 8 methods decompiled: `_setContainer:` stores `CFURLCopyFileSystemPath`, `_setIdentifier:` copies, nil stands for `kCFPreferencesCurrentApplication`) is now Apple's.  Foundation's `-[NSUserDefaults _initWithSuiteName:container:]` calls it: before, the process died with `unrecognized selector _setContainer:`.
  3. **Private functions Foundation calls at start**: `_CFXNotificationGetTaskCenter` (new notification centre, 32 `_CFX*` names: registrar, tokens, post, suspend, host centre with notifyd), `_CFStringCreateTaggedPointerString`, `_CFNotificationCenterRegisterDependentNotificationList`.  With stubs the process stops (`Illegal instruction`) right after `_CFXNotificationGetTaskCenter` answers 0.  That is the next real piece (registrar from `0x7ff803073603` on, about 3 KB of code, plus the notifyd link).
* Verdict: **Apple's Foundation can run on our CF only when CF supplies every class and private function listed in Apple's CF metadata with Apple's layout**; the stubs make a missing piece visible, they do not let Foundation run.  Without Foundation (CF-only programs, `xpc_test`, our C tools) our CF already runs (`xpc_test` with ours prints the same lines as with Apple's).  Our own Foundation (Reef, swift-corelibs, ravyn) was not measured this round.

### Measured on the lab VM (darwinator, the Mac's cache)
| program | with ours in place of the cache's CF |
|---|---|
| `xpc_test` (libxpc, CF only) | runs, same first lines |
| `foundation_test` (NSUserDefaults, CFPreferences, NSXPCConnection) | before: duplicate classes then `-[__NSCFConstantString isEqualToString:]` unrecognised; now: past class loading and `NSUserDefaults`, stops at `_CFXNotificationGetTaskCenter` (stub hit list: `_CFNotificationCenterRegisterDependentNotificationList`, `_CFStringCreateTaggedPointerString`, `_CFXNotificationGetTaskCenter`) |
| `defaults read` | segmentation fault after the first two stub hits (not analysed) |

Static ranking of stubs by number of cache images that import them (from the dyld cache patch table, 275 stub names used by 449 imports): `__CFMZEnabled` 9, `__CFXPCCreateXPCObjectFromCFObject` / `...CFObjectFromXPCObject` 8, security-scope URL calls 7, `_CFPasteboard*` 5 to 3, `_CFPreferences*WithContainer` 4, `__CFRunLoopCurrentIsMain` 4.  The dynamic order (what real programs hit first) is notification centre, then preferences.

### Not done / needs decisions
Notification centre (`_CFX*`), CFPreferences over XPC to cfprefsd (ours is the 6.0 file code; Apple's wire is the `CFPrefs*` classes, ~25 ObjC classes in Apple's CF), tagged pointers (`NSTaggedPointerString`), CFBundle localisation SPI, pasteboard (`_CFPasteboard*`), real NSArray/NSDictionary/NSData... for Foundation's categories, CI job for the in-place run.  Nothing here was run on arm64 or the Mac VM.  No ISO was built.

## Round 5 (2026-12-23, `feat/cf-in-use` up to b81f52a): notification centres, and the first Foundation programs

### Notification centres (`src/CFPearNotificationCenter.c`)
One implementation for `CFNotificationCenter` and for Foundation's `NSNotificationCenter` / `NSDistributedNotificationCenter`, written from Apple's CF of macOS 26 (Ghidra on the owner's copy; the signatures also read at Foundation's call sites).
* `_CFXNotificationCenterCreate / GetTaskCenter / GetHostCenter / RegisterObserver / Post / RemoveObservers / CancelToken / CenterIsEmpty / CenterCopyDebugInfo / GetSuspended / SetSuspended`, the six configuration constants, `_CFNotificationCenter{Register,Initialize}DependentNotification*`, `__CFNotification`.
* A registration's handler is two words on the stack; the option bits say what they are: `0x20000` {block, NSOperationQueue}, `0x40000` {selector}, `0x80000` {CF callback}.  A token is `sequence << 32 | slot`.
* Distributed centre: the XPC messages of `distnoted` (research/docs/OPENDIRECTORY-DISTNOTED-WIRE.md).  Darwin centre: `notify(3)`.
* Test `tests/notify/notify.c`: on the lab VM, with our notifyd and distnoted (`tests/notify/pearos-run.sh`), **every line is the same as with Apple's CoreFoundation** (local order and filters, removal, Darwin, distributed with userInfo through the daemon).  CI repeats it on a Mac against Apple's daemons (step "Notification centres" of `parity`).
* Not done: the 17 `_CFXNotificationRegistrar*` functions as separate interface (no image but distnoted uses them), sandbox checks, the "deliver immediately" preference, `_CFXNotificationResetSessionForTask`.  Darwin notifications with an ObjC queue, weak observers and dependent lists are not covered by a test.

### What `defaults` and `foundation_test` needed next
| symptom | cause | fix |
|---|---|---|
| crash in `-initWithFormat:` | Apple added one argument to `_CFStringCreateWithFormatAndArguments{Aux2,ReturningMetadata}` and `_CFStringAppendFormatAndArgumentsAux2` | `src/CFPearFormat.c` |
| `+[NSURL __unurl]` unrecognised | placeholder URL missing | `src/CFPearFoundationSPI.m` (also `_NSObjectStoreWeak`, `_foundation_swift_nsurl_feature_enabled`) |
| `defaults` printed its usage | `CFStringReplaceAll` with a Swift string gave NULs, so `-lowercaseString` was empty | `__CFStringReplace` takes the characters of a foreign string (patch) |
| `+[NSMutableArray array]` unrecognised | factory methods of the collection classes missing | `src/CFPearFactories.m` |

### Where it stands (lab VM, ours in place of the cache's)
* `defaults write`, `defaults read -g KEY` (same message as Apple's) run.  `defaults read DOMAIN` prints `<__NSCFDictionary: ...>`: `-[NSDictionary description]` (defined by Apple's CF) is missing.
* `foundation_test`: NSUserDefaults and CFPreferences lines as Apple's; then `+[NSXPCInterface interfaceWithProtocol:]` stops at `-[NSMethodSignature _argInfo:]` (Apple's NSMethodSignature has another layout; ours is the reef one).
* Preferences are still the file code of the 6.0 base, not `cfprefsd`.
* The programs' arguments are `NSTaggedPointerString` under Apple's and Swift strings under ours: `_CFStringCreateTaggedPointerString` is still a stub.
* Stubs: 464 before, 445 now.
* Size of the class gap, measured by method names against Apple's library: 143 classes and 2,785 methods, ours lacks 96 classes and about 2,349 methods.  Foundation adds categories, so not all are needed to start a program, but this is the bulk of the work, not the 445 C names.
* Not run: `plutil`, Dock and Finder, arm64, the Mac VM.  Our CF is not the image's default.  No ISO.

A crash in a Mach-O program on pearOS: `tests/notify/crashbt.c` (inserted library) prints the stack.

CI (`parity`, two variants: ours alone, and built with `PEAR_APPLE_FOUNDATION`) is green on b81f52a: 1,211 of 1,318 lines as Apple's alone, 1,209 in the Foundation variant.  The two lines: `_NSIsNSNumber` and `_NSIsNSValue` answer false in the `spi` program, which does not link Foundation (a probe that loads Foundation gets the right answers); cause not found.  The notification step gives no difference on macOS 15 in both variants.

## Round 6 (2026-12-23/24, CoreFoundation main ea57c97): the classes Foundation programs need

Under darwinator with ours in place of the cache's CoreFoundation, these now give the same output and exit status as with Apple's: `foundation_test` (NSUserDefaults, CFPreferences, an NSXPCConnection round trip), `defaults` (write, read, read-type, array write, export, delete), `plutil` (111 of 112 lines; the one difference is the escaping of an apostrophe in an error text), `tests/notify/notify.c` and `tests/notify/collections.m`.  The last two also match on macOS (26.7.2 by hand, 15 in CI).

| added | how it was found |
|---|---|
| methods of NSArray / NSSet / NSDictionary and their mutable classes (`src/CFPearCollections.m`), their `-description` (decompiled) | method names of Apple's metadata |
| block classes under NSBlock; `-[NSBlock copy]` works | the collection test |
| tagged NSNumbers: Foundation makes them itself and counts on CF to register tag 3 (`src/CFPearTagged.m`); any message to such a number crashed | the collection test |
| `-_argInfo:` and the other private methods of NSMethodSignature in Apple's record layout, `-[NSInvocation _addAttachedObject:]`, reply blocks, the NSSecureCoding protocols | `foundation_test` |
| Foundation linked "upward" as Apple's CF does (without it a CF-only program had no NSNumber class: `_NSIsNSNumber` answered false) | parity `spi` |
| 314 exported string constants (`tools/gen-constants.py`), the NSException type info, NSDate's methods, `-[NSLocale initWithLocaleIdentifier:]` | `plutil` |
| dependent notification records hold the address of the name (crashed on real macOS) | CI on the Mac |

CI `parity` (run 51412813343): all four jobs green, 1,211 of 1,318 lines in both variants.

### Still missing
* **Preferences** are the file code of the 6.0 base, not Apple's `CFPrefs*` client of `cfprefsd` (the server side is done: `d/darwin/cfprefsd`, wire in research/docs/CFPREFSD-WIRE.md).  Programs behave the same in the tests above, but running processes do not see each other's changes and KVO of NSUserDefaults does not fire.
* **Tagged pointer strings** (`_CFStringCreateTaggedPointerString` is a stub; Foundation falls back to heap strings).
* **CFBundle localisation**, the other stubs (442), and most classes of Apple's CF that no tested program needed yet: NSOrderedSet, NSDateComponents, NSCalendar, most of NSTimeZone and NSURL.
* Dock and Finder were not run on ours; arm64 not tried.  Not the image's default.

## Round 7 (2026-12-23/24): preferences through cfprefsd

`src/CFPearPreferences.c` replaces the file preferences of the 6.0 base: CFPreferences and what Foundation's NSUserDefaults calls are a client of `cfprefsd` with Apple's messages (research/docs/CFPREFSD-WIRE.md): sources, the shared memory counters, the search list, volatile domains (arguments, registration), suites, key-value observation across processes (delivered through the main queue, as Apple's).

* `tests/notify/kvo.m` gives **the same lines as Apple's CoreFoundation on macOS 26.7.2**, the other process writing with the system's `defaults`.  On darwinator ours also reports the other process's change where Apple's does not (the gap noted in d/darwin/cfprefsd).
* `defaults` and `foundation_test` give Apple's output on the lab VM.
* Found by comparing messages on the Mac: for any user Apple sends `CFPreferencesIsByHost` true, and Apple's cfprefsd answers "Domain not found" without it.
* Foreign strings: `CFStringCreateCopy`, `CFStringGetCString`, `CFStringGetBytes` read a Swift string as a CF string and gave nothing (a domain name from `argv` arrived empty).
* Seen twice and not explained: on the lab VM a `defaults read` right after a `defaults write` of ours, while another process observes the domain, said the domain does not exist.
* Not done: managed (MDM) and cloud sources, sandbox containers, the batched multi-message, direct mode.

Stubs: 417.  Methods of Apple's CoreFoundation classes that ours lacks, by name: 2,022 of 2,785 (no class is missing entirely; about 300 of them are the internal classes of Apple's preferences client and daemon, which ours does not use).  The largest: NSOrderedSet/NSMutableOrderedSet 154, NSCalendar 77, NSLocale 61, NSDateComponents 59.

Still open: tagged pointer strings, CFBundle localisation, the classes above, the stubs, Dock and Finder on ours.

## Round 8 (2026-12-24, CoreFoundation main 3ad4287)

* The six names Foundation binds on macOS that were missing are there (NSURL's instance variable offsets, `___CFAllocatorRespectsHintZeroWhenAllocating`, `___CFStrConvertBytesToUnicode`); the CI log no longer has a "missing from root" line.
* The "domain does not exist" sightings of round 7: the test harness left `cfprefsd` daemons of earlier private launchds running (41 found), which could write their old pending changes over the files of the next run.  That is the likely cause, not proven; `tests/notify/pearos-exec.sh` now stops them, and 48 delete/write/read cycles and 6 observer runs after that had no failure.
* Of the 417 stubs, 81 are imported by Foundation or AppKit (the CFBundle localisation calls, the tagged pointer string calls, security scoped URL calls among them): the order for the next round.

## Round 9 (2026-12-24): tagged pointer strings, the stubs Foundation and AppKit import

Method: the names were counted again from the imports of Apple's Foundation and AppKit on macOS 26.7.2 (`dyld_info -imports`): 127 of the 417 stubs (round 8 said 81; its list was not kept).  Behaviour was read from Apple's CoreFoundation (headless Ghidra) and checked with `tests/parity/spi2.c`: the same Mach-O program with Apple's library on the Mac VM and with ours on the lab VM.

* **Tagged strings** (`src/CFPearTaggedString.m`): `(payload << 8 | length << 4 | 5) ^ obfuscator`; up to 7 ASCII bytes, 8-9 characters in 6 bits, 10-11 in 5 bits from the table `eilotrm.apdnsIc ufkMShjTRxgC4013bDNvwyUL2O856P-B79AFKEWV_zGJ/HYX`; longer constant buffers as tag 0 `(length << 51 | address << 4 | 1)`.  Every immutable creation of a short ASCII string with the system allocator gives one, and the decoded bits are Apple's for every case of the test.  `_NSTaggedPointerStringGetBytes` answers the length (Foundation's Swift side reads it: without it `plutil -p` crashed).
* **49 stubs made real**: stubs 417 -> 368.
* Result: `spi2` 165 of 172 lines as Apple's (branch base: 53); all parity programs 1306 of 1490 on the lab VM (main: 1192), no program got worse; `foundation_test`, `defaults`, the notification and collection tests as before, `plutil` 111 of 112 lines.
* Differences: `_CFStringValidateFormat` rejects two pairs Apple accepts (reordered positional arguments, `%ld` for `%d`); preference strings and an array of tagged strings print differently in `CFCopyDescription`; filtered bundle strings read `.strings` only (no `.stringsdict`, no `.loctable`).
* **Left of what Foundation and AppKit import (78)**: `CFPasteboard*` (35; a client of `pboard`, its own round), CFURL promises, security scope, aliases and file references, `CFServiceController`, `CFVolumeObserver`, run loop options, Mach port records, predicate policy, bidi levels, `NSMessageBuilder`, forwarding prep.
* Not the image's default; no ISO.

## Round 10 (2026-12-24): CFPasteboard, URL promises and scope, format validation

* `CoreFoundation/src/CFPearPasteboard.c`: the 35 `CFPasteboard*` names, a client of `pboard` on Apple's wire.  Signatures from the call sites
  in AppKit, behaviour from CoreFoundation of macOS 26.7.2 (headless Ghidra) and from running `tests/parity/pasteboard.c` with Apple's library.
  Findings: getters return `{OSStatus, generation, value}` through a hidden pointer; errors -2 (current generation not allowed), -5 no daemon,
  -6 stale, -7 not owner, -8 item, -9 flavor, -11 nothing promised, -19 generation property after entries, -21 not entitled; `flush-entries` and
  `fulfill-promise` want a reply; `flush-entries` carries the generation as int64 (the other messages uint64); `create` gives every ref its own uuid.
* `d/darwin/pboard` had four bugs that only a real client showed: one uuid for all refs (a release stopped the invalidations of the other ref),
  promises answered -11 without waiting, `resolve-*-promises` not done, announced entries (has-entries) never asked for.
* Measured: the program's 207 lines are the same for all four pairs (Apple or our client, Apple's or our daemon) on macOS 26.7.2; our pair also on
  darwinator.  Apple's client on darwinator stops at its first `SetData` before it sends anything (not analysed; the same with any daemon build).
  On macOS 15 (CI) five lines differ: three calls do not exist there.
* `src/CFPearURLPrivate.c` (`tests/parity/urlspi.c`, same output as macOS 26.7.2): promised files (physical / logical URL, properties of the
  placeholder), security scope data per path, run loop run options, `CFServiceControllerCanConnect`.
* `_CFStringValidateFormat`: every pair of conversions measured on macOS; integers of any size are one kind, `%f %g %a` one, positions count.
* Stubs 368 -> 303; of the 127 names Foundation / AppKit import 33 are left (bidi levels, volume observer, the other service controller calls,
  alias / bookmark / file id URLs, predicate policy, `NSMessageBuilder`, forwarding prep, Mach port records, preference / bundle leftovers).
* Not the image's default; no ISO.  Not done: approval dialogs, paste verification, sandbox extensions, detection, universal clipboard,
  unique promise file names (`unique-promise-file` in `pboard`).

## Round 11 (2026-12-24): the last names Foundation and AppKit import, file URL resource values

* **The 33 names** Foundation and AppKit still imported as stubs are real: bidi levels and UText (`CFPearBidi.c`, `CFPearUText.c`), services and web
  services (`CFPearServices.c`), volume observer, `NSMessageBuilder`, Mach port records, binary property list strings, bundle string search,
  file security on `filesec_t`, predicate policy (tables generated from a Mac, `tools/gen-predicate-policy.py`), part of speech (CoreNLP's
  number, not an object), preference and URL leftovers.  `tests/parity/spi3.c`: 108 of 108 lines as macOS 26.7.2.
* **47 more** (`CFPearSPI4.c`): the names that are one jump into CoreServicesInternal (targets read from the running library), two wrappers,
  and the ones that are empty or answer a constant in Apple's.  `tests/parity/spi4.c` 15/15.
* **Found: every resource value of a file URL was broken** with ours as CoreFoundation (`-[NSURL getResourceValue:forKey:error:]` unrecognised):
  Apple's methods are CoreFoundation's, and the work is CoreServicesInternal's.  Fixed (`CFPearURLResources.m`, `tests/parity/urlres.m` 12/14).
  Still not done: file reference URLs (`CFURLCreateFileReferenceURL` answers NULL) and therefore resolving a bookmark.
* **Apple's pasteboard client on darwinator** was not a CoreFoundation bug: the first `SetData` of a file URL asks LaunchServices
  (`com.apple.lsd.mapdb`).  darwinator's launchd creates that port before any job claims it, so without an `lsd` job the call waits for ever
  (a Mac would fail at once).  With the `lsd` job all 207 lines are the same as on the Mac.  The image's session has the job.
* Stubs 303 -> 201; of the names Foundation / AppKit import, 0 are stubs.
* On darwinator (lab VM) with ours: `spi4` as macOS; `spi3` differs in the volume observer (the VM has no DiskArbitration binary), in one Mach
  port case (a send right stays "send" after its receive right is destroyed; a Mac makes it a dead name - darwinator), and `spi3` stops at part of
  speech (CoreNLP asserts: no language data).

### What blocks ours from being the image's default
1. **Class methods of Apple's CF**: 1970 of 2785 missing by name.  Largest: NSOrderedSet 85 and NSMutableOrderedSet 69, NSCalendar 77, NSLocale 61,
   NSDateComponents 59, NSSharedKeySet 37, and the private classes of preferences and the pasteboard (not needed: ours does that work in C).
   A missing one is an "unrecognized selector" at run time, as the two found this round (`getResourceValue`, `_initByAdoptingBuffer`).
2. **File reference URLs and bookmark resolution** do not work.
3. **201 names are stubs**: preferences (37), the notification registrar `CFXNotification*` (21), URL (21), tokenizer (16), bundle (15), file
   coordination (13).
4. **Native collection classes and tagged dates**: `%@` / `CFCopyDescription` of collections differ.
5. Dock and Finder were never run on ours; arm64 is not tried; 19 text encodings are missing.

## Round 12 (2026-12-24): the public class methods, file reference URLs

* **Classes** (`CFPearOrderedSet.m`, `CFPearCalendar.m`, `CFPearLocale.m`): NSOrderedSet / NSMutableOrderedSet, NSCalendar, NSDateComponents,
  NSLocale, NSTimeZone.  `tests/parity/classes.m`: 352 of 352 lines as Apple's on darwinator (26.7.2 cache) and on macOS 15 in CI.
* Missing class methods by name: 1970 -> **1585** of 2785.  Outside the private `CF*` / `_*` classes: 269, of them 220 public selectors, 174
  of those used by Foundation, AppKit, the Dock or Finder (mostly NSSharedKeySet, the compiler's constant classes, coding and placeholder
  methods, tagged strings).  Stubs: 201, unchanged.
* **Found: what Apple's class methods really do.**  `+[NSCalendar currentCalendar]` is one jump to `+[NSCalendar _current]`,
  `CFCalendarCreateWithIdentifier` to `+_newCalendarWithIdentifier:`, and locale and time zone alike: Foundation's Swift objects
  (`_NSSwiftCalendar`, `_NSSwiftLocale`, `_NSSwiftTimeZone`) stand behind the CF calls.  Ours answers CF objects (`__NSCFCalendar` ...), so the
  class names differ; behaviour in the test does not.  Coding methods of these classes are empty in Apple's CoreFoundation too.
* Fixed on the way: ivar offsets of a direct subclass of the hand-declared `NSObject` were folded over `isa` (the root needs the `isa` ivar in
  `CFPearCollections.h`); the time zone database is taken from `/usr/share/zoneinfo` when `/var/db/timezone/zoneinfo` does not exist (without
  it every named time zone was nil on darwinator); a `.c` file without `-DDEPLOYMENT_RUNTIME_SWIFT=0` in `build.conf` makes CFSTR need the
  Swift runtime at load.
* **File reference URLs** (`CFPearFileReference.c`, `patches/CFURL.c.patch`, `tests/parity/fileref.c`): `file:///.file/id=<volume>.<file>`;
  macOS writes volume 6571367 for the startup disk, not the statfs id.
* CI (macOS 15, variant with Apple's Foundation): 2087 of 2216 lines; `fileref` 10 of 15 (three are the new files' own numbers, two are the
  bookmark of a renamed file, which does not resolve), `urlres` 13 of 14 (`resolved` is nil: resolving a bookmark still fails).

### darwinator bug: fsgetpath can spin for ever (open)
A test that resolved a file reference URL with **Apple's** CoreFoundation on the lab VM (darwinator of that morning) left a thread looping in
`darwin_fsgetpath -> vn_fullpath -> vn_vptocnp -> _vn_lock_fallback`, unkillable, holding the lock of `/tmp` until a reboot.  Repro (do not run
on a shared VM): create `/tmp/frt/a`, take its file reference URL and bookmark, `rename` it to `b`, then `CFURLCreateFilePathURL` /
resolve the bookmark (`tests/parity/fileref.c`).  It is the `VFS_VGET` path of `darwin_fsgetpath` (the id was not among the recorded ones).
Until it is fixed, run `fileref` on darwinator only with an argument (`fileref stay`), and do not count on a moved file being found there.

### Dock and Finder
Not measured.  Our Dock and Finder on the lab VM abort before they draw, **also with Apple's CoreFoundation**
(`CGSEventSourceShmemCreateFromMemoryEntry`: `mach_vm_map` of the event source's memory entry fails, two WindowServer builds, darwinator
origin/main).  That has to work again before ours can be compared.

### What blocks ours from being the image's default now
1. Dock and Finder never run on ours (see above); arm64 not tried.
2. 201 stubs (preferences 37, notification registrar 21, URL 21, tokenizer 16, bundle 15, file coordination 13).
3. The rest of the class methods (NSSharedKeySet, constant classes, tagged strings, coding placeholders).
4. `CFCopyDescription` of native collections, tagged dates; 19 text encodings.
5. Resolving a bookmark fails.

## Round 13 (2026-12-24): the Finder starts on ours (not finished)

Cut short: priorities moved to easier work.  CoreFoundation main `47f9d92` (CI parity green).  Ours is **not** the image's default.

### The harness that works
Round 12's abort in `CGSEventSourceShmemCreateFromMemoryEntry` was the harness: the lab VM's `wsbridge` was older than d `1ff57b1` (Darwin's
control message layout).  Test instead on a booted image (`dv26.iso` + the cache disk, private QEMU), where Apple's Finder and Dock run.
On that image (older than `hide_elf`) the ELF framework stand-ins under `/System/Library/{Frameworks,PrivateFrameworks}` must be removed in the
running VM, else any `DYLD_FRAMEWORK_PATH` program fails with "slice is not valid mach-o file".  Then:
`DYLD_FRAMEWORK_PATH=<dir with CoreFoundation.framework> PEAR_CF_TRACE=1 .../Finder`.  A dylib inserted with `DYLD_INSERT_LIBRARIES` must link
libSystem and Foundation (a `.tbd` is enough), else its initializer runs first and `malloc` recurses.  Every ssh uses `-o BatchMode=yes`.

### Fixed (each one stopped the Finder)
* The classes NSXPC decodes did not adopt `NSSecureCoding` / `NSCopying` (`NSURL` in the first LaunchServices reply: exception).
* `__NSCFNumber` / `__NSCFBoolean` had few getters: under Foundation's abstract `NSNumber` a getter recursed for ever.
* `CFRunLoopRunInModeWithOptions` was a stub: the main loop span at 100 % CPU.  Read from the running Mac library: the options' bit 0 is
  `returnAfterSourceHandled` (`CFRunLoopRunSpecific` passes `flag ? 1 : 0`).
* `_CFRuntimeBridgeClasses`, `__CFRunLoopSetOptions`, `-[NSEnumerator allObjects]`, `_CFURLCopyResourcePropertyValuesAndFlags`.  Stubs: 201 -> 197.

### Where it stops
The Finder reaches `-[NSApplication run]` and idles, with no desktop icons and no menu bar.  With Apple's library the open-application Apple
event arrives (`_DPSNextEvent` -> `AEProcessAppleEvent` -> `-[NSApplication _handleAEOpenEvent:]` -> `didFinishLaunching`); with ours it never
does, so launching never finishes.  The launchservicesd XPC traffic up to that point is the same with both.  Next: find who builds and sends
that event (interpose `AECreateAppleEvent` / `AESendMessage`, or watch the AE Mach port).  The Dock was not tried.

### Also open
* Methods and protocols seen at run time (responds-to comparison against the Mac's library on the image): Foundation-facing concrete classes
  (`__NSArrayI`, `__NSDictionaryM` ...) do not exist in ours; `NSSharedKeySet` / `NSSharedKeyDictionary` missing.
* Not done: bookmark resolution, `-[__NSCFString getCString:maxLength:encoding:]` (inherited from Foundation today).

## Round 14 (2026-12-25): CoreFoundation in a root without the Mac cache

**Its parity numbers are wrong** (see round 15): the programs ran on the lab VM with `kern.darwinator.use_cache=1`, which serves the shared cache
inside a chroot too, so what was measured was Apple's CoreFoundation.  The run loop finding stands.

Root: libsystem `tools/full.sh`, ICU, our CoreFoundation built as `iso/build.sh` builds it for the system root; `use_cache=0`, no file of Apple's.
Programs: `tests/parity` as CI builds them on macOS (artifact `parity-apple-plain`).

* Same output as Apple's: types 92/92, collections 40/40, URLs 43/43, private interfaces 86/86 and 15/15, encodings 660/663, enc8 77/77,
  files 10/10, classes 352/352, spi3 80/81, bundle 15/16, dates 33/34, urlspi 42/43, urlres 13/14, spi2 161/171.
* The run loop never returned (`run.block`): a darwinator fault, not ours.  Deadlines were measured with `nanouptime`, a program's
  `mach_absolute_time` reads the TSC through the comm page; after 9 h the two were 634 us apart, the run loop's timeout message came early and
  CoreFoundation then sleeps for ever (Apple's code, it trusts the kernel).  Fixed in darwinator d98794f (`tests/c/earlytimer.c` fails on the
  old module, passes with the new one).  With it `runloop` differs from Apple's only in `CFMessagePort` remote (no launchd in the chroot).
* `strings` and `spi3` need `/usr/share/langid` (an assertion in `LanguageIdentifier.c` without it); the image has it at `/`, a chroot does not.
  With it: strings 86/95 (character sets and ICU data differ).
* Host differences: `urlenum` order (APFS returns names sorted, UFS does not), number names in Romanian (ICU data), `fileref` (volfs ids).
* Open: `pasteboard` needs our `pboard` under launchd; `CFError` descriptions of the Cocoa domain have no `.strings` files here, so the text is
  the fallback with a literal `\U2019`; `NSURL` hidden flag (`urlres` "ns hidden").

## Round 15 (2026-12-25): the first real run without the cache

Private VM, `kern.darwinator.use_cache=0`; root = libsystem `tools/full.sh`, ICU, our CoreFoundation, an empty `Foundation` dylib (the upward
link needs a file), a private launchd with notifyd, distnoted, cfprefsd, opendirectoryd (cfprefsd needs the user lookup) and `pboard`.
**Always check `sysctl kern.darwinator.use_cache` is 0 before a no-cache measurement.**

* Fixed: any message to a block crashed (no block classes without the cache: `CFError` in the POSIX domain was enough).  CoreFoundation now
  builds them in libclosure's arrays, as Apple's `___CFMakeNSBlockClasses` does.
* Fixed: names of the encodings 0x29, 0x631, 0xc01.
* Added: `resources/` (Info.plist, `en.lproj/Error.strings`, our text), put in `OUT/Resources` by `build.py`, installed by `iso/build.sh`.
* Works: pasteboard through our `pboard` under launchd (202 of 207; the other five are calls macOS 15, the reference of the CI artifact, lacks).
* Lines as the reference (macOS 15, CI artifact): types 88/92, strings 86/95, plist 24/27, collections 39/40, dates 32/34, URLs 43/43, run loop
  38/38, bundle 16/16, spi 86/86, urlenum 55/97 (UFS order), files 10/10, encodings 579/663 (Mac Japanese, Chinese, Korean ... as before),
  enc8 77/77, spi2 157/171 (differences: macOS 15 lacks the calls, or formats strings otherwise), urlspi 43/43, spi3 80/81, spi4 15/15.
* Open: `urlres` and `classes` need Foundation (not in this root); resource values, the hidden flag and bookmarks of file URLs are
  `CoreServicesInternal`'s work and nothing provides that library without the cache (`fileref` 3/15, partly the `/tmp` link and file numbers);
  the texts of Cocoa domain errors are Foundation's; the "open" event still does not reach the Finder (not looked at in this round).
* No CI job runs the no-cache root yet.
