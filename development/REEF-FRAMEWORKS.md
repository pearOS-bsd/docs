# Reef's own frameworks: an evaluation (2026-12-15)

Question: the published package `cutefish-reef` (release `original-f3c1807` of `pearOS-bsd/reef-src`, `reef.deb`, 15,056,236 bytes, sha256 `17890f00b785a0a2c1566e80390915d75e1dce52b2f6f8f0db35ad936dcb7d8c`, BSD-3-Clause) ships its own Mach-O AppKit, Foundation, CoreGraphics, CoreText, SwiftUI and more.  Can this be a shortcut for the hard middle layer of pearOS, without any Apple file?

Everything below was measured on the files, not guessed.  The method and the scripts are in section 9.  Companion documents: [NO-MAC-INVENTORY.md](NO-MAC-INVENTORY.md) (what the desktop takes from the Mac disk; its section 4 is the first look at Reef), [NO-MAC-ROADMAP.md](NO-MAC-ROADMAP.md).

## 1. Short answer

**Update (round 2, same day): the three failures below are explained and fixed, Reef's Foundation runs on our own libSystem, libobjc and libdispatch (15 of 15 cases), and an NSWindow with an NSTextField is on screen through a pearOS host table.  See section 10 and the repository pearOS-bsd/reef-frameworks.  The text below is the state before round 2.**

* **The frameworks are real, and they are not Apple's.**  199 Mach-O files, 57,202 KB.  Of 9,736 AppKit functions of 24 bytes or more, **0** are byte-identical to a function of Apple's AppKit (Foundation 2 of 5,649, CoreGraphics 0 of 716, CoreText 0 of 287, Security 0 of 571, libobjc 0 of 253, CoreFoundation 0 of 2,676; SwiftUI 726 of 10,824, all small compiler thunks, median 32 bytes, none above 512).  The `LC_UUID` of each of the 8 compared images differs from Apple's.  No Apple copyright string is in AppKit.
* **How much of our need they cover, by symbol name:** 88.4 % of the 1,119 distinct symbols our shipped programs import (989; 952 of them are more than a constant-return function; the earlier inventory counted 1,019 and 892) and 67.8 % of the 14,503 distinct symbols of 16 sample applications (9,835; 9,509 not constant-return).  By Objective-C selector, the sample applications carry 4,372 selectors that Apple's AppKit implements; Reef's AppKit implements 2,812 of them (64 %).  Foundation: 1,322 of 1,703 (78 %).  QuartzCore 53 %.  CoreData 23 %.
* **What is missing in the names:** libxpc (all of `xpc_*`), `dispatch_mach_*`, IOKit registry calls, SystemConfiguration (`SCPreferences*`), `CGS*`, `CFMessagePort`, `os_*`, quarantine (`qtn_*`).  These are exactly the parts pearOS already has in other repositories (`libxpc`, `IOKit`, `SkyLight`) or must write anyway.
* **The big catch: Reef's graphics, text, fonts, images, windows and OpenGL are not in the Mach-O files.**  They are 317 functions in a Linux library (`libreef-appkit-host.so`, 17,147 lines of C++ in our `reef-src/src/appkit-host`), which sits on a Skia based Wayland toolkit.  On pearOS this table must be written again (section 4).  CoreGraphics (405 KB) and CoreText (160 KB) are thin layers over it; so is the `ImageIO` of Reef (76 exports, Apple has 6,522).
* **Reef's CoreFoundation and Foundation do run on darwinator** (section 5): a Mach-O test program on the lab VM loaded Reef's CoreFoundation and Foundation on top of Apple's libSystem and libobjc, and `NSString` (UTF-8, `uppercaseString`), `NSArray`, `NSNumber`, `NSDate`, `NSURL`, `NSJSONSerialization` (UTF-8 round trip), `NSFileManager`, `NSLocale`, `NSTimeZone`, base64, `NSRegularExpression`, `NSPredicate` and `NSNumberFormatter` worked (12 of 15 small cases).  Two failed (dictionary `setObject:forKey:`; cause not found), and the run loop crashes because it needs a Mach-port backend instead of Linux `epoll`.  AppKit **loads** (`dlopen` ok, 424 classes visible) but `+[NSApplication sharedApplication]` dies with SIGBUS before it asks the host for anything.  No window yet.
* **First concrete step** (section 8): make Reef's CoreFoundation + Foundation + libobjc run with `use_cache=0` on our own libSystem pieces, using a small shim for the 62 libSystem names that only Reef's libSystem has, and rebuild CoreFoundation from `swift-corelibs` with the Mach branches (our own `CoreFoundation` repo).  Then write the host table for four groups only (windows, planes, 2D drawing, text) on `libwsclient` and Skia.

## 2. What is in the package

`reef.deb` installs into `/usr/lib/cutefish-reef` (68,992 KB installed).  It depends on `cutefish-toolkit` (the Skia based Wayland toolkit, BSD-3, public: `github.com/cutefishos/cutefish-toolkit`) and `cutefish-webkit`.

