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
| macOS 26 (Mac VM) | 324 of 329 (Objective-C and Swift lines) | error texts (darling writes its own on purpose), length of a binary keyed archive, `-description` of NSURLQueryItem, one coding error |
| pearOS VM (our dyld and lower layers, `use_cache=0` chroot, `--no-swift`) | 255 of 272 | the same 4; 11 preferences lines (no `cfprefsd` in the chroot); 1 bundle name (program directory); no Finder.app in the chroot |

A keyed archive has the same XML property list as Apple's and each side reads the other's; only the binary plist
differs in size. Time zones need `zoneinfo` in the root.

A run-time check (`tools/measure/responds.m`) finds 4071 of the 4490 imported methods (95.3 % weighted by programs;
Apple's answers all 4490).

## Swift overlay
`upstream/swift-foundation-overlay` is the Objective-C overlay of Foundation from Swift 5.3 (Apache-2.0), built into
the framework, so the `_$s10Foundation...` symbols of that generation are there. `tests/parity/swift_parity.swift`
runs with both frameworks (strings, bridging, values, coding, system). The Swift-native API of newer releases
(`SortDescriptor`, `LocalizedStringResource`, `FormatStyle`, `AttributedString`, `URL` additions) is **not** there.

Build options of `tools/build.py`:

| option | what it adds or removes | why it is an option |
|---|---|---|
| `--apple-reexports` | re-exports of CoreAutoLayout, CFNetwork and CoreServices symbols, as Apple's Foundation has (`ours/port/reexport`) | pearOS's libraries do not export all of them yet and dyld then refuses the framework. With it macOS warns that NSHost and NSNetService are both in CFNetwork and here |
| `--combine` | the Combine conformances of the overlay | pearOS's Combine loads a `libswiftFoundation` that needs more of Foundation |
| `--no-swift` | leaves the overlay out | for a pearOS root, see below |

**The overlay does not load on pearOS yet.** It needs `libswiftDispatch`, which links Combine, which links the root's
`libswiftFoundation`; that needs `_NSFormatList`, `_NSFormatNumberWithSkeleton` (ours, not written) and
`NSURLRequest`, `NSMutableURLRequest`, `NSURLSessionWebSocketMessage`, `NSURLSessionDownloadTaskResumeData` (URL
loading, CFNetwork's).

## Running programs (Mac VM, `DYLD_FRAMEWORK_PATH`, built with `--apple-reexports`)
* All imported symbols are present for 122 of 246 measured programs that link Foundation (76 before the overlay).
* Command line tools: 33 of 41 cases give Apple's output. The rest: `defaults delete` (preference SPI of our
  CoreFoundation), `textutil` text and info (the HTML reader's XPC service), `sips -g all` (crash, not analysed),
  `uttype` (NSXPCConnection to lsd), `osascript` twice (no scripting component), `system_profiler` (our
  CoreFoundation's version dictionary has no `ShortVersionString`).
* Applications: **none runs yet.** Ten were tried. Five AppKit ones now pass `+[NSApplication initialize]` and into
  nib loading (TextEdit) and stop where a Swift system library needs newer Foundation API; the others do not load for
  the same reason.

`tools/measure/categories.m dump all` lists every method Apple's Foundation implements; `check` says which ones ours
does not answer (4504 of 13836, most of them private and in classes nothing on the system asks for).

## Not done
* The newer Swift-native Foundation API: the main blocker for applications.
* 419 of 4490 imported methods (95.3 % found, weighted by programs) and some absent classes.
* NSXPCConnection talking to Apple's or our services.
* NSURL loading (CFNetwork's part).
* Behaviour of most methods is upstream's and not compared with Apple's.
* Methods that are CoreFoundation's on macOS and missing in ours are added in `ours/port` for now.
* x86_64 only.
