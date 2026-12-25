# Libraries a cache of our own would need — and where we are (2026-11-16)

A dyld shared cache is built from the individual dylibs of the system (`cache_builder` of the dyld source takes them as input).  Today the 3625 images come from the Mac.
To build our own cache every image the programs need must be built by us (`clang -target x86_64h-apple-macos` + `ld64.lld`, or Xcode on the Mac VM) from source that may be redistributed.
Status: **started** (code in our repositories), **partial** (shim / reader / small part), **none** (we use the Apple binary from the cache).  "Open at Apple" = published at github.com/apple-oss-distributions (APSL 2.0 or the licence of the project).

| # | library / group | what it is | source | status today | repository to create |
|---|---|---|---|---|---|
| 1 | libsystem_kernel, libsyscall | system calls and Mach traps (user side) | open at Apple (xnu/libsyscall) | none; the kernel half is `darwinator` | `libsystem` |
| 2 | Libc (libsystem_c), Libm, libinfo, libresolv, copyfile, removefile | C library and friends | open at Apple | none | `libsystem` |
| 3 | libpthread, libplatform, libmalloc, libclosure | threads, atomics, malloc, blocks | open at Apple | none (workqueue emulation is in darwinator) | `libsystem` |
| 4 | libdispatch | GCD | open at Apple | none | `libdispatch` |
| 5 | libobjc (objc4) | the Objective-C runtime | open at Apple | none; `dyld/machrun/objc.c` maps ObjC 2 metadata onto the GNU runtime (old path, partial) | `libobjc` |
| 6 | libc++, libc++abi, libunwind, compiler-rt | C++ and unwinding runtime | open (LLVM) | none | `libcxx` (or fetch LLVM) |
| 7 | libxpc | XPC | headers open, implementation closed | partial: our own XPC over unix sockets (`SDK/src/XPC.m`) | `libxpc` |
| 8 | CoreFoundation | CF | open at Apple (older CF) / swift-corelibs | none (GNUstep corebase in the old path) | `CoreFoundation` |
| 9 | Foundation | NS* | closed (GNUstep base / swift-corelibs-foundation are alternatives) | partial: 3 classes written back (`SDK/foundation`: NSIndexPath, NSNull, NSSortDescriptor) | `Foundation` |
| 10 | CoreGraphics | Quartz 2D | closed (Opal = GNUstep alternative) | none | `CoreGraphics` |
| 11 | CoreText, ImageIO, ColorSync | text layout, image codecs, colour | closed | none | `CoreText`, `ImageIO` |
| 12 | QuartzCore | CoreAnimation | closed | **started**: 19 files (CALayer, CAAnimation, CATransaction, timing, transforms, raster, render) | `QuartzCore` (exists) |
| 13 | SkyLight | window server API | closed | **started**: 729 message ids known, ~200 handlers (server); client shim has 37 functions | `SkyLight` (exists) |
| 14 | AppKit | the UI toolkit | closed | **started**: 258 classes written back + `Open*` backend; 99 classes still missing (`research/docs/missing-ns-classes.txt`) | `AppKit` (exists) |
| 15 | UIFoundation | text system (NSTextStorage, layout managers, TextKit 1/2) | closed | none (taken from the cache; the biggest missing piece for AppKit) | `UIFoundation` |
| 16 | CoreUI | assets (`.car`), theme drawing | closed | `.car` reader only (`car.c`, `bvg`, `bitmap`, lzfse); none of the 115 ObjC classes or the drawing (CoreUI README) | `CoreUI` (exists) |
| 17 | IconServices, IconFoundation | icons | closed | partial: shims in `SDK/src` | `IconServices` |
| 18 | CoreServices: LaunchServices, CarbonCore, FSEvents, AppleEvents | file types, apps, events | closed | partial: `LSIcon`, UTI table, `lsd-objc` (daemon), shims for FSEvents/AppleEvents | `LaunchServices` (exists), `CoreServices` |
| 19 | Security (+ Keychain) | crypto, keychain, code signing | open at Apple | partial: shims (`Security.c`, `Keychain.m`) | `Security` |
| 20 | SystemConfiguration, DiskArbitration, IOKit (user) | config, disks, hardware | open at Apple (configd, DiskArbitration, IOKitUser) | partial: DiskArb shim; `hid-stub` | `SystemConfiguration`, `IOKit` (exists) |
| 21 | CFNetwork, Network | networking | closed | partial: `NSURLSession.m` shim | `CFNetwork` |
| 22 | HIToolbox, HIServices, ApplicationServices | menus, events, Carbon | closed | none | `HIToolbox` |
| 23 | Private frameworks used by Finder/Dock/Settings | ~50 names: Accounts, CloudKit, Sharing, TimeMachine, UserManagement, ViewBridge, WidgetObservation ... | closed | partial: shims in `SDK/src` (old GNUstep path) | one repo `PrivateFrameworks` |
| 24 | Swift runtime (libswiftCore, Concurrency, Foundation overlays) | Swift | open (swift repo) | **partial**: 19 libraries built (Swift 6.3.3 plus own os/XPC/UTType overlays), see `swift-runtime/README.md` | `swift-runtime` |
| 25 | libicucore, libxml2, zlib, sqlite3, libcurl ... | third-party | open | **libicucore built** (below); the others none | `thirdparty` |
| 26 | WebKit, JavaScriptCore | web | open | none | not planned |