| group | files | size | note |
|---|---|---|---|
| public frameworks (`System/Library/Frameworks`) | 117 | 32,582 KB | 38 of them above 100 KB, 18 below 20 KB |
| Swift libraries (`usr/lib/swift`) | 53 | 21,556 KB | the standard library, overlays, `_Concurrency`, `RegexBuilder` ... |
| `usr/lib` dylibs | 24 | 2,892 KB | libSystem (553 KB), libobjc (114 KB), libc++, libc++abi, libicucore, libdispatch (in `system`), libxml2, libsqlite3, libcurl, libz ... |
| private frameworks | 2 | 48 KB | `SkyLight` (12 KB, one export), `PIP` (35 KB, 6 exports) |
| programs | 3 | | `launchctl`, `icon-thumbnailer`, `reef-gpu-probe` |
| host libraries (ELF) | 2 | 1,408 KB + 147 KB | `libreef-appkit-host.so` (one export, `reef_appkit_host_interface(24)`, returns the table), `libreef-webkit-host.so` |
| Metal translators (ELF) | 2 | | `libreef-metal-translator.so`, `libreef-metal-msl.so` (Metal to GLSL) |
| data | 2,234 SVG | | Lucide icons (`host/symbols`) used as SF Symbols stand-ins |

The files that matter for us, with the measured numbers (the full list of all 199 files is a local table, `~/.pear/wf/reef-eval/out/fw-table.tsv`; the columns are in section 9):

| file | size | exports (functions + data) | Apple's exports (same image) | names in both | host calls |
|---|---|---|---|---|---|
| AppKit | 5,970,600 | 2,301 (92 functions, 2,209 data: classes, constants) | 8,771 | 1,611 | 69 |
| SwiftUI | 7,195,008 | 11,351 (5,649 functions) | 19,480 | 4,447 | 6 |
| libswiftCore | 9,951,024 | 30,663 | 14,899 | 14,613 | |
| Foundation | 3,007,752 | 1,325 (135 functions) | 15,511 | 863 | 12 |
| libswiftFoundation | 5,366,368 | 9,275 | 2 (a stub in the cache) | | |
| CoreFoundation | 3,274,856 | 2,370 (1,417 functions) | 3,074 | 2,082 | 3 |
| CoreGraphics | 405,432 | 710 (613 functions) | 5,476 | 674 | 1 |
| CoreText | 160,312 | 303 (183 functions) | 1,023 | 300 | 9 |
| QuartzCore | 424,752 | 220 (56 functions) | 1,963 | 175 | 13 |
| Security | 326,528 | 781 (351 functions) | 4,594 | 767 | |
| Combine | 976,688 | 1,400 | 2,023 | 1,372 | |
| CFNetwork | 113,200 | 197 | 953 | 196 | 3 |
| ImageIO | 65 KB | 76 | 6,522 | 76 | 4 |
| OpenGL | 640,384 | 3,020 (3,019 functions) | 80 | 34 | |
| libobjc.A | 113,528 | 216 | 409 | 206 | 3 |
| libSystem.B | 553,304 | 2,055 | 27 (it re-exports; closure 9,536) | | |
| SkyLight | 12 KB | 1 | 2,581 | 1 | |

Apple's export counts are from the macOS 26.7.2 dyld cache under `~/.pear/dsc` (3,625 images).  "Names in both" is an upper bound for compatibility: a name is an interface, not behaviour.

## 3. How real is it

### 3.1 It is a reimplementation, not Apple's code

* Byte comparison, every function of 24 bytes or more (function starts from `LC_FUNCTION_STARTS`, up to 4 KB each), against the same install name in the cache: results in section 1.  The 726 SwiftUI hits are tiny (median 32 bytes: witness and thunk code that any Swift compiler emits), none above 512 bytes.
* `LC_UUID` of every compared image differs from the cache image.
* The copyright file says that the package "contains no software made by Apple other than the open-source components listed" and lists them (section 7).  The one Apple origin file under APSL is `AKScrollAcceleration.m` (source shipped in `apsl-source/`).
* What this cannot show: how the author learned Apple's behaviour (observation, documentation, or reading Apple's binaries).  That is a legal question, not a technical one (section 7).

### 3.2 Size and shape of the code

| framework | classes (Reef / Apple) | Objective-C methods (Reef / Apple) | code bytes (text) | methods of 16 bytes or less |
|---|---|---|---|---|
| AppKit | 424 / 2,641 | 10,756 / 72,140 | 2,529,760 | 2,132 of 10,756 (20 %) |
| Foundation | 339 / 903 | 5,494 / 24,865 | 1,092,016 | 913 of 5,494 (17 %) |
| QuartzCore | 29 / 161 | 664 / 4,291 | 181,328 | 149 of 664 |
| CoreFoundation | 64 / 153 | 797 / 13,249 (C code mostly) | 938,544 | |
| CoreData | 44 / 475 | 736 / 5,139 | 260,064 | |
| Metal | 76 / 424 | 1,104 / 8,329 | 119,792 | |
| CoreGraphics, Security, CFNetwork, ImageIO | 0 | C interfaces only | 253,168 / 179,616 / 48,704 / 33,120 | |

Apple's counts include private classes and categories (read from the cache metadata, including its relative method lists and list of lists).  Reef's AppKit has 424 classes of Apple's 2,641; 262 of its class names exist in Apple's.  Of Reef's 10,756 AppKit methods, 6,600 have the name `-[Class selector]` of an Apple method; the rest are its own helpers and Swift bridges.

