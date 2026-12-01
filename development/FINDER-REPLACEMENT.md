# Goal: a Finder written for Cocoa, indistinguishable from the real one, able to replace it on a real Mac

Proposal of the owner (2026-12-01): "the Finder's desktop is not accurate; do we not write another one in Cocoa, like the Mac's, that can replace the Mac's?"  The same goal and method as the Dock (`DOCK-REPLACEMENT.md`).

## Why
`apps/finder` is built with GNUstep (`gnustep-config`, `-lgnustep-gui`): 17.7 k lines, of which 14.3 k are `Finder_Generated.mm` (declarations from the decompiled Finder, mostly empty bodies) and about 3.4 k real code.  It draws with GNUstep's AppKit (`back-wsd`), so every control, menu, text field, icon label and selection looks like GNUstep's, and it cannot run on a Mac to be compared there.
On pearOS a Mach-O program runs on the real AppKit of the Mac (shared cache): `apps/preview-cocoa`, `apps/controlcenter-cocoa`, `apps/dock-cocoa`.  A Finder written as one Objective-C source for AppKit gets the real look for free and can be put next to the real Finder on the Mac VM (job `com.apple.Finder`), as the Dock was.

## Plan (milestones; each one is checked against the real Finder on the Mac VM 26.7.2)
1. **Desktop** (what is not accurate today): the desktop window at level -2147483603 (as measured), the icon grid (spacing, label wrap, label colour over the wallpaper, selection, drag, rename, sort / clean up, `.DS_Store` of the desktop), the volume icons, the context menu.  Ground truth: screenshots and the accessibility tree of the real Finder on the same files (Mac VM: `screencapture`, AXUIElement; TCC rows exist).  The wallpaper is the Dock's, not the Finder's.
2. **Browser windows**: toolbar, sidebar, icon / list / column / gallery views, path bar, status bar, Quick Look, Get Info.
3. **The rest**: Services and the menu bar items, Go to Folder, Trash behaviour, the Mach services and notifications the real Finder provides and uses (traced with dtrace like the Dock).

## Constraints (same as the Dock)
* No Apple file in the repository; the code is ours (BSD-2-Clause); structure learned from tracing and from the decompiled Finder in `Finder_Generated.mm`, not copied.
* One source for pearOS and macOS (`apps/finder-cocoa`, built on FreeBSD with the open header tree like `preview-cocoa/build-bsd.sh`, and with `clang` on the Mac VM).
* The GNUstep Finder stays until the new one passes the same checks, then it is removed (owner's decision pattern of 2026-11-27 for the Dock).
