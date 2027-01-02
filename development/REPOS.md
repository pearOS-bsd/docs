# Repositories

All are under <https://github.com/pearOS-bsd>. One repository is one thing with its own build and tests. `iso` downloads the others by name.

## Kernel, boot and runtime

| repository | contents |
|---|---|
| `base` | base system and kernel built from FreeBSD source |
| `darwinator` | kernel module that runs Mach-O programs |
| `dyld` | Apple's dyld built here, cache and SDK tools |
| `ploader` | boot loader, forked from rEFInd |
| `libsystem` | libSystem and the libraries of `/usr/lib/system` |
| `libdispatch`, `libobjc`, `libcxx`, `libxpc`, `swift-runtime` | runtime libraries |
| `thirdparty` | ICU, zlib, libxml2, sqlite3 and other open libraries |

## Frameworks

| repository | contents |
|---|---|
| `CoreFoundation`, `Foundation`, `CoreServices`, `Security`, `SystemConfiguration`, `CFNetwork` | the framework of the same name |
| `CoreGraphics`, `CoreText`, `ImageIO`, `IconServices`, `LaunchServices`, `CoreUI` | graphics, icons, file types, asset files |
| `IOKit`, `IOSurface`, `HIToolbox`, `PrivateFrameworks` | hardware access, events, private frameworks |
| `CoreVideo`, `CoreData`, `PreferencePanes` | partial, not in the image: pixel buffers and the display link; an early import of Cocotron's Core Data; `NSPreferencePane` |
| `OpenDirectory` (no repository) | in `Security/opendirectory`: the C interface and the classes `ODSession`/`ODNode`/`ODRecord`/`ODQuery`/`ODContext` (528 of 556 names; no `ODConfiguration` family); `DirectoryService.framework` is not done |
| `SDK` | headers and compatibility frameworks |
| `Metal`, `metal2vulkan` | Metal over Vulkan, shader translation |
| `CoreAudio`, `CoreWLAN`, `IOBluetooth`, `IOPS`, `DisplayServices`, `DoNotDisturb` | the frameworks behind Control Center; mostly planned |

## UI and programs

| repository | contents |
|---|---|
| `WindowServer`, `SkyLight` | window server and window protocol |
| `QuartzCore`, `Solarium` | Core Animation, Liquid Glass |
| `UIFoundation`, `AppKit` | text system and UI toolkit |
| `SwiftUI`, `reef-frameworks`, `reef-src`, `hostlib` | SwiftUI and the Reef frameworks it can use |
| `WebKit` | notes and tools for WebKit |
| `open` | app launcher and `/open/AppKit` |
| `apps` | Dock, Finder, menu bar, login window and applications |
| `d` | launchd and the other daemons |
| `cmds` | Apple's open-source command line tools |
| `fonts`, `glyphs`, `icons-gpl` | fonts, symbol glyphs, settings icons |

## Build, test and documentation

| repository | contents |
|---|---|
| `iso` | installer image |
| `macdeps` | scripts that take Apple's files from your own Mac |
| `tests` | runs real Mac apps and compares |
| `docs` | this documentation |
| `research`, `codemap`, `pearos-skill` | notes and probes, code map, agent instructions |

## Other

| repository | contents |
|---|---|
| `package-repo`, `pkgbuild`, `AppStore-Backend` | packages and App Store |
| `virtio`, `reims-vgpu`, `clevo_wmi`, `AirDrop`, `kext` | drivers and AirDrop |
| `dynldr`, `xnubsd`, `hackstage-2026` | running Mac programs on Linux, side projects |
| `misc` | not used |