Per important class (names that exist in both; "Apple" counts private categories, so the share looks low; the applications' view is in 3.3):

| class | Reef methods | Apple | shared | median bytes per method |
|---|---|---|---|---|
| NSWindow | 520 | 2,498 | 318 | 112 |
| NSView | 393 | 2,477 | 304 | 96 |
| NSApplication | 183 | 948 | 127 | 96 |
| NSTextField | 216 | 308 | 69 | 96 |
| NSButton | 146 | 283 | 66 | 112 |
| NSTextView | 426 | 1,429 | 364 | 80 |
| NSTableView | 291 | 1,263 | 165 | 112 |
| NSOutlineView | 114 | 396 | 38 | 176 |
| NSMenu / NSMenuItem | 78 / 84 | 868 / 711 | 65 / 79 | 64 / 32 |
| NSImage | 109 | 931 | 87 | 64 |
| NSSavePanel / NSOpenPanel | 68 / 20 | 281 / 42 | 47 / 17 | 32 |
| NSSplitView | 85 | 344 | 36 | 256 |
| NSDocument | 143 | 657 | 123 | 112 |

(The complete 34-class table is in the scripts' output, section 9.)

A median of 100 bytes means real method bodies (a getter is about 16 to 32 bytes; Apple's own median for such classes is also small).  **Constant-return functions** (`return 0`, `return 1`, `return`, `return 0.0`), a pattern a stub would have: AppKit exports 7 of 92 functions; CoreFoundation 78 of 1,417; CoreGraphics 52 of 613; Security 36 of 351; SwiftUI 393 of 5,649; libSystem 40 of 2,000.  Many of these are honest (Apple returns `NO` too), so this is an upper bound of "stubs", and it is small.

Reef's own test claims (from its README): the host functions are compared against the original binary in `tests/appkit` (random drawing programs, windows, planes, input, menus, OpenGL without a display), 28.8 million text comparisons, 2,898 PDFs byte equal, video 800,000 lines; `tests/swiftui` and `tests/objc` exist in our `reef-src`.  Not covered by anyone: a real compositor session, real GPUs.

### 3.3 Does it cover what our programs need

Symbols (name, `nm` level; 989 of 1,119 present).  Our programs are linked flat, so the names are not tied to a library; the sample applications are two-level:

| need | unique names | present in a Reef library | of them not a constant-return function |
|---|---|---|---|
| our 40 shipped programs (ISO 29) | 1,119 | 989 (88.4 %) | 952 |
| 26 Apple programs we run from the disk | 1,169 | 711 (60.8 %) | 689 |
| 67 executables of 16 applications | 14,503 | 9,835 (67.8 %) | 9,509 |

The 130 names of our programs that Reef lacks: 76 `xpc_*`, 7 `dispatch_mach_*`, `CGS*` (4), IOKit registry (8), `SC*` (6), `qtn_*` (5), `os_*` (4), `CFMessagePort*` (4), mount helpers.  None is AppKit or Foundation.

Per library, sample applications (two-level, the library recorded in the file; "same lib" = present in the Reef file with the same install name):

| library | needed | present anywhere | not constant-return |
|---|---|---|---|
| SwiftUI | 2,390 | 2,208 | 1,674 |
| libswiftCore | 1,470 | 1,470 | 1,281 |
| Foundation | 1,298 | 1,286 | 1,040 |
| libSystem | 778 | 738 | 610 |
| AppKit | 743 | 700 | 624 |
| CoreGraphics | 429 | 334 | 318 |
| AppIntents | 382 | 316 | 248 |
| CoreFoundation | 349 | 347 | 324 |
| CoreText | 166 | 132 | 128 |
| Combine | 149 | 147 | 138 |
| ImageIO | 113 | 45 | 44 |
| AVFoundation | 138 | 69 | 69 |
| Calculate (private), DiscRecording, SwiftData | 213 / 81 / 59 | 0 | 0 |

Selectors (a weak but real measure of methods: the strings of `__objc_methname` of each application that Apple's AppKit, Foundation, CoreGraphics, CoreText, QuartzCore, Security, CFNetwork, CoreFoundation, CoreData, ImageIO, Metal or UniformTypeIdentifiers implement, against the selector names that any of the same Reef frameworks implement; a selector can be the app's own override of a delegate method, which Apple's framework also calls):

| application | framework selectors | Reef implements |
|---|---|---|
| Calculator | 166 | 146 (88 %) |
| Stickies | 458 | 408 (89 %) |
| Font Book | 360 | 319 (89 %) |
| CotEditor | 1,855 | 1,665 (90 %) |
| Ghostty | 1,169 | 1,080 (92 %) |
| NetNewsWire | 1,254 | 1,088 (87 %) |
| Keka | 1,208 | 1,062 (88 %) |
| Preview | 2,380 | 1,910 (80 %) |
| QuickTime Player | 1,560 | 1,316 (84 %) |
| GarageBand | 3,489 | 2,758 (79 %) |
| all 16 | 6,272 distinct | 4,560 (73 %) |

The stricter view, per framework (the selector must be implemented by the Reef framework of the same name), over all 16 applications: AppKit 2,812 of 4,372 (64 %), Foundation 1,322 of 1,703 (78 %), QuartzCore 266 of 504 (53 %), Metal 123 of 236 (52 %), CoreFoundation 162 of 636 (25 %; CF is C), CoreData 72 of 313 (23 %).  A selector that exists is not the same as a method that behaves right: this number is an upper bound.

SwiftUI is the single biggest item: no other open implementation exists.  Reef's covers 2,208 of the 2,390 SwiftUI names of the sample applications (92 %); 11,351 exports; it imports nothing of RenderBox and draws through AppKit, CoreGraphics, CoreText.

## 4. What the host layer needs, and a pearOS host

`libreef-appkit-host.so`: one export, `reef_appkit_host_interface(24)`, returning a table of version 24 and **317 function pointers** (`reef-src/src/appkit-host/table.cpp`, `interface.h`, `host.h`).  The Mach-O side reaches it through `reef_host_symbol("reef_appkit_host_interface")` of Reef's libSystem; CoreGraphics' `__reefAppKitHost` hands it to AppKit, CoreText and QuartzCore.  Reef's small dylibs in `usr/lib` (libcups, libz, libsqlite3, libexpat, libxml2 ...) are also wrappers: they call `reef_host_symbol("libcups.so.2")` and friends, so they are Linux libraries behind a Mach-O name.

The 317 entries, by group:

| group | entries | what it does in Reef | pearOS replacement |
|---|---|---|---|
| windows | 64 | create, size, title, min and max size, show, paint request, activation, move, minimise, maximise, cursor, text input, full screen | SkyLight client / `libwsclient` to our WindowServer (windows, activation, cursors, text input exist) |
| 2D drawing (`reef_ui_gc`, paths, strokes) | 47 | `ui::Canvas2D` of the toolkit: Skia on GLES, or into a PDF | Skia (BSD-3) or our CoreGraphics rasteriser; target our GL ES compositor surface |
| fonts, text, paragraphs, shaping | 41 | fontconfig + FreeType + HarfBuzz, match cache, fallback, metrics, shaping, glyph drawing | FreeType + HarfBuzz (both permissive) without fontconfig: a font table of our own files, plus the font decisions of the owner (the Mac fonts are Apple's files) |
| OpenGL | 23 | contexts and surfaces below or above a window, DMA-BUF textures | our EGL / GLES path of WindowServer; DMA-BUF becomes IOSurface-like shared buffers |
| planes, glass, blur, overlays | 14 | layers, glass material behind windows | `QuartzCore` + `Solarium` + WindowServer blur/glass (already ours) |
| menus, status items | 11 | D-Bus menus, StatusNotifierItem | our menu bar and NSStatusItem path (the real Apple protocol, not D-Bus) |
| PDF | 11 | `PdfWriter` (PDF 1.7, PDF/A-2b, tagged, encrypted) | reuse as is (portable C++) |
| clipboard, drag and drop | 9 | Wayland data offers | `pboard` and our drag protocol |
| video, camera, audio | 9 + 4 + 21 | VA-API, V4L2, PulseAudio, libsndfile | later: `CoreAudio`, VideoToolbox of ours; skip for the first milestone |
| images | 8 | decoders, encoders, icons, symbols | `ImageIO` (own) and libpng/libjpeg or Apple's open formats |
| displays, frame clock, input, desktop services, dialogs, event loop, GPU log | 6, 5, 6, 6, 4, 2, 2 | DRM vblank, scrollers, MIME, launch, file chooser | WindowServer display list, kqueue, LaunchServices, our open and save panel service |
| other (initialize, theme, DMA-BUF, key sending, ...) | 21 | | small |

Size, from the lines of the reconstruction in our repository: the C++ of the host is **17,147 lines in 64 files** (20.5 K with headers).  The core a first window needs (application, windows, planes, blur, graphics, paths, text, paragraph, fonts, images, input, menus, gl, clipboard, drag, displays, dialogs, desktop, table) is about **8,600 lines**; PDF (2,427) is portable; video (3,800), sound, camera, JPEG 2000, D-Bus menu, MPRIS and status item (630) are Linux specific or later.  Under it sits the public toolkit (`cutefish-toolkit`, BSD-3, 2.1 MB repository, Skia third party code) whose platform layer is Wayland and EGL.  On pearOS the host would be a Mach-O library on `libwsclient` + Skia (Skia builds on FreeBSD) instead of an ELF library on Wayland.

Is it feasible: yes, and smaller than the AppKit it serves.  Shape of the work:

1. A Mach-O `libreef-host.dylib` that exports `reef_host_symbol` (Reef's libSystem name; we provide it in our libSystem shim) and returns a table of version 24.  Reef's loader code that populates `reef_ui_callbacks` (draw, pointer, scroll, key, text, window, menu, drag, frame ...) is the contract.
2. Windows and input first (64 + 6 entries) on `libwsclient`.  Our WindowServer already speaks windows, input and a GL ES compositor; the glue is the callbacks.
3. Drawing: `reef_ui_gc` on Skia into a shared buffer that WindowServer composites.  The glyph part comes from FreeType + HarfBuzz.
4. Everything else is grown by the apps that need it.

This is the part where Reef saves little and pearOS must write: about 8 to 10 K lines of C++ for a usable host, against reimplementing AppKit (millions of lines for Apple, 5.9 MB of binary for Reef).  The host is also the place where our rule 8a bites: Reef's host table is Reef's own protocol, a pearOS-internal interface between Mach-O frameworks and a native library.  Everything the outside world sees (windows, pasteboard, drag, menus, Apple events, XPC) must stay the real Apple protocol; the host entries must call our real implementations of those, not D-Bus replacements.

## 5. The smallest experiment (lab VM, 2026-12-15)

Set-up: `ssh -p 2222` lab VM (FreeBSD 14.5, darwinator loaded, `kern.darwinator.dyld=1`, `use_cache=1`).  I did **not** change any sysctl, load any module or reboot; the cache is on, so libSystem, libobjc, libdispatch and the rest of the system layer are Apple's, from the cache (the VM's `cache4` disk).  Everything is in `/root/reef-eval` and `/root/rs` on the VM (my own directories).  A Mach-O program is built with `clang` + `ld64.lld` (llvm21) as in `darwinator/tests/macho-toolchain`.

What I made:

* **A shim `libSystem`** (`/root/rs/S`, a Mach-O dylib that re-exports Apple's `/usr/lib/libSystem.B.dylib`) with the 62 names that only Reef's libSystem exports (`epoll_*`, `eventfd*`, `timerfd_*`, `ppoll`, `inotify_*`, `reef_host`, `reef_host_symbol`, `__reef_*`, a few math names), all returning -1.  The libraries of Reef were copied and their load commands patched in place (`patch.py`): `libSystem` to the shim, `libobjc` to a second shim with `_reefTraceRetainsOf*`, weak dependencies to a missing path.  The six frameworks that matter import only 15 distinct names from libSystem that Apple's lacks (CoreFoundation 10, Foundation 2, CoreGraphics 1, AppKit 3, libobjc 3, CoreText 0, QuartzCore 0), plus `inotify_*` for CoreServices; this is the whole ABI gap below libobjc.
* A test program that only links libSystem and `dlopen`s the Reef files.

Results:

| step | result |
|---|---|
| Reef `CoreFoundation` | `dlopen` ok.  `CFStringCreateWithCString` (UTF-8, `héllo reef`, length 10), `CFArrayCreateMutable` + append, `CFPropertyListCreateData` XML: the exact Apple plist document (250 bytes).  **`CFRunLoopGetCurrent` crashes (illegal instruction)**: the run loop is built for Linux (`epoll`, `eventfd`, `timerfd`), my stubs return -1. |
| Reef `Foundation` (with `CoreServices`, `CFNetwork` also from Reef, Swift overlay dropped) | `dlopen` ok after one fix.  First failure was `_AEPutKeyDesc` (Apple's CoreServices does not export it: Reef's does), then `_inotify_init1` from Reef's CoreServices.  With the Swift overlay in, Apple's libswiftCore and Reef's both load and the process dies (300 "class implemented in both" lines, then SIGBUS): **the Swift layers must be replaced together, which needs `use_cache=0`**.  With `libswiftFoundation` made weak: `NSString` works (init, length 26, `uppercaseString` gives "HÉLLO"), and 12 of 15 further cases work (`NSArray` description; `NSNumber`; `NSJSONSerialization` -> `["x","yé"]`; `NSFileManager`; `NSDate`; base64; `NSURL`; `NSPredicate`; `NSNumberFormatter`; `NSLocale`; `NSRegularExpression`; `NSTimeZone`).  Two fail: `NSDictionary`/`NSMutableDictionary` `setObject:forKey:` -> `-[__NSStackBlock__ copyWithZone:]: unrecognized selector`.  Cause not isolated.  An unverified guess: my stub of `__reef_set_block_hook` (a name Reef's libSystem exports for the Blocks runtime), because the object that receives the message is a stack block.  `NSRunLoop currentRunLoop` crashes like CoreFoundation. |
| Reef `AppKit` + `CoreGraphics`, `CoreText`, `QuartzCore`, `ImageIO`, `IOSurface`, `OpenGL`, `CoreImage`, `CoreVideo`, `ApplicationServices`, `libcompression`, `libenchant`, `libcups` (17 Reef files, Apple's libSystem below) | `dlopen` ok after adding `_reefTraceRetainsOf`, `_reefTraceRetainsOfPrefix` to a libobjc shim.  `NSApplication`, `NSWindow`, `NSTextField`, `NSButton`, `NSView` are found in the runtime.  `reef_host_symbol` was asked (at least once) for `libcups.so.2` (a Linux library name) at load.  **`[NSApplication sharedApplication]` dies with SIGBUS** (fault address 0, in code outside the cache, so a Reef image, `rax` holding instruction bytes) **before `reef_appkit_host_interface` is requested**, so the 317 stubs I wrote (which log their first calls) never ran.  Not isolated further (no debugger on a Mach-O process under darwinator; the kernel prints registers and return addresses only). |

So the question "can Reef's Foundation and CoreFoundation replace Apple's" gets: **yes for the data classes, files, JSON, strings, URLs, locale and time zones**; no yet for run loops and blocks; and the replacement is only clean in a world without Apple's cache (`use_cache=0`), because Apple's libSystem pulls Apple's Swift runtime and CoreFoundation in the same process.  The `libobjc` of Reef could not be tried (it is below libSystem's init in the cache world).  The NSWindow/NSTextField step was not reached.

Reproduce: scripts in `~/.pear/wf/reef-eval/tools` (not committed: they patch binaries), sources `shim3.c`, `hosttab.c`, `t1.c ... t5.c`, `/root/reef-eval/src` on the VM.

## 6. What Reef's lower layers mean for us

* **libSystem of Reef: no.**  It makes Linux system calls.  But the frameworks above it use only Darwin names: 15 names (listed in section 5) are not in Apple's libSystem.  pearOS needs a libSystem anyway (our `libsystem` repository has the libclosure runtime, the rest is still in `upstream/`).  Below `libobjc` the Reef libraries want the Apple ABI, which is what darwinator gives.
* **CoreFoundation of Reef: no, build it ourselves.**  It is `swift-corelibs-foundation` 6.0 compiled with `-D__linux__`, so its run loop uses `epoll`; our `CoreFoundation` repository (13.8 K lines, `feature/cf-mac-parity`) can build the same upstream with the Mach branches (`mach_port_t` run loop; darwinator has Mach ports).
* **libobjc of Reef:** 114 KB, 216 exports, 349 functions; only 3 libSystem names beyond Apple's (`reef_allocate_low`, `reef_host`, `reef_report_unsupported`).  Our `libobjc` repository (`feat/objc4`, Apple's objc4 under APSL) is the better base; Reef's is a diff reference.
* **Foundation: the 1.1 MB of Reef's text is what we do not have** (`Foundation` repository: 399 lines).  The method-name coverage (78 % of what the apps use) and the experiment make it the best candidate to take, as a binary first and from source later (`reef-src/macho` rebuilds part of the Mach-O set: 12.2 % of code bytes the same today).
* **libswiftCore (10 MB, 30,663 exports) and the Swift overlays** come from the Swift project (Apache-2.0 with runtime exception); we can get them from swift.org sources instead, which is the right route (the ISO must not depend on a binary built by someone else if the source can be built).
* **SwiftUI (7.2 MB) and Combine, TipKit, Charts, CoreTransferable, FoundationModels, AppIntents** are Reef's alone.  This is where the shortcut saves the most.
* **No libxpc, no IOKit, no SystemConfiguration, a 12 KB SkyLight**: Reef does not help with the system services layer.

## 7. Licences

All from Reef's own `copyright` file (`/usr/share/doc/cutefish-reef/copyright`); the `reef-src/NOTICE` agrees.

| component | licence | for the ISO | for the sale |
|---|---|---|---|
| Reef's own files (AppKit, Foundation, CoreGraphics, CoreText, SwiftUI, Security, SkyLight, Combine, the host, the loader ...), Copyright 2026 Reion Wong | BSD-3-Clause | Ship the binary with the copyright notice, licence text and disclaimer in the documentation (`licenses/reef/LICENSE`) | Allowed; the "no endorsement" clause means the author's name must not be used to promote pearOS |
| `appkit/AKScrollAcceleration.m` | APSL-2.0 (Apple, 1999-2009) | file level obligations: ship its source (`apsl-source/AKScrollAcceleration.m`) and the APSL text | allowed; keep it a separate, marked file |
| CoreFoundation, libdispatch, Swift stdlib and overlays, swift-foundation parts, string-processing | Apache-2.0 (+ Runtime Library Exception for Swift, CoreFoundation) | NOTICE and licence text; mark changes | allowed |
| libc++, libc++abi, libunwind | Apache-2.0 with LLVM exceptions | same | allowed |
| lzfse | BSD-3 (Apple) | notice | allowed |
| Tcl, libtommath | Tcl licence, Unlicense | notice | allowed |
| ICU data and locale code | Unicode-3.0 | notice | allowed |
| libvpx tables | BSD-3 | notice | allowed |
| Lucide icons (2,234 SVG, the SF Symbols stand-ins) | ISC and MIT | notice | allowed |
| curl and sqlite headers | curl licence, public domain | | |
| `cutefish-toolkit` (the host's base), with Skia | BSD-3-Clause (Skia: Google, BSD-3); test fonts OFL-1.1 | notice; test fonts are not shipped | allowed |
| host dependencies on Linux (fontconfig, FreeType, HarfBuzz, Mesa, libva, PulseAudio, libcups ...) | various | irrelevant if the host is rewritten for pearOS; check each (FreeType: choose the FTL/BSD option, never the GPL option) | |
| `cutefish-webkit` and `libreef-webkit-host.so` | **not examined** (WebKit is LGPL-2 / BSD mixed) | must be checked before shipping: rule 6 (no GPL library in a shipped binary) and rule 4 (no LGPL code) | |

Points for the owner:

1. **Provenance.**  The binaries are published by one person with a clean copyright file.  The measurements here (0 identical functions, different UUIDs, no Apple strings) show no copied Apple code.  They do not show how the behaviour was learned (for example by reading Apple's binaries).  Apple frameworks are not published under a licence that allows copying, but interface names, selectors and behaviour seen from outside are widely treated as not copyrightable.  The owner decides whether this level of evidence is enough to ship and sell.  A written statement from the author (clean room or not) would settle it.
2. **`reef-src` is a public repository** (`pearOS-bsd/reef-src`: `private: false`; its README says "private") **and its release `original-f3c1807` holds the binary package.**  Redistribution is allowed by BSD-3 with the notice, but the README and the repository visibility should agree, and "no original binary belongs in this repository" (its NOTICE) is not true for the release.  Decision for the owner.
3. **Binary only.**  There is no source for Reef's AppKit, Foundation, CoreGraphics, SwiftUI.  `reef-src` reconstructs 78 of 199 files (12.2 % of code bytes the same), and says it treats its own files as derived from the binaries.  For pearOS rule 4 ("upstream code goes to `upstream/` with PROVENANCE.md") the binaries would go to `upstream/` in a repository of ours (not in the ISO build tree of a BSD-2 repository), with the origin, sha256 and the licence.
4. **Our rule "no Apple file in repositories":** respected; the evaluation did not copy any Apple file (the cache was only read; the numbers are mine).
5. **Names of Apple's interfaces** inside the binaries (class and method names) are the same as Apple's by design (rule 8a asks for the real ABI), not a problem.

## 8. What the shortcut would save, and the first step

Saves (honestly stated, nothing here runs a window yet):

* **SwiftUI, Combine and the other 100 frameworks of the application set**: 57 MB of Mach-O that nobody else offers; 92 % of the SwiftUI names the sample applications import.  Not possible for us to write in any time frame.
* **Foundation** (5.5 K methods, 78 % of what the sample applications call) and **CoreGraphics / CoreText / ImageIO / Security** C interfaces (about 1,300 functions): years of work; our repositories hold 399 lines of Foundation and nothing of CoreGraphics and CoreText.
* **An AppKit class layer** (424 classes, 10.8 K methods, 64 % of the selectors the sample applications use) as a base to compare with ours (`/open/AppKit`: 59 K lines of ours; 68 of 77 of our imports).  The open decision of NO-MAC-INVENTORY section 4 ("one AppKit, not two") is still open: measure our AppKit's method coverage on the same 16 applications with the same script before choosing.

It does not save: libSystem, libobjc (use ours), CoreFoundation (rebuild), libxpc, IOKit, SystemConfiguration, SkyLight and WindowServer, fonts (the Mac fonts are Apple's files), and the **host layer** (8 to 10 K lines to write, section 4).

Order, smallest first, each step testable on the lab VM:

1. **Shim and loader test in a repository**: a `reef-shim` directory in `libsystem` (or a new `compat` area) with the 62 names (return -1 first; `epoll`/`eventfd` over `kqueue` later only if CoreFoundation is not rebuilt), `reef_host_symbol` and the libobjc extras, plus the patch tool and the test programs of this evaluation as a CI job on the FreeBSD VM action.  Binaries go to `upstream/reef` with `PROVENANCE.md`, not into git history of a BSD-2 repository, until the owner decides point 2 of section 7.
2. **Run with `use_cache=0`** on a temporary VM or the day the lab VM is free: Reef's Swift runtime + libc++ + CoreFoundation + Foundation + libobjc (or ours) over our own libSystem pieces.  Success criterion: the working cases of section 5 plus the dictionary cases and an `NSRunLoop` timer.
3. **Rebuild CoreFoundation from swift-corelibs with the Mach branches** in our `CoreFoundation` repository; Reef's binary stays as the reference for differential tests (same plists, same strings).
4. **Isolate the AppKit crash** (find the Reef image and function of the SIGBUS with a darwinator exception dump, or add a handler in the test) and implement the host table with windows and input only (70 entries) on `libwsclient`, drawing into a plain buffer; goal: one `NSWindow` + `NSTextField` on our WindowServer, `wsshot` to prove it.
5. Measure our own AppKit against the same 16 applications with `tools/sel.py` (section 9), then decide "one AppKit".

## 9. Method, files and limits

Inputs: `reef.deb` (downloaded with `gh release download`; sha256 above; also `toolkit.deb`, 3,531,548 bytes, from the same release), the dyld cache of macOS 26.7.2 (`~/.pear/dsc`), the pickled symbol tables of the earlier inventory (`~/.pear/nomac/py`: 40 programs of ISO 29, 26 Apple programs of the disk, 67 executables of 16 applications under `~/Downloads/macapps` and `~/Applications`), the sources of `reef-src`.  Nothing of Apple's was copied into a repository; nothing downloaded is committed.

Tools (all in `~/.pear/wf/reef-eval/tools`; Python 3, no third party libraries):

* `inv.py` (Mach-O inventory), `cmp.py` (exports against the cache), `fs.py` (function starts, byte comparison with the cache), `objc.py` (Objective-C class and method lists from a file and from the cache, with relative method lists, the cache's selector base and lists of lists), `real.py` (method sizes and coverage), `need.py` / `need2.py` (our needs against Reef's exports, constant-return detection), `sel.py` (selectors of applications), `clos.py` (what Reef's frameworks import from libSystem and libobjc that Apple's lack), `patch.py`, `patchset.py`, `patchclos.py` (load command patching for the experiment).

Limits, stated plainly:

* Name presence is not behaviour; selector coverage is an upper bound; "constant-return function" is a pattern, not proof of a stub.
* The Apple method counts include private classes and categories, and three of the cache's method lists could not be read.  The per-class "shared" percentages are therefore a lower bound of public API coverage.
* "Names in both" for an install name that the cache does not hold as a file (libswiftFoundation, SkyLight partly) are `-`.
* The sample applications are sixteen programs (one, MyGo Music, had no selectors in the file read); the programs of ours come from ISO 29.
* The experiment ran on the cache world (Apple's libSystem, libobjc, libdispatch, libicucore below), never on `use_cache=0`; the AppKit crash is not explained; the two dictionary failures are not explained; no window was created; the Mac VM was not used (5 GB available, the rule asks for 10).
* The webkit parts of the package were not looked at.

## 10. Round 2 (2026-12-15): Reef on our own libraries, and a window

The owner decided (2026-12-15) to use Reef's frameworks as the shortcut for the middle layer, kept their licences and notices, and asked for the author's name
(Reion Wong) in a NOTICE.  The work lives in a new repository, **pearOS-bsd/reef-frameworks** (BSD-2-Clause for our code; `upstream/reef` holds the package unchanged,
sha256 `17890f00...`, with `PROVENANCE.md` and `NOTICE`).  Details: `docs/HOST.md`, `docs/LAB.md`, `docs/SHIM.md` in that repository.

### 10.1 What now works (lab VM, `kern.darwinator.use_cache=0`, a chroot that holds no Apple file)
* **Foundation and CoreFoundation of Reef on our own libSystem (branch `feat/no-mac-m1`), libobjc (`feat/objc4`), libdispatch (`feat/macho-dylib`)**: 15 of 15 small cases
  (section 5 had 12 of 15), including both dictionary cases, `NSRunLoop`, `CFRunLoop` timers (one-shot, repeating, stop).
* **`[NSApplication sharedApplication]`, an `NSWindow` and an `NSTextField` on our WindowServer** (a private headless instance; software compositor): a window with the
  traffic lights and a text field with text, a click into the field and five typed keys.  Screenshots in the repository (`docs/img`).  No Apple file anywhere.

CI: `reef-frameworks/.github/workflows/lab.yml` rebuilds the whole root from sources on a GitHub FreeBSD VM (10 minutes) and runs these checks under darwinator; green (run 49540501222), screenshots as an artifact.

### 10.2 The causes found
| symptom of section 5 | cause | fix |
|---|---|---|
| `[NSApplication sharedApplication]` SIGBUS at address 0, `rax` holding instruction bytes | the experiment's stub for `reef_host` was a **function**; Reef's CoreGraphics, AppKit and libobjc read it as a pointer to the host table (`(*reef_host)->slot(...)`) | `libSystem.R` defines `reef_host` as a pointer to a 0x800 byte table with the slots found by disassembly (0x250 host_symbol, 0x268 allocate_low, 0x580 loader path, 0x588 launch items, 0x5d0 report_unsupported) |
| `-[__NSStackBlock__ copyWithZone:]` (dictionaries) | Foundation sends messages to blocks (`-[NSDictionary keyEnumerator]` is made of one); the block classes sit on the arrays `_NSConcreteStackBlock` ... of libsystem_blocks.  On the Mac they are in the dyld cache (objc treats the cache as known).  Without it the arrays are empty memory (the guess about `__reef_set_block_hook` in section 5 was wrong) | `libobjc.R` builds `NSBlock`, `__NSStackBlock__`, `__NSMallocBlock__`, `__NSGlobalBlock__` in place with `objc_initializeClassPair` |
| `CFRunLoopGetCurrent` illegal instruction | the run loop calls `epoll_create1`, `eventfd`, `timerfd_create`, `epoll_ctl`, `epoll_wait`, `ppoll` with Linux's numbers and the packed 12 byte `epoll_event`; the stubs returned -1 and the code halts | `shim/linux_io.c`: the same calls over kqueue (a timerfd is a kqueue with one timer; kqueues nest), pipes for eventfd.  Reef's binary stays; rebuilding CoreFoundation with Mach ports (the `CoreFoundation` repository) stays the goal |
| the Swift layers (section 5: "must be replaced together") | with `use_cache=0` only Reef's Swift runtime is loaded | confirmed: no cache, no clash |

### 10.3 What the lower layers still lack (measured on the closure of Foundation, CoreServices, CFNetwork, libc++ and the Swift runtime)
163 names that Reef imports from libSystem were missing from our libSystem; 30 remain after the lab's stopgaps, all lazy: libm (100: openlibm builds as a stopgap), libunwind
(LLVM's, built as a stopgap), compiler-rt 128 bit division, os_log, `getsectiondata`, `memset_pattern16`, `select`, DNSService*, CommonCrypto, copyfile, libsystem_info
(83 of 431 exports), `libdispatch_init` not called by libSystem's initializer.  The two-level binding of dyld 4 is eager for all of them at `dlopen`.  The ICU of
`thirdparty` (libicucore.A, Apple's API, built from open sources) replaces Reef's libicucore wrapper (which forwards to a Linux `.so`), and so do zlib and the other
wrappers in `usr/lib` (`reef_host_symbol` maps a Linux library name to `$REEF_HOST_DIR/<name>.dylib`).

### 10.4 The host table for pearOS
`host/reef_host.c` (about 900 lines of C): 77 of the 317 entries (start, loop, screen, windows, input, the 2D context, text) on `libwsclient`, with a software rasteriser and
`stb_truetype` on font files of the system (Inter, DejaVu Sans Mono; no Apple font).  The first call of every other entry is logged (`REEF_HOST_LOG=1`); one window with a text
field asks for 9 more (`hostInstanceSetShownInDock`, placement, transient parent, user resizable, minimum and maximum size, text input, frame statistics, frame clock).

### 10.5 Next
1. Move the stopgaps to their owners (libm, libunwind, compiler-rt, os_log, libsystem_info, `libdispatch_init` in libSystem's initializer, block classes in libobjc/libsystem_blocks).
2. Rebuild CoreFoundation's run loop with Mach ports: **measured now**: the `CoreFoundation` repository (`feature/cf-mac-parity`, `tools/build.py --apple-branches`, Mach paths) builds on the lab VM (107 of 107 files, 2,512 exports) and has 815 of the 822 names that Reef's other frameworks import from CoreFoundation; the 7 missing are `__CFCalendarCreateDateByAddingDateComponentsToDate`, `__CFCalendarGetNextWeekend`, `__CFCalendarIsDateInWeekend`, `__CFLocaleCopyListPatterns`, `_OBJC_EHTYPE_$_NSException`, `_reefTypeSize` and `__CFRunLoopWatchDescriptor`.  The last one is the real work: Reef's AppKit gives its host descriptor to the run loop with it and makes a version 1 source whose "port" is that descriptor; on Mach ports the descriptor needs a bridge (a thread or a kqueue watcher that sends to a Mach port) before AppKit's events arrive.  Until then Reef's own CoreFoundation runs with the epoll names over kqueue (10.2).
3. More host entries by what programs ask: resizing, menus and the status item on our real Mac protocols, the clipboard (`pboard`), drag, paragraphs and `face*` for CoreText, planes and glass on QuartzCore/Solarium.
4. The decision of section 8 step 5 (one AppKit, not two): measure our AppKit's selector coverage on the 16 applications with `tools/sel.py`.
5. SwiftUI and the other frameworks of the package are untested on our libraries: try a SwiftUI hello window next.
