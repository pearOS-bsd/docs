# CoreFoundation of our own

Repository `CoreFoundation`. The goal is to replace Apple's CoreFoundation (names, install path, exports, behaviour).
**The image uses Apple's.** `iso/build.sh` builds ours aside into `/usr/local/lib/pearos-cf` (with `cfcheck`) and into
the system root without the Mac cache.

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

1. Dock and Finder. On a booted image with ours through `DYLD_FRAMEWORK_PATH`, Finder reaches `-[NSApplication run]`
   and idles with no desktop icons or menu bar: the open-application Apple event never arrives. The Dock was not tried.
2. 201 stubs, none imported by Foundation or AppKit: preferences, notification registrar, URL, tokenizer, bundle, file
   coordination.
3. 1585 of 2785 methods of Apple's CF classes are missing by name, mostly private classes. `NSSharedKeySet`, the
   constant classes, coding placeholders and Foundation's concrete collection classes (`__NSArrayI`, ...) are missing, so
   `%@` of collections and tagged dates differs.
4. Resolving a bookmark. Without the cache, resource values, the hidden flag and bookmarks of file URLs need
   CoreServicesInternal, which nothing provides.
5. Encodings: Mac Japanese, Chinese, Korean, Tibetan, Keyboard Symbols, Shift JIS X0213, Big 5-E, Mac Mail Western.
6. Lossy conversion writes two `?` for an emoji in some eight-bit encodings where macOS writes one.
7. `_CFStringValidateFormat` rejects two format pairs Apple accepts.
8. Cloud and managed preference sources, sandbox containers, pasteboard approval dialogs and universal clipboard.
9. Error texts of the Cocoa domain are Foundation's.
10. arm64 is not tested.

## Traps

* In the 6.0 base nothing called `__CFInitialize` at load on the Mac paths, and `__CFTSDInitialize` made key 0; ours runs
  a constructor at priority 101 and uses the reserved thread-specific slot 55.
* darwinator: a test that resolves a file reference URL after a rename with Apple's CoreFoundation can leave a thread
  looping in `fsgetpath` (`vn_fullpath`) until reboot. Run `tests/parity/fileref.c` there only with an argument
  (`fileref stay`).
* A test harness must stop the `cfprefsd` daemons of earlier private launchds: they write old pending changes over new
  files.
