# Goal: a Finder written for Cocoa, indistinguishable from the real one, able to replace it on a real Mac

Proposal of the owner (2026-12-01): "the Finder's desktop is not accurate; do we not write another one in Cocoa, like the Mac's, that can replace the Mac's?"  The same goal and method as the Dock (`DOCK-REPLACEMENT.md`).

Function parity (view options, tabs, Go menu, Get Info editing, Recents, search, Put Back ...), checked against the real Finder feature by feature with Mac evidence: `FINDER-PARITY.md`.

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

## Widgets (owner, 2026-12-01: "it must contain widgets like the Mac, compatible with each other")
Measured on the Mac VM (`CGWindowListCopyWindowInfo`): the desktop widgets are **not windows of the Finder**.  They belong to **Notification Center** (pid of `NotificationCenter`), one window per widget at level **-2147483601** (two above the desktop icons' -2147483603), sizes 180 x 180 (small) and 360 x 180 (medium), at x 8 / 188 and y 38 / 218 (the same 8 and 38 margin as the icon grid), window names "Month", "com.apple.weather::com.apple.weather.widget:com.apple.weather", "Featured".  The same process also has the full-screen "Notification Center" window (level 21) for the banners.
So "widgets in the Finder" means three parts that the Mac has and we do not yet:
1. a desktop widget host (Notification Center): the windows above, the edit mode, the placement rules, the preferences (`com.apple.chronod`, `com.apple.notificationcenterui`);
2. `chronod`, the daemon of WidgetKit: timelines, snapshots, the XPC services widget extensions talk to;
3. extension hosting: widgets are app extensions (`.appex`, ExtensionKit / PlugInKit, `pkd`) that the host starts and renders (RemoteViews in a CA context).
Compatibility both ways means the same extension bundles, the same timeline protocol and the same preference / placement files: a Mac's widget extension must run on pearOS, and a widget made here must run on a Mac.  Order: (a) the host with a placeholder widget window at the right level and size (Calendar-like, clock) to fix geometry; (b) `chronod`'s wire protocol, traced on the Mac VM like the Dock's; (c) `pkd` and extension launching.  Not started.

## State (2026-12-02)
Done in `apps/finder-cocoa` (compiles with the real SDK on the Mac VM and builds as a Mach-O on FreeBSD; runs on pearOS on the real AppKit): the desktop (grid, selection, rename, drag, sort, volumes, `.DS_Store` places, accessibility tree equal to the real one's numbers),
the whole menu bar, Finder windows with the four views, sidebar, status and path bars, search, icon size, Get Info, Quick Look window, Settings, Open With, copy / paste / duplicate / alias / compress / trash.
`apps/notificationcenter-cocoa`: the widget host (placement and instances of `com.apple.notificationcenterui` read; Calendar month drawn; placeholders for extensions).
Found on the way: the render server accumulates `geometryFlipped` down the layer tree (a scroll view's document layer inherits the flip: WindowServer `ca_scene.c`), the Dock now draws the wallpaper (the Finder no longer does).
Window (2026-12-02): the Finder window follows the real one item by item (full-height sidebar from `NSSplitViewController`, toolbar groups, status and path bar off by default, preview pane in column and gallery view, list columns and formats, Get Info inspector, Settings panes incl. Sidebar): table and measurements in `FINDER-MAC-TEST.md` ("The window, item by item").

Not done: real WidgetKit extension hosting (chronod, PlugInKit), Tags, Spotlight search (mds), AirDrop / Network / iCloud sidebar items, Burn folders, Share, tabs, full-screen, the real QLPreviewPanel, per-folder icon sizes in `icvp`.

## On the Mac VM as THE Finder (2026-12-02)
The Cocoa Finder was built on the Mac VM with the real SDK and ran there as the Finder (launchd job `com.apple.Finder` replaced by ours, bundle id `com.apple.finder`, nothing under /System touched): 15 of 15 end-to-end scenarios pass, three Finder bugs that only show on a real window server were fixed (empty desktop got no click, rename ended at once, Cmd-A in the search field), the real Finder was photographed for pixel references.  Report, differences and restore steps: `FINDER-MAC-TEST.md`, tools: `apps/finder-cocoa/test/ref/`.
