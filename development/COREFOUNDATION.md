# CoreFoundation of our own

Repository `CoreFoundation`. The goal is to replace Apple's CoreFoundation (names, install path, exports, behaviour).
**The desktop and the daemons use ours by default** (`wsbsd_corefoundation="own"`, since 2026-12-30; no image has been
built with that default yet). `iso/build.sh` builds it into `/usr/local/lib/pear-corefoundation`; `wsbsd_macdeps` falls
back to the cache's when `dyldcheck` does not load it.

## Source

The 6.0 base of swift-corelibs-foundation, Apple's CF files for Mach ports, message ports and XML (APSL), and our own
`src/` (BSD-2-Clause) written from observed or decompiled behaviour.

```sh
CC=/usr/local/llvm21/bin/clang python3 tools/build.py OUT --apple-branches --work /path/oss --cflag -DPEAR_APPLE_FOUNDATION
DYLD_FRAMEWORK_PATH=DIR program        # DIR holds CoreFoundation.framework/Versions/A/CoreFoundation
```

`-DPEAR_APPLE_FOUNDATION` leaves out the classes that Apple's Foundation also defines. `PEAR_CF_TRACE=1` prints
`cf-stub: NAME` on the first call of each stub (a name of Apple's CF that nothing defines; it returns 0).

## What is done

* **Strings:** tagged pointer strings (Apple's encoding), format functions with Apple's argument lists, format
  validation, 19 eight-bit encodings from the Unicode Consortium tables, ICU names for CF's encodings, the maximum size
  table, accent dropping and replacement per UTF-16 unit where macOS does it.
* **Collections:** NSArray, NSSet, NSDictionary and mutable classes, NSOrderedSet, block classes, tagged numbers,
  NSMethodSignature in Apple's record layout.
* **Calendar, locale, time zone:** NSCalendar, NSDateComponents, NSLocale, NSTimeZone. On a Mac these CF calls are
  answered by Foundation's Swift objects; ours answers CF objects.
* **Notification centres** (`CFPearNotificationCenter.c`): local, Darwin (`notify(3)`) and distributed (distnoted's XPC
  messages), for CF and Foundation.
* **Preferences** (`CFPearPreferences.c`): a client of `cfprefsd` with Apple's messages: sources, shared memory
  counters, search list, volatile domains, suites, KVO across processes. For any user Apple sends
  `CFPreferencesIsByHost` true, and cfprefsd answers "Domain not found" without it.
* **Pasteboard** (`CFPearPasteboard.c`): the 35 `CFPasteboard*` calls, a client of `pboard`. Errors: -2 current
  generation not allowed, -5 no daemon, -6 stale, -7 not owner, -8 item, -9 flavor, -11 nothing promised, -19 generation
  property after entries, -21 not entitled. 207 test lines are the same for all four client and daemon pairs.
* **URLs:** enumerator (`CFURLEnumerator.c`), promised files, security scope data, file reference URLs
  (`file:///.file/id=<volume>.<file>`; macOS writes volume 6571367 for the startup disk), resource values through
  CoreServicesInternal.
* **Run loop** modes and options (bit 0 = `returnAfterSourceHandled`), `CFServiceController`, volume observer, bidi,
  predicate policy (tables generated from a Mac).
* The names that Apple's Foundation and AppKit import are all real, none is a stub.
* `resources/`: Info.plist and `Error.strings` (our texts).

## Test results

`tests/parity` runs the same Mach-O program with Apple's library and ours and compares lines; CI `parity` builds ours on
FreeBSD and runs both on a macOS runner.

* Ours in place of Apple's under darwinator: `foundation_test` (NSUserDefaults, CFPreferences, NSXPCConnection),
  `defaults`, `plutil` (111 of 112 lines; an apostrophe is escaped differently in one error text) and the notification
  and collection tests give Apple's output. `tests/notify/kvo.m` matches macOS 26.7.2.
* `tests/parity/classes.m` 352 of 352; `enc8` 77 of 77; `spi3`, `spi4` match the Mac.
* Without the Mac cache (`kern.darwinator.use_cache=0`, root of libsystem `tools/full.sh`, ICU, our CF, a private
  launchd with notifyd, distnoted, cfprefsd, opendirectoryd, pboard; reference macOS 15): types 88/92, strings 86/95,
  plist 24/27, collections 39/40, dates 32/34, URLs 43/43, run loop 38/38, bundle 16/16, encodings 579/663, pasteboard
  202/207. Check the sysctl is 0 before such a run: otherwise a chroot still gets Apple's library from the cache.
  `/usr/share/langid` must be present. No CI job runs this.

## Not done

1. A built image with the default `own`: the booted-desktop runs below put ours in place by hand.
2. 133 stubs (`tools/build.py`, was 197). No process called one in a traced login and desktop session (`PEAR_CF_TRACE=1`).
   18 are imported by a binary of macOS 26.7.2; most importers: statistical writing directions (5: CoreText, SwiftUICore,
   TextInput, UIFoundation, UIKitCore), tokenizer (3). Stubs that Apple's libraries import and that are still stubs: the server side
   of Apple's daemons (notification registrar, preferences daemon, pasteboard store; pearOS has its own daemons),
   `_CFStringTokenizer*` (forwards to CoreNLP, which nothing provides), statistical writing directions, the raw bidi
   algorithm, hyphenation points, the paste verification token.
3. Methods of Apple's CF classes: about 1300 of 2569 are missing by name (`tests/parity/methods.c` lists them), mostly
   private classes (preferences daemon, pasteboard store, concrete `__NSArrayM`-like classes whose work our classes do).
   With Foundation loaded, about 110 are not answered by any superclass, nearly all private.
4. Resolving a bookmark. Without the cache, resource values, the hidden flag and bookmarks of file URLs need
   CoreServicesInternal, which nothing provides.
5. Encodings: 13 of 663 parity lines still differ (Mac Tibetan lossy text; the names of Shift JIS X0213 and GBK;
   Korean 0x840, HZ and ISO 2022 details).
6. Lossy conversion writes two `?` for an emoji in some eight-bit encodings where macOS writes one.
7. `_CFStringValidateFormat` rejects two format pairs Apple accepts.
8. Cloud and managed preference sources, sandbox containers, pasteboard approval dialogs and universal clipboard.
9. Error texts of the Cocoa domain are Foundation's.
10. arm64 is not tested.

## Round of 2026-12-29 (branch `feat/cf-finish`)

Added, each compared with macOS 26.7.2 by `tests/parity/spi5` to `spi9` (all lines the same): promise names, protected
folders, URL property lists, XPC, ports, bidi classes; preferences read-only and direct mode, managed domains,
application map, containers; bundle privates and the `plst` resource; recursive run loop observers; notification session
reset; `_CFStringCompareForHFS` (table from apple-oss-distributions/hfs, `upstream/hfs`); editing and equality of CF
mutable attributed strings, `-[NSCache allObjects]`, `+[NSData supportsSecureCoding]`, shared key sets (ours do not share
key storage). Whole parity run on the Mac: 2276 of 2388 lines, no program lower than before.

On FreeBSD (darwinator with `kern.darwinator.dyld=1`, Mac cache, ours through `DYLD_FRAMEWORK_PATH`, no daemons): `spi8`
7/7 and `spi9` 12/12 as the Mac, `spi5` 87/88 (`CFLogTest` has no log folder), `types` as on the Mac; `spi6` needs
`cfprefsd`, `spi7` needs `Finder.app` (it crashes with Apple's CoreFoundation there too).

The hang of an Apple client at the first pasteboard `SetData` is not a CoreFoundation fault: it waits for
`com.apple.lsd.mapdb`, and the image has the `lsd` job.

## Apple's applications on ours (2026-12-29, Mac VM, macOS 26.7.2)

Apple's Finder and Dock (their launchd jobs), copies of TextEdit and Calculator opened by LaunchServices, and a small
Cocoa application (`tests/launch`, CI step "Cocoa launch") run with ours through `DYLD_FRAMEWORK_PATH`. Finder shows
windows, the Dock its tiles. What was missing, each now compared with Apple's by `tests/parity/spi10.m`:

| Symptom | Cause |
|---|---|
| Never `didFinishLaunching` when opened by LaunchServices | `CFRunLoopGetRunOptions` was a stub; AppKit counts pending events only when the run has option 2 |
| NSRunLoop methods of Foundation read missing ivars | `_CFRunLoopGet2` must ask Foundation (`+[NSRunLoop _new:]`); Apple's ivar layout |
| Crash in a weak map table (fonts) | freed CF objects kept weak references (`objc_destructInstance`) |
| TextEdit crash on an XPC thread | `__NSMakeSpecialForwardingCaptureBlock` returns a retained block, not autoreleased |
| Associated objects of blocks never freed | libclosure's destructor is registered by CoreFoundation (`_Block_use_RR2`) |
| System strings show their keys | strings of system frameworks are in `<table>.loctable` |
| Calculator crash in libFontParser | looking up NULL in a dictionary of CF keys answers NULL |
| Frameworks of the shared cache cannot be loaded | no executable file on disk: `dlopen_preflight` |

To run Apple's Dock or Finder on ours (SIP off, AMFI relaxed): `sudo launchctl debug gui/501/com.apple.Dock.agent
--environment DYLD_FRAMEWORK_PATH=<dir>` in the background (it waits), then `launchctl kickstart -k` the same job; the
setting is for one start. `vmmap` (root) shows which CoreFoundation is mapped.

To find an over-release that `NSZombieEnabled` and lldb do not show (it did not happen under a debugger): an inserted
library that interposes `free`, keeps a ring of (pointer, backtrace) and reports on SIGSEGV, with `libgmalloc`.

## Booted pearOS on ours (2026-12-29, FreeBSD VM, dv26 image with the Mac cache disk)

The Foundation variant through `DYLD_FRAMEWORK_PATH`, set before login in the launch agents of the session and in
`wsbsd_macstack`. 43 processes of the session map it (launchd jobs of the stack, Dock, Finder, SystemUIServer,
ControlCenter, NotificationCenter, Spotlight, WindowManager, cfprefsd, lsd, pboard); the GNUstep ELF programs and
`/usr/libexec/launchd` do not. Menu bar, desktop icons, Dock, widgets, a Finder folder window, System Settings, Notes,
TextEdit (opening a text file), Contacts, Reminders, Maps, FakeTime, Pames.

Found and fixed there:

| Symptom | Cause |
|---|---|
| `pboard` loops on a missing symbol | `__CFPBStart`, `__CFPasteboardStartServicingConnection`, `_CFPasteboardServerQueue`: the Mac's `/usr/libexec/pboard` is a small program over these. The protocol core moved here from `d` (`CFPearPasteboardCore.c`) |
| TextEdit dies opening a file (nil URL in the spell checker) | `/System/Library/LinguisticData/Latn` and `Cyrl` were empty. Apple's word tokenizer returns no words without ICU data, so AppKit never read them; ours does. macdeps now copies them, as on a Mac |
| TextEdit dies closing a window | `-[__NSCFDictionary enumerateKeysAndObjectsUsingBlock:]` retained the keys; AppKit's drag manager keeps window numbers as keys |
| TextEdit dies saving (`enumerateAttributesInRange:...` not recognised) | `__NSCFAttributedString` was under `NSObject`; it goes under Foundation's `NSMutableAttributedString`, set at load |
| The open and save panel service asserts (`unable to obtain dictionary`) | `NSArgumentDomain` (from the command line) and `NSRegistrationDomain` did not exist until something was put in them |
| The quicklook thumbnail agent dies in `-[NSMachPort init]` | `CFMachPort` is an `NSMachPort` on a Mac, and Foundation counts plain ones through two methods of CoreFoundation's |

Methods of Apple's CoreFoundation that classes of ours still do not answer (dumped on the Mac, asked under ours; the
private CF and preferences classes aside): `NSException ...osLogPack:size:`, `NSFileSecurity` coding, `NSInvocation
invokeSuper`/`copyWithZone:`, `-[NSBlock performAfterDelay:]`, `-[NSDateComponents _initWithCFDateComponents:]`,
`NSSharedKeySet` (21), a few `_mutate`.

Control with Apple's CoreFoundation on the same VM and steps: TextEdit stays "Not Saved" after command-S and the
open panel service dies in `DesktopServicesPriv` (`TNode::GetPath`) there too. Both are pearOS gaps.

Last full run (CoreFoundation c95afcb): 52 processes on ours, the only deaths the open panel service and
`WindowManager` once (a trap in libdispatch disposing a queue; launchd restarted it). `WindowManager` had not died in
the earlier runs; the cause is not known.

### 2026-12-30

Verified on the desktop: TextEdit opens a file from the desktop; Select All, Copy, New, Paste; another process reads the
pasteboard and writes text that TextEdit pastes; Finder copies and pastes a file; a Finder window and System Settings open.
The only death was the open panel service, which dies with Apple's library too.

| Symptom | Cause |
|---|---|
| Copy left an empty pasteboard in every application | `CFPasteboardBeginGeneration` answers two words, {error, generation}; AppKit writes with the second. Ours answered one (`tests/parity/spi12.c`) |
| US English, week from Sunday, no preferences | the locale did not read the user's preferences, and CF's own registration domain (`AppleLocale` `en_001`, `AppleLanguages` `("en-001")`, `NSLanguages`, `NSInterfaceStyle` `macintosh`) was missing (`spi11.c`) |

`runningboardd` passes `DYLD_FRAMEWORK_PATH` on to the applications it launches. The `WindowManager` trap did not come
back in any later boot. Time zone name on pearOS: ours `UTC`, Apple's `GMT`. Command-key chords sent over VNC reach
neither library's session, so menus were used. A dyld cache in the VM is slid: symbolicate with the VM's own `.map`.
For a crash on a workqueue thread use DTrace (`fbt::trapsignal:entry` and `ustack`).

Method notes: ELF libraries at framework paths (the GNUstep ones) must be moved away once any
`DYLD_FRAMEWORK_PATH` is set; do not restart WindowServer in place; a program started by hand over ssh is in another
bootstrap namespace and hangs in `bootstrap_look_up`. The login window takes the keyboard only now and then, with
either CoreFoundation.

### 2027-01-01 (merged to main)

| Difference or symptom | Change |
|---|---|
| Time zone name `UTC` (Apple: `GMT`) | `UTC` is the zone `GMT`; `GMT`/`UTC` with an offset are fixed zones; `TZ` is read when the system zone is made (`tests/parity/tzname.c`) |
| `iconservicesagent` aborts in `CGImageSourceCopyProperties` | ImageIO (`IIODictionaryIsMutable`) accepts the class names `__NSDictionaryI` and `__NSDictionaryM` and aborts on another. Dictionaries and arrays that retain CF objects now have the classes `__NSDictionaryI/M` and `__NSArrayI/M` (`tests/parity/cls.c`). Still different: Apple gives `__NSDictionary0`/`__NSArray0` for some empty ones, and a tagged date |
| Finder dies at Go to Folder (`nil URL argument` in the spell checker) | not CoreFoundation: AppKit's `Resources/*.data` were not copied by macdeps |
| Names Apple's libraries import | tokenizer locale and languages, all hyphenation places (answers "unknown"), `CFUniCharApplyUnicodeBidiAlgorithm` (own UAX 9, `tests/parity/uba.c`) |

Still stubs among the imported names: tokenizer privates that forward to CoreNLP, the server side of Apple's
notification registrar and preferences daemon, the paste verification token.

Parity on the Mac: 3374 of 3509 lines (Foundation variant). The VM takes the Foundation variant
(`CoreFoundation-x86_64-foundation`); the plain one defines `NSString` itself and Dock and `WindowManager` crash-loop on it.
The dv26 image also lacks AppKit's `*.data`, so TextEdit needs them copied in.

Booted VM (dv26, Mac cache disk, 4 GB): Finder, the Dock applications, TextEdit, Preview, Activity Monitor, Audio MIDI Setup, Console,
Digital Color Meter, Grapher, Magnifier and Screenshot open (the Utilities were tried before the collection class change). `Disk Utility` did not open by double click (cause unknown);
`ColorSync Utility` has no executable in the image. With many applications open the 4 GB VM runs out of memory and
processes are killed; close applications between launches. Replace the framework in a running session only by rebooting:
copying over the mapped file kills processes.

### 2027-01-01, second round (main 52afa9d)

| Difference from macOS 26.7.2 | Change |
|---|---|
| Zone names in any spelling were accepted on a case-insensitive disk; `utc` made a zone | A name must be in the zone folder's spelling; `posixrules` and empty path parts are refused |
| With abbreviations, `EST` gave the zone `EST` once that zone had been made | The abbreviation comes first (`America/New_York`) |
| Cocoa domain errors: `(NSCocoaErrorDomain error 3840.)` | Apple registers a callback for the domain that calls the implementation of `-[NSError _retainedUserInfoCallBackForKey:]` (Foundation's texts); ours does the same |
| `-[NSBlock performAfterDelay:]` missing | A global queue of the caller's quality of service, 2 ns at least |

`tests/parity/spi13.c`; the parity job now gives the framework its `Resources`. Parity: 3407 of 3536 lines
(`plist` 27/27, `tzname` 55/55, `spi13` 22/23: `PST` without abbreviations is a zone on macOS, NULL here).

Still different and why: 85 encoding lines (CJK and a few other tables), collection and date descriptions of `types`,
`__NSArray0`/`__NSDictionary0` and the tagged date (3 lines of `cls`, 1 of `collections`), some `spi2` preference value
printing, `pasteboard` entitlement answers; `spi5`, `spi7` and `statdir` compare with a runner that lacks the names.

Stubs: 128, of which binaries of macOS import 13: five `__CFStringTokenizer*` (Apple's are one-line calls of CoreNLP's
`NLStringTokenizer*` on an object CoreFoundation keeps; ours keeps none), six of the notification registrar and
`__CFXPreferencesDaemon_main` (server sides of daemons pearOS has its own of), the paste verification token.

Booted dv26 VM, main 2e23161 plus a control run with the cache's CoreFoundation:

* System Settings opens (General, Appearance). Desktop double click opens a text file in TextEdit; once the window
  was `Untitled` instead of the file.
* **Open gap, ours only:** a double click on an application in a Finder window (`/System/Applications/Utilities`:
  Disk Utility, Console, Activity Monitor) selects it and starts nothing, with no exception, stub hit or crash. With
  the cache's CoreFoundation, Activity Monitor starts from the same window. The cause is not known.
* Seen with ours: `iconservicesagent` dies in `CSStore2::getStringCache` (a null store) and icons stop until Finder is
  restarted; Finder died once in `+[_NSAutomaticFocusRing _invalidateAnimatedRingWithTimer:]`.
* The image's `/System` and `/Users/Shared` are made again at each boot: AppKit's `*.data` and the linguistic data
  have to be copied after **every** reboot, into `Resources` and `Versions/C/Resources`. Without them Finder and
  TextEdit die with signal 10 in libunwind (the spell checker's nil URL exception is not delivered).

### 2027-01-01, third round (main 0e28c52)

| Difference or symptom | Change |
|---|---|
| Double click on an application in a Finder window started nothing | `_NSURLIsApplicationKey` had the text `NSURLIsApplicationKey`, so CoreServicesInternal answered nil. Canonical path, label colour, effective and custom icon keys had wrong texts too. `tests/parity/constants.c` compares the text of every exported string constant with macOS (`constants.txt` names the symbols) |
| Five tokenizer stubs | One call each of CoreNLP's tokenizer, as Apple's: the CF object keeps one `NLStringTokenizer` made at the first private call (`tests/parity/spi15.c`) |
| `CFCopyDescription` and `%@` of arrays, dictionaries and dates | Concrete arrays, dictionaries and dates answer their `-description` |
| EUC-JP converted nothing but ASCII | The `windows-51932` alias opens no converter; the ICU name is used |
| ISO 2022-KR and HZ started with ICU's designation | Removed, as macOS |

Parity on a GitHub Mac runner: 4542 of 4702 lines (Foundation variant). Of the 41 constant lines that differ there,
those seen are names the older runner does not have; on macOS 26.7.2 all string constants matched, and 7 symbols of
Apple's are not exported by ours (`kCFPreferencesSandboxExtensionRead`/`Write`, `__CFPasteboardSetupLock`,
`__CFPBSPSRL`, `__CFPrefsTestingFlags`, `__CFPrefsTestingCloudConfigurationOverrideURL`, `_kCFXNotificationEmptyHandler`).

Booted dv26 VM with darwinator of 6e02e01: double click opens Audio MIDI Setup from a Finder window; a desktop double
click opens `Notes.txt` in TextEdit (the file, not Untitled). Seen once each, not reproduced: Finder SIGSEGV in
libobjc right after Go, Utilities; `iconservicesagent` SIGSEGV at login under `CSStore2::String::Find` (called from
`_LSDatabaseGetStringForCFString`). The focus-ring timer crash was not seen. The open panel service dies in
`DesktopServicesPriv`, as it does with Apple's library.

Still different: Mac Japanese, Chinese, Korean, Tibetan, Keyboard Symbols, Big 5-E, Shift JIS X0213 and Mac Mail Western
encodings; `__NSArray0`/`__NSDictionary0` for empty collections; dates are not tagged (class name and `-hash`).

Test VM: the keyboard of the login window drops keys. `chmod 644` of the loginwindow executable and then ending it
makes the session supervisor sign `alex` in with the GL server (`smbios.system.product=wsbsd-gl`).

### 2027-01-01, fourth round

| Difference | Change (evidence: macOS 26.7.2 Mac VM, CoreFoundation decompiled with Zword) |
|---|---|
| Empty and one-element collections | `__NSArray0`, `__NSDictionary0`, `__NSSingleObjectArrayI`, `__NSSingleEntryDictionaryI` where Apple gives them (`tests/parity/cls2.c`) |
| Dates | `__NSTaggedDate` for the values Apple tags, else `__NSDate`; `distantPast`/`distantFuture` are `NSConstantDate`; `-hash` is the hash of the number |
| CJK and other encodings | `src/CFPearTEC.c`: CarbonCore's Text Encoding Converter (loaded when needed, the `NoInit` entry points) is asked before ICU. For the encodings CF has tables for (`CFStringEncodingConverterFindBootstrap`) a lossy conversion writes one loss byte per UniChar, with no transliteration |
| Seven exported variables missing | Added (`src/CFPearStubs.c`), with Apple's sizes and the two `cfprefsd` sandbox extension strings |

Apple converts the encodings it has tables for with those tables; ours uses the Text Encoding Converter for them too.
Parity on a GitHub Mac runner: 4649 of 4740 lines (Foundation variant), encodings 650/663.

Crash hunting on a dv26 VM (darwinator 6e02e01):

* Open panel: `DesktopServicesPriv` SIGSEGV with Cmd-O in TextEdit. Explained: the test image (dv26, 19 December) makes
  homes without `~/Library/Containers`, so the container root `FINode` has no `TNode` (the 2026-12-31 panel runs made
  the folder by hand). With the folder there a second crash was left (`TNode::RemoveExtendedProperties`, no volume info,
  fault address 0x260): that VM loaded the new `darwinator.ko` from the ESP, which dv26 ignores, so it ran the image's old
  module. With the current module in `/boot/modules` the Open panel works. See [WEBKIT.md](WEBKIT.md), "Open and Save
  panels"; `iso` now makes the folder at every session start.
* `iconservicesagent` under `CSStore2::String::Find`: not seen in 16 logins.
* Finder after Go, Utilities: not seen (one try). `/Applications/Utilities` was not in the image layout (added: `iso` `manifest/layout.txt`).
* `lsd` died with SIGSEGV once in those logins; no stack.

To find the image of a crash address: the shared cache is mapped with a slide (`procstat -v` of any process gives the
start of its first `r-x` mapping of the cache, minus the cache base).

## Traps

* In the 6.0 base nothing called `__CFInitialize` at load on the Mac paths, and `__CFTSDInitialize` made key 0; ours runs
  a constructor at priority 101 and uses the reserved thread-specific slot 55.
* darwinator: a test that resolves a file reference URL after a rename with Apple's CoreFoundation can leave a thread
  looping in `fsgetpath` (`vn_fullpath`) until reboot. Run `tests/parity/fileref.c` there only with an argument
  (`fileref stay`).
* A test harness must stop the `cfprefsd` daemons of earlier private launchds: they write old pending changes over new
  files.
