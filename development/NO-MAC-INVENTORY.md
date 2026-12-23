# Running without the Mac cache disk: inventory (2026-12-15)

Companion of [NO-MAC-ROADMAP.md](NO-MAC-ROADMAP.md) (rules and early steps) and [GAP-AUDIT-2026-12-15.md](GAP-AUDIT-2026-12-15.md).  Rule of the owner: the cache disk is a development shortcut; the product must run without it.

## Short answer

* Without the disk, **no Mach-O program of the desktop runs**: Finder, Dock, Control Center, Notification Center, Spotlight, the daemons.  WindowServer and the old GNUstep programs (loginwindow, SystemUIServer, Terminal, TextEdit: FreeBSD ELF) do not need it (per `iso/README.md`; not booted in this audit).
* Our shipped programs import **1,019 symbols from 45 libraries**.  Apple programs we run from the disk (QuickLook, pasteboard, ViewBridge, sound servers) import 1,169 from 79.  A set of 14 third-party and Apple applications imports 11,364 from 197 (bundled frameworks of the applications excluded).
* The strongest candidate to replace a large part is **Reef** (`reef-src`, BSD-3): by symbol name its published x86_64 Mach-O libraries have 892 of our 1,019 imports and 9,835 of the 11,364 of the applications.  It is **not a drop-in** (section 4): its libSystem speaks Linux, its graphics call a Linux host library, and Foundation, AppKit, CoreGraphics exist only as binaries, not as source.
* AppKit, SwiftUI and Apple's private frameworks to the level where Apple's own applications work are **years**.

## 1. Method and limits

Measured from the files on the laptop: the dyld shared cache of macOS 26.7.2 (3,625 images; load commands, symbol tables, export tries), the Mach-O programs of ISO 29 (`dv8.iso`), the programs on `cache4.img` (`mdir`, `mcopy`), 67 executables of 14 applications (NetNewsWire, CotEditor, Keka, Ghostty, MyGo Music, GarageBand, Hype, QuickTime Player, Preview, Stickies, Font Book, Grapher, Digital Color Meter, Calculator, Photo Booth, ColorSync Utility), and the Reef libraries in `reef-src/upstream/cutefish-reef`.

* **A symbol name that is present is not behaviour.**  Every coverage number below is an upper bound.
* **Objective-C methods are not symbols.**  A class can be "covered" with half its methods missing.
* `dlopen`, `dlsym`, `NSClassFromString` and Mach services are not visible in import tables.
* No `vmmap` or loaded-image log of a running session exists on disk, so "loaded" below is the static dependency closure.

## 2. What the desktop takes from the disk today

### 2.1 Files (`cache4.img`, 6.9 GB, FAT32; mounted by `iso/overlay/etc-rc.d-wsbsd_macdeps`)

| item | size | used by | ours today | replacement and remaining work |
|---|---|---|---|---|
| dyld shared cache (`Preboot/Cryptexes/OS`) | 5.8 GB | every Mach-O program | partial libraries, section 3 | section 3 |
| `dyld` | 1.1 MB | every Mach-O program | **yes**, built from Apple OSS, in the image | run it with `use_cache=0` |
| `cfprefsd` | 29 KB | preferences | **yes** (`d/darwin/cfprefsd`) | delete the fallback |
| `pboard` | 29 KB | pasteboard | fallback stub; `d/darwin/pboard` exists | finish ours |
| `libobjc-trampolines.dylib` | small | every AppKit program | no | comes with our objc4 build |
| `Fonts/` (18: SF, Helvetica, Menlo, Monaco, Lucida, Apple Symbols, Keyboard, LastResort) | 25 MB | CoreText | no | **done 2026-12-23** ([FONTS.md](FONTS.md)): pearOS-bsd/fonts at the same file and PostScript names; line metrics equal, widths differ; no CJK or emoji |
| CoreGlyphs (SF Symbols) | in frameworks | every UI | **yes** (`glyphs`, default) | cover more names |
| `CoreTypes.bundle` (type icons, UTI declarations) | 228 MB | LaunchServices, IconServices, Dock, Finder | partial (`glyphs/artwork`, `uti_table.json`) | own UTI declarations in an Info.plist (about 1,900 types) and more icons |
| `SystemAppearance.bundle` | 73 MB | AppKit colours and images | no | generate our own `.car` (we read the format, `CoreUI`) |
| AppKit, CoreUI, DesignLibrary, SwiftUI, QuickLookUI catalogs and `.loctable` | part of 390 MB in Frameworks + PrivateFrameworks | Apple's AppKit and SwiftUI | not needed by our libraries in this form | disappears with Apple's libraries; ours need their own small catalogs |
| QuartzCore `default.metallib` (glass shaders, translated by `macdeps/glass-shaders.sh`) | 153 MB | window server glass | `Solarium` partial | write our own shader |
| `Keyboard Layouts` | 1.8 MB | key to character | no | own layout data (xkb already in WindowServer) |
| `FeatureFlags` | 0.5 MB | `os_feature_enabled` | no | not needed with our libraries, or a few plists of ours |
| `usr/share/icu`, `langid` | 63 MB | text, language | FreeBSD ICU is in the image | DONE 2026-12-23: ICU data from the open ICU, `langid.inv` trained from open text (CACHE-FREE.md) |
| Audio components, sounds, `AudioComponentRegistrar`, `systemsoundserverd` | 62 MB | sound | `coreaudiod` yes; client, registrar, system sounds no | own CoreAudio and AudioToolbox client (`CoreAudio`: 61 lines today), own sounds |
| ViewBridgeAuxiliary, QuickLook daemons and plug-ins | tens of programs | Quick Look, remote views | launchd jobs only | own, late |
| `Services/`, application `Info.plist` and icons, Safari bundle | 217 MB | pbs, LaunchServices, Dock | our apps have their own | ship only our apps; Safari and Mail simply absent |

