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
`tests/parity` runs one program with Apple's frameworks and again with ours (`DYLD_FRAMEWORK_PATH`), 254 lines in 17
sections. CI: `.github/workflows/port.yml`.

| where | equal | the rest |
|---|---|---|
| macOS 26 (Mac VM) | 250 of 254 | 2 error texts (darling writes its own on purpose), length of a binary keyed archive, `-description` of NSURLQueryItem |
| pearOS VM (our dyld and lower layers, `use_cache=0` chroot) | 237 of 254 | the same 4; 12 preferences lines (no `cfprefsd` in the chroot); 1 bundle name (program directory); no Finder.app in the chroot |

A keyed archive has the same XML property list as Apple's and each side reads the other's; only the binary plist
differs in size. Time zones need `zoneinfo` in the root.

A run-time check (`tools/measure/responds.m`) finds 3995 of the 4490 imported methods (91.7 % weighted by programs;
Apple's answers all 4490). 145 of the missing ones belong to classes that are absent.

## Not done
* 495 imported methods and the absent classes (private concrete classes, NSUserActivity, NSExtension, NSXPCConnection
  private parts and others).
* The Swift overlay (`_$s10Foundation...`), which most newer programs import: without it they do not load.
* NSURL loading (CFNetwork's part).
* No program or application has been run on this Foundation; only the test program.
* Behaviour of most methods is upstream's and not compared with Apple's.
* Methods that are CoreFoundation's on macOS and missing in ours are added in `ours/port` for now.
* x86_64 only.
