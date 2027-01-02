# Foundation: the classes (point 13 of [LIST-18.md](LIST-18.md))

State on 2026-12-30. The C functions and constants are in [FOUNDATION-FUNCTIONS.md](FOUNDATION-FUNCTIONS.md); this file
is about `Foundation.framework` with its classes. **It is not in the image and the image default is unchanged.**

## What is imported
Static count over 261 programs (system applications and CoreServices agents) and the 1899 frameworks their load
commands reach (`Foundation/tools/measure`):

* 231 classes are imported from Foundation (146 of them by programs);
* 4490 methods of those classes have their selector referenced (3383 by programs): an upper bound, selectors are not
  tied to a class statically;
* 2384 other symbols (1856 by programs), mostly the Swift overlay (`_$s10Foundation...`).

## What was reused
| candidate (each with our CoreFoundation) | classes of the 231 | methods of the 4490 | weighted by programs |
|---|---|---|---|
| our CoreFoundation alone | 10 | 179 | 6.6 % |
| ravynOS Foundation (Cocotron, MIT) | 71 | 1799 | 39.1 % |
| reef-frameworks' binary Foundation | 144 | 3049 | 70.7 % |
| **darling-foundation (LGPL-2.1)** | 207 | 3372 | 75.1 % |

darling-foundation was taken: most classes, source, actively kept. swift-corelibs-foundation is Swift classes, not
Objective-C `NS*` classes, so it is a reference only. It sits unmodified in `upstream/darling-foundation` except the
files listed in `PROVENANCE.md`; our code is in `ours/port`.