`macdeps/loaded-libraries.txt` (28) and `stack-files.txt` (1,282 paths) are older records from the loose-file method; the cache replaced them.

### 2.2 Libraries

Static closure (with weak links): Finder 621 images (278 without weak links), Dock and Control Center 594 (220), all our programs 621, the application set 1,052.  Even a program that links only `libSystem` maps about 160 images of the cache because of upward links.  **We do not have to rewrite 600 libraries**: we rewrite what programs import, and our libraries choose their own dependencies.

Finder links Apple's `AppKit`, not `/open/AppKit`.  SystemUIServer, loginwindow, Terminal and TextEdit of the image are ELF.

Daemons of ours that link **only libSystem** (first to run without the disk): notifyd, wsbridge, distnoted, opendirectoryd, runningboardd, lsd-stub, svc-stub, carender-stub, hid-stub, tccd (+ sqlite).

## 3. Per library: needed, have, can reuse, missing

"Ours+disk" = symbols imported by our programs and the Apple programs of the disk.  "Apps" = the application set.  "Reef" = name present in any Reef library.  "Apple total" = exports in the cache.

| library | our programs | apps | Reef of our / of apps | Apple total | our own today | open code | what remains |
|---|---|---|---|---|---|---|---|
| libsystem_c, _m, _kernel, _pthread, _platform, _malloc, _info, blocks, commonCrypto | 94+7+103+17+5+6+8+4+5 | 265+74+196+45+24+10+19+..+24 | nearly all by name, **unusable**: Linux syscalls | about 3,000 | libclosure only | **Apple OSS in `libsystem/upstream`** (libsyscall, Libc, libpthread, libplatform, libmalloc, libclosure), APSL; libm: FreeBSD msun | build and integrate; a few closed pieces (trace, asl, sandbox) as small own stubs |
| libobjc | 69 | 106 | 68/69, 106/106 | 409 | none | objc4 (APSL) | build |
| libdispatch | 44 | 52 | 37/44 same library, all | 408 | none | Apple OSS / swift-corelibs (Apache) | build; kqueue workloops in darwinator |
| libxpc | **87** | 23 | 10/87 | 800 | stubs | PureDarwin-XPC: 62 of 91 names (ours+disk) are defined in its source | **written (2026-12-15, [LIBXPC.md](LIBXPC.md))**: 197 of 800 names real, all 800 exported, same output as Apple's in place of it on macOS |
| libc++, libc++abi, libunwind | 1 | 227+74 | all | | none | LLVM | build |
| CoreFoundation | 175 (+ Apple programs 123) | 350 | 169/175, 343/350 | 3,074 | `CoreFoundation`: 2,152 names, loads on pearOS, not used by the image | swift-corelibs, Apple CF | behaviour: run loop, ports, bundles, bridge |
| Foundation | 64 | 1,279 | 58/64 (all via re-exports); apps 1,270/1,280 by any library | 15,511, 397 classes | 3 classes | Reef binary (no source); ravyn Foundation (MIT); swift-foundation (Apache) | **very large**: get or reconstruct source; 227 of 397 class symbols in Reef |
| CoreGraphics | 69 (+80) | 393 | 69/69, 294/393 (calls Linux host) | 5,476 | none | ravyn Onyx2D (MIT), Reef ObjC/C side | rasteriser, PDF, colour, windows/events glue |
| CoreText | 13 | 165 | 13/13, 125/165 (host) | 1,023 | none | ravyn; HarfBuzz + FreeType (FTL) | font lookup and shaping |
| ImageIO | 13 (+21) | 113 | 13/13, 45/113 | 6,522 | none | libpng, libjpeg-turbo etc. | wrapper |
| QuartzCore | 22 (+14) | 60 | 22/22, 52/60 (host) | 1,963, 116 classes | `QuartzCore` 4,700 lines + carender-stub | ravyn | finish the render path for our AppKit |
| AppKit | 77 (+60) | 694 | 77/77, 540/694 (host) | 8,771, **667 classes** | `/open/AppKit`: 68/77, 286/694, 532 of Apple's exports | Reef binary; ravyn/Cocotron (MIT) | **years** for full behaviour |
| UIFoundation (text system) | 8 (+22) | 49 | all names | 985, 125 classes | none (stub `.tbd`) | ravyn/Cocotron text | **large**: TextKit |
| CoreServices / LaunchServices / CarbonCore / AE | 5 (+28) | about 90 | few | | `lsd`, UTI, appleevents check-in | ravyn | medium to large |
| SkyLight (client) | 7 (+6) | 62 | 24/65 (symbols only) | 2,581 | server ~200 handlers; client shim ~37 functions | ours | medium |
| Security | 5 (+4) | 107 | names almost all | 4,594 | shims | Apple OSS in `Security/upstream` | medium (keychain, code signing) |
| IOKit, DiskArbitration, SystemConfiguration | 30, 9, 11 | 21, -, 13 | 21/30, 9/9, 4/11 same library | | hid-stub, diskarbitrationd | Apple OSS (IOKitUser, configd) | medium |
| Swift runtime, Concurrency, overlays | 0 | 1,470 + 172 + more | **all** | | none | swift.org (Apache); Reef binaries | build; needed only for Swift programs |
| SwiftUI (+ SwiftUICore) | **0** | 2,390 | 2,208/2,390 | 19,480 + 46,114 | `reef-src` source | Reef | section 4 |
| Combine | 0 | 149 | 147/149 | | none | Reef binary; OpenCombine (MIT) | small to medium |
| RenderBox | 0 | 0 | none | 330 | none | none | **not needed** once Apple's SwiftUI is gone |
| 37 private frameworks in the application set | our programs: 3 libraries, 16 symbols; disk programs: 19, 143 | 623 | - | | few stubs | none | stub what is imported; our programs need almost none |