## Reading the table
- Rows 1–7 (the system layer) have **open source at Apple**: a cache of our own could start there, built with our toolchain, and the kernel module would stop depending on Apple's libSystem.
- Rows 8–11 are the big ones (Foundation, CoreGraphics, CoreText): no open Apple source; alternatives: swift-corelibs-foundation + our own CoreGraphics.
- Rows 12–16 are what we already write (QuartzCore, SkyLight, AppKit, CoreUI).
- Row 15 (UIFoundation, the text system) is the largest missing piece for an AppKit that does not use the cache.

## libicucore (2026-12-15, `thirdparty/icu`, branch `icu`)

* What Apple ships: ICU 78.1 (`LC_ID_DYLIB` current version 78.1, data `icudt78l`), read from the 26.7.2 shared cache.  The matching source is apple-oss-distributions/ICU tag `ICU-76142.5.1.200`: the tag name says 76, the tree is 78.1.
* Built from that tree with the flags of Apple's makefile, plus tz 2026f.  8996 of 8996 exports.
* On a macOS 26 CI runner: the same 8385 lines of results as Apple's library, and Apple's Foundation gives the same 138 lines on top of ours.
* On pearOS (lab VM): the same 8385 lines as Apple's library from the cache, with our data file.  Not part of the image yet.
* On macOS 26.7.2 (Mac VM) Finder, Dock, Spotlight, TextEdit, System Settings, Calendar and Calculator ran on it through `launchctl debug --environment` / `open --env`; details in `thirdparty/icu/README.md`.  Sandboxed programs need the data at `/usr/share/icu`.
* Needs a Mac or a macOS runner to build; a cross build with our own SDK is open.
* **Data file into the image (2026-12-16).**  The `icu` workflow (manual run) now publishes release `icu-78.1` of `pearOS-bsd/thirdparty`: `icu-data-78.1.tar.gz` (`icu/icudt78l.dat` 35 MB, `icutzformat.txt`, `LICENSE.ICU`) and `libicucore-pearos-x86_64.tar.gz`.  `iso/build.sh` (branch `feature/icu-data`) installs the data file as a real `/usr/share/icu` when `ICU_DATA_OURS=1` (`ICU_DATA_TARBALL=<file>` for a local copy), instead of linking Apple's from the cache disk.  Default is unchanged until an image with it has booted and been scored; checked so far: the release download, the tar layout and the install step on the laptop.  Not done: the dylib itself in the image (nothing in the image loads `/usr/lib/libicucore.A.dylib` outside the shared cache, which comes from the disk), arm64.

## Swift runtime (2026-12-25, `swift-runtime`)
* 19 libraries, x86_64, Apple's install names: Core, SwiftOnoneSupport, Concurrency, StringProcessing, RegexParser, RegexBuilder, Synchronization, Observation, `_Builtin_float` (Swift 6.3.3); Dispatch (libdispatch-1542.100.32) and ObjectiveC (objc4-951.7) from Apple's open source; CoreFoundation, Darwin and `_DarwinFoundation1-3` (Swift 5.3 sources plus our additions); os, XPC, UniformTypeIdentifiers (no published source, our own code).
* Imports of 17 desktop programs and 5 applications still missing: none in the libraries above (`swift_task_isCancelledWithFlags` was added; Apple's 26.7.2 does not export it yet).
* Export names against macOS 26.7.2: all of Apple's in Concurrency, StringProcessing, Regex*, OnoneSupport, Synchronization, Observation, `_Builtin_float`, XPC, Dispatch, ObjectiveC, Darwin, DarwinFoundation1, CoreFoundation; Core 98.7 %; UTType 92 %; os 15 %.
* Six Mac-built programs print the same as on macOS under darwinator, `use_cache=0`, no Apple file (root holds our CoreFoundation and ICU).
* Under darwinator with Apple's shared cache (`tests/cache.sh`, `tests/freebsd.sh ... CACHE`): test programs incl. `uttype`, `os`, Foundation/Combine/SwiftUI values, `plutil`, `dddiagnose` print the same with our libraries as with Apple's; XPC client/server all four pairs = macOS; on a booted image (dv26, files copied in) Apple's Calculator looks the same with either runtime.
* 2026-12-25: `UniformTypeIdentifiers.framework` of our own (SDK `build-uttype.sh`) has the members the overlay needs (compared with Apple's on macOS; not yet run on FreeBSD); libsystem_trace metrics and the `os_workgroup_*` symbols work on FreeBSD without the cache.
* XPC codable objects (`XPCEndpoint`) travel as an index into `_CodableOutOfLine4CodableObject`; the userInfo key `_XPCCodable` names that array while coding.
* XPC `Codable` wire format (observed; `overlays/xpc/Coder.swift`): message {_CodableBody, _CodableOutOfLine, _CodableOutOfLine4CodableObject, _CodableCoderVersion 1, _CodableIsSync}; body = objects separated by 0x15, references count from the object after the root.
* Finding: a delay-initialised CoreFoundation does not set up the Block classes on our stack, so `libswiftCore` links it normally (Apple: delay-init). A root without CoreFoundation crashes on `objc_retain` of a Block.
* In the image (iso `tools/swift-runtime.sh`, `SWIFT=own`): files in `/usr/lib/swift`, that folder in `DYLD_LIBRARY_PATH` (without a `DYLD_` path variable dyld keeps a customer cache's copy), `wsbsd_swift="mac"` switches back; a library lacking a name that cache images import is kept aside (`tools/incomplete.sh`). No ISO built with it yet; arm64 not built.