## How it is built
`python3 tools/build.py OUT --cf <CoreFoundation>` (macOS): the framework on top of our CoreFoundation in its
`-foundation` variant (`-DPEAR_APPLE_FOUNDATION`), which leaves to Foundation the classes Apple's Foundation defines.
`ours/port` adds NSUserDefaults (a category over CoreFoundation's preferences), the bridging of calendar and date
objects, a few methods programs' startup needs, and the headers darling-foundation expects.

## Checked
`tests/parity` runs one program with Apple's frameworks and again with ours (`DYLD_FRAMEWORK_PATH`), two programs (Objective-C and Swift). CI: `.github/workflows/port.yml`.

| where | equal | the rest |
|---|---|---|
| macOS 26 (Mac VM) | 500 of 503 (Objective-C and Swift lines) | 3 lines of error texts: `NSCocoaErrorDescriptions.m` and one coding error deliberately use their own wording, not Apple's |
| pearOS VM (our dyld and lower layers, `use_cache=0` chroot, `--no-swift`, Objective-C lines) | 359 of 379 | 2 error texts; 13 preferences lines (no `cfprefsd` in the chroot); 3 lines that print pointer values; the content type of a file and Finder (neither in the chroot); the program directory name |

A keyed archive has the same XML property list as Apple's and each side reads the other's; only the binary plist
differs in size. Time zones need `zoneinfo` in the root.

A run-time check (`tools/measure/responds.m`) finds 4071 of the 4490 imported methods (95.3 % weighted by programs;
Apple's answers all 4490).

## Swift overlay
`upstream/swift-foundation-overlay` is the Objective-C overlay of Foundation from Swift 5.3 (Apache-2.0), built into
the framework, so the `_$s10Foundation...` symbols of that generation are there. Newer Swift API comes from
swift-foundation 6.3.3 and swift-collections 1.1.6 (both Apache-2.0, `upstream/`, see PROVENANCE.md) and from
`ours/port/swift`:

* `AttributedString` and `AttributeScopes.FoundationAttributes`, over swift-collections' rope, with the conversions to
  and from `NSAttributedString` and `Codable`. Markdown parsing over libcmark-gfm (the library
  Apple's Foundation links), with `PresentationIntent`, `MarkdownSourcePosition` and `InflectionAlternative`. Not
  there: the AssumedFallbackInflection attribute.
* `Predicate` and its expressions; `Morphology` and `InflectionRule` (ours: values and coded form observed on macOS).
* `LocalizedStringResource` (its coded form is our own, not compared), `FormatStyle`, `FormatStyleCapitalizationContext`,
  `Date.ISO8601FormatStyle` (formatting), `Locale.Language` and its parts, `Locale.preferredLocales`, `URL(filePath:)`,
  `URL` parts with `percentEncoded`, `String(localized:)`.

`tests/parity/swift_parity.swift` runs with both frameworks. The Swift half is compiled for macOS 26 and needs the
Swift 6.3 SDK (CI runs on `macos-26-intel`). Mac parity (both programs): 1051 of 1054 lines
equal (the three: error texts of our own).

## NSXPCConnection with macOS's services
`uttype` asks `lsd` and gets Apple's answer. What that took: `bplist17` from the first message, the method signature in
the compiler's form (`v24@0:8@?16`), `bplist17`'s string back-references (marker `0x8N` and the offset of the first
copy), `_setTargetUserIdentifier:`. The first message is byte for byte Apple's.

Build options of `tools/build.py`:

| option | what it adds or removes | why it is an option |
|---|---|---|
| `--apple-reexports` | re-exports of CoreAutoLayout, CFNetwork and CoreServices symbols, as Apple's Foundation has (`ours/port/reexport`) | pearOS's libraries do not export all of them yet and dyld then refuses the framework. With it macOS warns that NSHost and NSNetService are both in CFNetwork and here |
| `--combine` | the Combine conformances of the overlay | pearOS's Combine loads a `libswiftFoundation` that needs more of Foundation |
| `--no-swift` | leaves the overlay out | for a pearOS root, see below |

**The overlay does not load on pearOS yet** (checked 2027-01-01 on the reef lab root).  macOS 26.7.2's
`/usr/lib/swift/libswiftFoundation.dylib` is a stub that re-exports Foundation and exports two version symbols;
`tools/build.py` now builds the same (`OUT/usr/lib/swift/`), so the old overlay's `_NSFormatList` and
`_NSFormatNumberWithSkeleton` are not needed.  With it, dyld then needs `NSURLSession` from CFNetwork.  `libcoretls` is built now
(thirdparty/cache-libs) and the string functions of the overlay ran with CFNetwork, Security and lab stand-ins: see
SYSTEMCONFIGURATION.md "On a root without Apple's shared cache" for what is still missing.  An
AppKit window in that root does not open either: reef's AppKit binds `NSString` to CoreFoundation, where our
CoreFoundation does not have it (on macOS it is Foundation's).

## What Finder's frameworks import (2027-01-01)
The 23 Objective-C and 48 Swift symbols are there: `URL.appending(path:/component:/queryItems:)`, `temporaryDirectory`,
`cachesDirectory`, `UUID: Comparable`, `ParseStrategy`, `ByteCountFormatStyle`, `Date.ComponentsFormatStyle`, coding
with configuration (JSON), `NSCoder` typed arrays and dictionaries, the throwing `FileHandle` calls,
`URLSession.data(for:)`, `FilePath(URL)`, `PredicateCodableConfiguration` (decoding an archived predicate throws), the
KVC lookup functions and a few C functions (the errno to Cocoa error table is Apple's).  Classes that only have to exist
are empty; `_NSKeyValueCreateImplicitObservationInfo` raises (not done).  Parity of the new lines with macOS: 80/80 Swift,
26/26 Objective-C.

Finder now gets to "Finished initializing Desktop" and then crashes while the Swift runtime searches conformances:
SwiftUICore, SwiftData, AppIntents, ToolKit and VisualLookUp refer to type descriptors of the whole FormatStyle family
(`Date.FormatStyle` and its relatives, `Duration` and number styles, `Calendar.RecurrenceRule`, Locale components,
`DiscreteFormatStyle`, `ParseableFormatStyle`).  They are swift-foundation 6.3.3's (2027-01-01), over the overlay's
`Calendar` and `Locale`; 199 parity lines equal macOS 26.7.2.  Also added: asynchronous bytes and lines, predicate
evaluation and localized comparison, measurement unit usage.  No marker slot is left among the shared cache images
Finder loads (`tools/measure/slots.c` finds the slots that hold `0xbad4007`).  Not done: preference overrides of the
locale (`force24Hour` and relatives answer nil), `URLSession.AsyncBytes` reads the whole response first.

Behaviour found while bringing Finder up, as macOS does:
* NSXPCCoder sends data longer than 65525 bytes out of line (`NS.xpcdata`); ours decoded Apple's large data as empty.
* `NSPredicate` has the operators `UTI-EQUALS` and `UTI-CONFORMS-TO`.
* `NSFullUserName` is the account's full name.

## Running programs (Mac VM, `DYLD_FRAMEWORK_PATH`, built with `--apple-reexports`)
* All imported symbols are present for 122 of 246 measured programs that link Foundation (76 before the overlay).
* Command line tools: 34 of 41 cases give Apple's output. The rest: `defaults delete` (preference SPI of our
  CoreFoundation), `textutil` text and info (the HTML reader's XPC service), `sips -g all` (crash, not analysed),
  `osascript` twice (no scripting component), `system_profiler` (our
  CoreFoundation's version dictionary has no `ShortVersionString`).
* Applications: **TextEdit shows its window and takes typing** with our Foundation (first program that does). The
  typed sentence is read back by accessibility, no exception with `-NSApplicationCrashOnExceptions YES`, and the window
  looks the same as with Apple's Foundation.
  * What the window took, one failure at a time: the sort comparators and notification messages of swift-foundation
    (Swift metadata AppKit names), `NSOrthography` C functions, `NSXPCEncoder` begin/finish (byte for byte), automatic
    termination, the pre-10.6 property list methods, the volume URL and name of `NSURL`, a notification pool that does
    not keep notes alive (`-[NSSet anyObject]` of CoreFoundation does), `NSExtension` discovery (no `pkd` on pearOS: no
    extension is ever found) and the private `NSXPCConnection` methods ViewBridge sends.
  * What typing took: the private delegate of `NSXPCConnection` (`connection:handleInvocation:isReply:`, with which
    ViewBridge moves replies to the main thread; the delegate retains the arguments, Foundation does not),
    `NSTextCheckingKeyEvent`, `NSSimpleOrthography` (an orthography that is only its 32 flags), the text checking result
    family (`NSSubstitutionCheckingResult`, correction alternatives, completion results, coding), private attributed
    string methods, timers made with a target or a block (every one raised: the abstract `NSTimer` initialisers were
    inherited instead of replaced), and `edited:range:changeInLength:`: `NSConcreteMutableAttributedString` must report
    every change through it (mask 1 attributes, 2 characters, 3 attributed replacement), because UIFoundation's
    subclass hands it to the text storage. Without it the insertion point stays at 0 and text comes out reversed.
  * Technique for such silent differences: `instrumentObjcMessageSends` around one action with both frameworks and a
    diff of `/tmp/msgSends-<pid>`.
  * `tests/programs/attributed_window.swift` (a SwiftUI window with a styled `AttributedString`) was not retried: it
    stopped on a Foundation type looked up by name (the format styles among others).

  A test that only looks after 10 seconds reports a crashed application as running: check for a window.
  Scripts in the agent's folder: `whosym.py` names the missing symbol behind a call to `0xbad4007`.

## A window on pearOS (dv26, 2027-01-01)
The `win` program of `open` shows its window with our Foundation and CoreFoundation over `/open/AppKit` and our
UIFoundation (`DYLD_FRAMEWORK_PATH`, frameworks of the image hidden under a tmpfs), the same pixels as with the
Foundation of the shared cache.  Done at the login window: `loginwindow` closed after stopping the boot script that
restarts it.  A failure after a login on the size of `NSConcreteTextStorage` (also with the cache's Foundation) was
not reproduced the same day: after `login.py`, `win` stays up and draws its window with either Foundation.  Cause of
the first failure unknown.

## More applications (Mac VM, our Foundation and CoreFoundation)
| application | state |
|---|---|
| TextEdit | window, typing, saves an RTF document (the title becomes the file name), quits, opens it again with its text |
| Stickies | runs, both default notes, menus. One AppKit layout exception seen once, not on the next run |
| Preview | runs and opens an image, window as with Apple's |
| Finder | as Apple's: desktop, icons, menus, no alert, full Trash |
| Console | window as Apple's; after Cmd-Q ours exits, Apple's copy stays |
| Terminal | window with a shell, menus, quits |
| Disk Utility | window, disks and figures as Apple's, the capacity box too |
| System Settings | the original binary opens General as with Apple's. Open: "Menu Bar" sorts at its old name and the "Siri" row is not in its place in the sidebar; two `setTitleWithMnemonic:` assertions in the log that Apple's does not print |
| Calculator, Notes | not started: missing Swift symbols of the same families |

* Finder took: `NSSearchPathForDirectoriesInDomains` with the directories of the home folder (103) and the Trash (102),
  and `URLForDirectory:NSTrashDirectory` for the system volume (`ours/functions/src/NSSearchPaths.m`).
* Terminal took: `-[NSKeyedUnarchiver _currentUniqueIdentifier]`; an observed `NSURL` keeps its class (ours is a
  CFURL: with a swapped class CoreFoundation and Foundation call each other until the stack ends).
* System Settings took: `String.LocalizationOptions` with `_localization`, `-[NSXPCListener _setQueue:]`.
* Disk Utility took: `_mayDecorateAttributedStringForObjectValue:` and `_cacheGenerationCount` of formatters.
* Disk Utility's capacity box: `NSByteCountFormatter` archives (its formatter comes from the nib).
* System Settings' original binary took: Markdown parsing; immutable CF collections that are no kind of the mutable
  classes (`CSSearchableItemAttributeSet` keeps a dictionary that passes the test as its mutable storage, then raises
  inside a Swift job, which leaves the Swift runtime's current executor dangling: the crash shows up later, in an
  unrelated `MainActor` check); plural variants of `.stringsdict` entries (CoreFoundation).
* Since macOS 10.13 observers left on a deallocated object are dropped silently; only a class with its own
  `observationInfo` accessors raises.
* Saving took: the coordination methods of `NSFileCoordinator` NSDocument calls, the sudden termination methods,
  `NSData` growth as Apple's, back-references in XPC collections, file wrapper internals, and error domains that are
  constant strings (CoreFoundation).
* Preview took: a subclass of a mutable collection (`AKSparseMutableControllerArray`) is made through
  `initWithCapacity:` and filled through its primitives by the inherited initializers (CoreFoundation).
* A `0xbad4007` address in a crash is a symbol a shared cache image uses and ours does not export. For applications
  check the imports of every loaded image (`dyld_info -imports`), not only the program's.

`tools/measure/categories.m dump all` lists every method Apple's Foundation implements; `check` says which ones ours
does not answer (4504 of 13836, most of them private and in classes nothing on the system asks for).

## Gaps closed on 2027-01-02 (imports of the shipped programs)
Measured against macOS 26.7.2: the import tables of 2164 programs (1075 of them use Foundation) and of the 2885
shared cache images that do.  "Methods" is an upper bound: a selector counts when an image that imports the class
references it.

| | before | after |
|---|---|---|
| imported symbols that ours does not export (of 3043) | 107 | 24 (5 Swift, 12 classes, 7 other) |
| programs with every imported symbol (of 1075) | 1014 | 1069 |
| cache images with every imported symbol (of 2885) | 2860 | 2873 |
| Apple's exports that ours has (of 15511) | 13094 | 13372 |
| referenced methods not answered, public / private | 146 / 61 | 107 / 60 |
| parity on the Mac VM, equal lines | 1051 of 1054 | 1194 of 1202 |

On the pearOS lab root (`--no-swift`, Objective-C lines): 516 of 673.  The rest are preferences (no `cfprefsd` in the
chroot), Markdown (`None`: its parser is in the overlay), the home and program directories of the chroot, and pointer
values.

Differences that remain on purpose or are not done:

* `PredicateCodableConfiguration`: decoding a `Predicate` throws; `NSPredicate(Predicate)` is not there.
* `JSONDecoder.allowsJSON5`, `URLSession.AsyncBytes.task` are not there; `URL.resourceBytes` and
  `URLSession.AsyncBytes` read the whole resource before the first element.
* `AttributedString(localized:including:)` keeps every attribute; the scope does not filter.
* The coded form of `LocalizedStringResource` is our own.  `Locale.current` codes as a fixed locale, without the
  `preferences` macOS adds.
* `-[NSThread runLoop]` answers only for the current and the main thread.
* `Measurement.FormatStyle` takes ICU units from our table (a program's own unit prints number and symbol).
* `NSItemProvider`, `NSFileWrapper`, `NSAppleEventDescriptor`, `NSExtensionItem` do not adopt `NSSecureCoding`.
* `-[NSNumber redactedDescription]` and `-[NSError redactedDescription]` are the description (what was observed).
* `NSUserActivity.contentType` is the attribute set's.

Classes still missing: `NSFileAccessArbiter`, `NSFileProviderKernelMaterializationInfo`,
`NSScriptEnumerationDescription`, `NSFileProviderMovingResponse`, `NSFileProvidingInfo`, `NSFileProvidingResponse`,
`NSMessagePortNameServer`, `NSObservationTransformer`.

## Not done
* `.stringsdict` width variants (`NSStringVariableWidthRuleType`); JSONEncoder's `.sortedKeys` sorts digits
  numerically, Apple's encoder by characters.
* The rest of the newer Swift-native Foundation API (`_NSFormatList`,
  `_NSFormatNumberWithSkeleton`, ...): what stands between a SwiftUI program and its window.
* 419 of 4490 imported methods (95.3 % found, weighted by programs) and some absent classes.
* NSXPCConnection beyond what `lsd` exercised (the HTML reader's service of `textutil` still breaks off).
* NSURL loading (CFNetwork's part).
* Behaviour of most methods is upstream's and not compared with Apple's.
* Methods that are CoreFoundation's on macOS and missing in ours are added in `ours/port` for now.
* x86_64 only.