90 of the 197 libraries of the application set have no Reef counterpart (1,845 symbols): GarageBand's audio stack, NetNewsWire, Calculate and other application-specific private frameworks.

## 4. Reef: what it takes to use it on pearOS

**What is there.**  `reef-src/upstream/cutefish-reef`: published x86_64 Mach-O libraries (117 public frameworks, 2 private, 199 Mach-O files).  `reef-src/macho`: sources for part of them, including **SwiftUI (47,000 lines of Swift)**, CoreFoundation (swift-corelibs based), SkyLight, 41 more frameworks (16 of them are imported by the application set: 44 of 115 symbols found, the big gaps QuickLookThumbnailing and AVKit) and many `usr/lib` libraries.  **No source** there for Foundation, AppKit, CoreGraphics, CoreText, QuartzCore, libobjc.

**SwiftUI.**  Published binary: 2,208 of the 2,390 SwiftUI/SwiftUICore symbols of the application set (92 %).  It imports no RenderBox; it draws through AppKit, CoreGraphics, CoreText and uses Metal.  The coverage of a build from today's source was **not measured** (no build output on disk; `tools/coverage.py` does it).  Symbol presence says little about whether a view looks or behaves right.

To use it:

1. **Single SwiftUI image.**  New programs import from `SwiftUICore` directly: ship a `SwiftUICore` that re-exports (or a `tbd`/stub dylib at that path) our SwiftUI.
2. **Replace, do not mix.**  Cache images are pre-bound to each other; overriding one SwiftUI inside Apple's cache is not a tested path.  Use it in the `use_cache=0` world.
3. **Its dependencies first**: libSystem, libobjc, Swift runtime, CoreFoundation, Foundation, CoreGraphics, CoreText, AppKit, Combine, CoreTransferable, Symbols, Observation, DeveloperToolsSupport.
4. **Build without a Mac.**  `build.sh` today runs `swiftc` with Apple's MacOSX15 SDK on the Mac VM.  Needed: a swift.org toolchain on FreeBSD or Linux targeting `x86_64-apple-macos`, our own SDK with module maps and `.swiftinterface` files for the twelve imported modules, and the standard library built for that target.  This is a project of its own.  Until then Reef's published binary (BSD-3, component licences in its `copyright` file) is the interim; it is not built from our source.

