# The easiest things of the pearos.xyz/bsd graph to finish (2026-12-01)

Order of effort, easiest first.  These are estimates from what exists in the repositories, not measurements.  "Mac program" tests mean: a Mach-O program that uses the Mac's API must see the same behaviour.

## Done on the night of 2026-12-01
| item | how |
|---|---|
| mDNSResponder | Apple's own source as FreeBSD's package, its socket linked to where the Mac's libSystem looks; a Mach-O program registers a service and browses it (`d/bsd/mdnsd`) |
| dyld | Apple's dyld-1378 built here, in the image with a check and the Mac's as fallback (`dyld/docs/BUILD-FROM-SOURCE.md`) |
| menu bar | one bar instead of two (`apps/controlcenter-cocoa`) |

## Started on 2026-12-01 (daytime), not finished
| item | state | next |
|---|---|---|
| diskarbitrationd | Apple's daemon builds and answers a Mac client (`d/darwin/diskarbitrationd`); **off in the image**: with it, the Dock does not appear at some boots.  It was NOT easy | why `lsd`'s first request gets no reply; then real disks (GEOM behind `IOMedia`), mount, eject |
| Preview | images open in the image (`/Applications/Preview.app`, `apps/preview-cocoa`) | PDF pages stay white; opening from the Finder |

## Easy (an existing source or API to stand on)
| item (graph) | why it is easy | first step | what blocks "done" |
|---|---|---|---|
| fseventsd (red) | darwinator already answers `/dev/fsevents`; FreeBSD has kqueue vnode events | feed the clone descriptor from a watcher | recursive watching with kqueue costs one descriptor per file |
| powerd (red) | FreeBSD ACPI gives battery, lid, sleep; a stand-in takes the service today | answer the `IOPS` calls from `sysctl hw.acpi` | the `IOPS` repository is still empty |

## Last (owner, 2026-12-01: only after the system is stable)
| item (graph) | why it is easy | first step | what blocks "done" |
|---|---|---|---|
| Software Update (red) | the system updates with `pkg` and a new image | decide what an update is on pearOS | a decision of the owner, then the Mac's `softwareupdate` command line |
| Installer (red) | `iso` makes the image; installing is copying it to a disk with a boot loader | a text-mode installer that partitions and copies | choosing the disk safely; a Mac-like window later |

## Medium
| item | what exists | work |
|---|---|---|
| CoreFoundation (amber to blue) | `CoreFoundation` repository: builds, loads and passes `tools/cfcheck` on pearOS; 2152 of 3074 exports | behaviour tests, `cfprefsd`/`distnoted` wiring, missing exports, then overriding the cache's copy |
| libdispatch, libobjc, libc++, libxpc (amber) | Apple or LLVM open sources in `upstream/` | same build method as dyld; each needs the cache override below |
| securityd, trustd (red) | Apple's Security sources (ravynOS copy in `Security/upstream`) | large code base; keychain files and trust settings of the Mac |
| Core Audio, coreaudiod (red) | the real HAL is measured (`CoreAudio/tools/audio-probe`); FreeBSD `sound(4)` | write the HAL server; coreaudiod is closed |
| bluetoothd (red) | FreeBSD netgraph Bluetooth | closed protocol on the Mac side: measure first |
| System Settings, mds (red) | none | large; `mds` and its query language are closed |

## Large or not possible
* WebKit, Safari: WebKit is open source and very large.
* Sandbox, APFS: kernel work; APFS is closed (read-only open implementations exist elsewhere, under other licences: check before use).
* iBoot, sepOS: firmware of Apple's hardware; a PC does not have it.

## One blocker under every "amber to blue"
Apple's libraries come from the shared cache, already bound to each other.  A library of ours takes the place of the cached one only if dyld overrides it (our dyld could: **not studied**), or if every library is on disk with `use_cache=0` (all of them must exist).  Studying the override in our dyld is the most useful next step for the amber boxes.
