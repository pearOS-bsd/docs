# Licences

What we write is BSD-2-Clause. Code we take from others keeps its own licence.

## Zones

| zone | contains | licences | rule |
|---|---|---|---|
| ours | `darwinator`, `dyld`, `d`, `SkyLight`, `WindowServer`, `AppKit`, `open`, `QuartzCore`, `CoreUI`, `SDK`, `apps` ... | BSD-2-Clause, plus MIT / ISC / Apache-2.0 / APSL-2.0 files kept as they came | these mix freely in one program; APSL files stay APSL (changes published), Apache files keep their notices |
| GNUstep (old path) | `libgnustep-base`, `-gui`, `-back`, `-corebase`, Opal, GNUstep QuartzCore | LGPL-2.1 (one GPL file: `libs-gui/Source/GSIconManager.m`) | dynamic linking only; licence text and source offer in the image; the user can replace the library |
| Apple, closed | the dyld cache, `/usr/lib/dyld`, `.car` files, binaries | Apple | taken from the user's own Mac by `macdeps`, never distributed |
| GPL | Darling, GNUstep tools and tests, FFmpeg built with x264, libdvdnav, libao ... | GPL | a process that loads a GPL library becomes a GPL work, and APSL 2.0 cannot be combined with GPL (the FSF lists it as incompatible) |

Upstream engines under GPL or LGPL may be used where the licence is adapted to them, kept unmodified in `upstream/`.
Zones talk through IPC (the window server socket, XPC), not through shared code.

## The check

`iso/licenses/audit.sh ROOT` lists the libraries each shipped binary loads (ldd, otool -L; transitive ones count) and
fails on GPL ones. The table is `iso/licenses/libs.tsv`. Pass the root of the image: without an argument it audits
the running machine.

## Known problem

The last audit of the GNUstep-path binaries (not re-run since) found that `TopBar-gnustep` loads FFmpeg (libavcodec, libavformat) with x264, x265, libdvdnav, libdvdread, libao and libjbig,
through FreeBSD's `gnustep-base` / `gnustep-gui` packages. The fix is to build GNUstep without FFmpeg and DVD support
(in `iso/ci/gnustep-setup.sh`) or to remove the GNUstep path.

## Per repository

Every repository has `LICENSE` (BSD-2-Clause for our code) and, where it holds third-party source, `PROVENANCE.md`
(origin, commit, licence, number of files).
