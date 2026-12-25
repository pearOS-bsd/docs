# Reef's frameworks

The package `cutefish-reef` (`reef.deb`, release `original-f3c1807` of `pearOS-bsd/reef-src`, sha256
`17890f00b785a0a2c1566e80390915d75e1dce52b2f6f8f0db35ad936dcb7d8c`, BSD-3-Clause, Copyright 2026 Reion Wong) ships
Mach-O AppKit, Foundation, CoreGraphics, CoreText, SwiftUI and more. The repository `pearOS-bsd/reef-frameworks` holds it
unchanged in `upstream/reef` with `PROVENANCE.md` and `NOTICE`, plus our code (BSD-2-Clause). **The pearOS image does not
use these frameworks** (it uses the Metal shader front end of Reef, in `upstream/reef-msl` of `Metal`).

Related: [NO-MAC-INVENTORY.md](NO-MAC-INVENTORY.md), [NO-MAC-ROADMAP.md](NO-MAC-ROADMAP.md).

## What works

On a FreeBSD VM with `kern.darwinator.use_cache=0`, in a chroot with no Apple file (`reef-frameworks`
`.github/workflows/lab.yml` rebuilds it from sources):

* Reef's Foundation and CoreFoundation on our libSystem, libobjc and libdispatch: 15 of 15 small cases (strings,
  arrays, dictionaries, numbers, JSON, files, dates, base64, URLs, predicates, formatters, locale, regex, time zones,
  run loop timers).
* `[NSApplication sharedApplication]`, an `NSWindow` with an `NSTextField` on our WindowServer (headless, software
  compositor): traffic lights, text, a click and typed keys.

SwiftUI and the other frameworks of the package are not tested on our libraries. Details: `docs/HOST.md`, `docs/LAB.md`,
`docs/SHIM.md` in that repository.

## What the package is

199 Mach-O files (57 MB), 53 Swift libraries, 2,234 Lucide SVG icons used as SF Symbol stand-ins, and Linux libraries
for the host.

* It is a reimplementation: of 9,736 AppKit functions of 24 bytes or more, none is byte-identical to Apple's
  (Foundation 2 of 5,649; CoreGraphics, CoreText, Security, libobjc, CoreFoundation 0; SwiftUI 726 small compiler
  thunks). Every `LC_UUID` differs and AppKit has no Apple copyright string. This does not show how the behaviour was
  learned.
* **Graphics, text, fonts, images, windows and OpenGL are not in the Mach-O files.** They are behind one table of 317
  function pointers (`reef_appkit_host_interface(24)`) in a Linux library (`libreef-appkit-host.so`, 17,147 lines of C++
  in `reef-src/src/appkit-host`) on a Skia and Wayland toolkit (`cutefish-toolkit`).
* Its small `usr/lib` dylibs (libcups, libz, libsqlite3, libxml2, ...) forward to Linux libraries through
  `reef_host_symbol`.
* Its libSystem makes Linux system calls. Its CoreFoundation is swift-corelibs built with `-D__linux__`, so the run loop
  uses `epoll`.
* Binary only: `reef-src` reconstructs 78 of the 199 files (12.2 % of the code bytes the same).

## Coverage

Name presence, not behaviour.

| need | names | present in Reef | not a constant-return function |
|---|---|---|---|
| our 40 shipped programs | 1,119 | 989 (88.4 %) | 952 |
| 26 Apple programs we ran from the disk | 1,169 | 711 (60.8 %) | 689 |
| 67 executables of 16 applications | 14,503 | 9,835 (67.8 %) | 9,509 |

Missing from the names our programs import: `xpc_*`, `dispatch_mach_*`, IOKit registry, SystemConfiguration, `CGS*`,
`CFMessagePort`, `os_*`, `qtn_*`. pearOS has these in other repositories or must write them.

Selectors of the 16 applications that Apple's framework implements and Reef's framework of the same name implements:
AppKit 2,812 of 4,372 (64 %), Foundation 1,322 of 1,703 (78 %), QuartzCore 53 %, Metal 52 %, CoreData 23 %. SwiftUI
covers 2,208 of the 2,390 SwiftUI names of these applications (92 %); no other open implementation of it exists.

| framework | exports | Apple's exports | classes (Reef / Apple) |
|---|---|---|---|
| AppKit | 2,301 | 8,771 | 424 / 2,641 |
| Foundation | 1,325 | 15,511 | 339 / 903 |
| CoreFoundation | 2,370 | 3,074 | 64 / 153 |
| CoreGraphics | 710 | 5,476 | |
| CoreText | 303 | 1,023 | |
| QuartzCore | 220 | 1,963 | 29 / 161 |
| SwiftUI | 11,351 | 19,480 | |

## How ours runs it

| problem | fix |
|---|---|
| `reef_host` is a pointer to a table, not a function | `libSystem.R` gives a 0x800 byte table (slots 0x250 host_symbol, 0x268 allocate_low, 0x580 loader path, 0x588 launch items, 0x5d0 report_unsupported) |
| Foundation sends messages to blocks; the block classes are in the dyld cache | `libobjc.R` builds `NSBlock` and the stack, malloc and global block classes |
| the run loop uses `epoll`, `eventfd`, `timerfd`, `ppoll` with Linux numbers | `shim/linux_io.c` implements them over kqueue |
| Swift and Apple's Swift runtime clash | only with `use_cache=0`, where only Reef's is loaded |

The host table for pearOS is `host/reef_host.c` (about 900 lines, 77 of 317 entries: start, loop, screen, windows, input,
2D, text) on `libwsclient`, with a software rasteriser and `stb_truetype` on free fonts. `REEF_HOST_LOG=1` logs the
first call of every other entry.

## Open work

1. Move the stopgaps to their owners (libm, libunwind, compiler-rt, os_log, libsystem_info, `libdispatch_init` in
   libSystem's initializer, block classes). Some of these now exist in `libsystem` ([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md));
   the lab has not been checked against them in this page.
2. Use our CoreFoundation instead of Reef's. Measured: our repository has 815 of the 822 names Reef's frameworks import
   from CoreFoundation. The real work is `__CFRunLoopWatchDescriptor`: AppKit gives its host descriptor to the run loop
   as the "port" of a version 1 source, which needs a bridge to Mach ports.
3. More host entries (resize, menus and status items over the real Mac protocols, `pboard`, drag, CoreText faces, planes
   and glass on QuartzCore/Solarium), when programs ask for them.
4. Decide between Reef's AppKit and ours (`open/AppKit`): measure ours on the same 16 applications.

The host table is a pearOS-internal interface; everything other programs see (windows, pasteboard, drag, menus, Apple
events, XPC) must stay Apple's protocol, not D-Bus.

## Licences

| component | licence |
|---|---|
| Reef's own files | BSD-3-Clause (notice and licence text; no endorsement by name) |
| `appkit/AKScrollAcceleration.m` | APSL-2.0: ship its source and the text |
| CoreFoundation, libdispatch, Swift, swift-foundation, libc++, libc++abi, libunwind | Apache-2.0 (with exceptions): notice, mark changes |
| lzfse, libvpx tables, ICU data, Tcl, libtommath, curl, sqlite headers, Lucide icons, cutefish-toolkit with Skia | permissive: notice |
| `cutefish-webkit`, `libreef-webkit-host.so` | not examined; check before shipping |

`reef-src` is a public repository and its release holds the binary package, although its README says private.
