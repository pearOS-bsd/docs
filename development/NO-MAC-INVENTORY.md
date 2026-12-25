# Running without a Mac

The goal is an image that needs no file from a Mac. A Mac is used only as the reference for tests. Today the desktop still needs a disk made from your own Mac.

## Built by us

| part | source |
|---|---|
| dyld | Apple's open source |
| Swift runtime, libobjc, libdispatch, libc++, libxpc | default in the image scripts |
| open-source libraries of the dyld cache | `thirdparty` release `cache-libs` |
| cfprefsd, trustd, secd, securityd and other daemons | `d`, `Security` |
| fonts, symbol glyphs | `fonts`, `glyphs` |
| ICU data, feature flags, time zones | see [Cache-free items](CACHE-FREE.md) |

No ISO has been built with the Swift runtime.

## Built but not used by the system

- Our `/usr/lib/system` (libSystem and the libraries under it) is installed in `/usr/share/pearos/system-root`. Nothing loads it by default. See [/usr/lib/system](USR-LIB-SYSTEM.md).
- Our CoreFoundation is installed there and in `/usr/local/lib/pearos-cf`. Mac programs load Apple's from the shared cache. See [Core Foundation](COREFOUNDATION.md).
- Our AppKit is installed as `/open/AppKit`. Only programs rewritten by `open-patch.py` load it. Other Mac programs load Apple's from the shared cache.

## Taken from the Mac

`macdeps` copies these to a disk labelled `MACCACHE`. They are never in a repository or in the image.

| item | used for |
|---|---|
| dyld shared cache | the Mac frameworks that are not rebuilt, including AppKit, CoreFoundation, Foundation, CoreGraphics, CoreText, SwiftUI and the private frameworks |
| AppKit, SwiftUI, CoreUI and QuartzCore resources | nibs, asset catalogs, glass shaders |
| `CoreTypes.bundle`, `SystemAppearance.bundle`, `Keyboard Layouts` | type icons, system colours, keyboard input |
| fonts | used in place of ours when present; `wsbsd_fonts="own"` in `/etc/pearos.conf` keeps ours |
| audio components, sounds | CoreAudio client, `AudioComponentRegistrar`, `systemsoundserverd` |
| ViewBridge, Quick Look, WebKit services, Open and Save panel service | remote views |

Without this disk no Mac program of the desktop runs.

## Minimal root with no Apple file

A root built only from our sources runs C programs, the Mach-O daemons under launchd and Apple's open-source commands, with `kern.darwinator.use_cache=0`. `d/darwin/no-mac/assemble.sh` builds it; `m2.sh` and the `no-Mac M2` workflow test it.

```sh
sh libsystem/tools/build.sh dyld /root/oss /root/m1root
sh WindowServer/demo/build-macho.sh /root/m1root /root/oss SkyLight
sh WindowServer/demo/m1.sh /root/m1root /root/m1out
sh libsystem/test/run.sh /root/oss /root/m1root
```

![A window drawn by a Mach-O program with no Apple file](img/nomac-m1-window.png)

Test a library without the cache only with `kern.darwinator.use_cache=0`. A chroot alone still gets the cache that is mapped.

## Replacing a library on a real Mac

dyld replaces a library of the shared cache with a file only when the cache allows it. On a customer Mac the only replaceable library under `/usr/lib/system` is `libdispatch.dylib`. `libSystem.B.dylib`, `libsystem_secinit` and `libsystem_sandbox` are protected even on development caches. Source: `dyld/DyldProcessConfig.cpp`, `isOverridablePath()`.