**Host calls.**  Reef runs ELF host libraries inside the Mac process: AppKit asks Linux for windows, drawing, menus and input through a table of 317 functions (`libreef-appkit-host.so`); CoreGraphics, CoreText, QuartzCore, Metal and libobjc call `reef_host*` too.  Our programs are pure Mach-O under Apple's dyld design, with no ELF host.  So that table must be rewritten as Mach-O code on `libwsclient`/SkyLight plus a rasteriser.  Reef's `libSystem` (no imports, Linux system calls) cannot be used at all.

| Reef part | use on pearOS |
|---|---|
| Swift runtime and overlays, Combine, SwiftUI, small frameworks | reuse with little change (once CF/Foundation/AppKit exist) |
| CoreFoundation, Foundation, libobjc | reuse; replace a handful of host hooks; test on darwinator |
| AppKit, CoreGraphics, CoreText, QuartzCore | reuse the class and API layer, **rewrite the backend** |
| libSystem, loader | no |

Open decision: **one AppKit, not two.**  `/open/AppKit` (ours, talks to our window server, 68/77 of our imports) versus Reef's (540/694 of the application symbols, Linux backend, binary only).  Recommendation: measure Reef's AppKit method coverage against ours first; if it wins clearly, port its backend and merge our Mac-accurate behaviour into it.

## 5. The gap that symbols hide

Selector strings of our programs found in the method-name sections (upper bound of "somebody implements it"; the rest **includes the programs' own methods and Apple-private ones**, so this is not a coverage percentage): Finder 804 of 1,375 in Reef AppKit/Foundation/CF/QuartzCore, 467 in `/open/AppKit`; Dock 213 and 134 of 399; Control Center 244 and 152 of 439.  Finder, Dock and Control Center were written against Apple's macOS 26 AppKit (Liquid Glass, private variants).  Moving them to our libraries means porting work in the programs too.

## 6. Order: shortest way to a usable desktop without the disk

Durations are judgement, not measurement.

| step | content | visible result | rough size |
|---|---|---|---|
| M0 | boot without the disk in CI; keep it green | GNUstep login, menu bar, Terminal (exists, not verified today) | days |
| **M1: first Mach-O pixels** | our `dyld` with `use_cache=0` + `libsystem` from Apple OSS + msun + compiler-rt; a C program linked only to libSystem and `libwsclient` | **a window drawn by a Mac-format program, no Apple byte** | **done 2026-12-15, 40 min measured** ([roadmap](NO-MAC-ROADMAP.md)) |
| M2 | libxpc (ours), libdispatch, libc++; launchd-started C daemons | the daemon stack runs without the disk | 1-3 months |
| M3 | objc4, CoreFoundation, Foundation (Reef binary as interim), cfprefsd, lsd | `defaults`, LaunchServices | 1-3 months |
| M4 | CoreGraphics (Onyx2D), CoreText (HarfBuzz/FreeType), fonts, UIFoundation minimum, one AppKit | first AppKit window, then TextEdit | 4-9 months |
| M5 | Finder and Dock on those libraries, no glass | **usable desktop** | 3-6 months more |
| M6 | Control Center, Notification Center, Spotlight, sound client | parity of today's chrome, simpler look | months |
| M7 | Swift runtime, reef SwiftUI, Swift build chain | simple SwiftUI applications | many months |
| M8 | third-party Mac applications, one at a time | compatibility list | **years, open-ended** |

M1 is the next thing to do: it is small, measurable and every later step stands on it.  Its test: `nm -u` of the program resolves only from our libraries, and the lab boot has no MACCACHE disk attached.

## 7. First product, and what not to promise

**Reduced product without the disk:** our Finder, Dock, menu bar, Terminal, TextEdit, Preview as Mach-O on our libraries; flat look (no Liquid Glass, no Metal); free fonts and our icons; sound later; third-party AppKit applications "may run".

**Not in it, and years of work:** Apple's applications (Safari, Mail, Calculator of macOS and the rest are not ours to ship anyway, and need dozens of private frameworks); full AppKit behaviour (667 classes); TextKit; SwiftUI with Apple's look and behaviour (65,000 exports); Metal/RenderBox-level effects; WebKit; iCloud, Siri and the private service frameworks.
