# Finder pixel comparison with macOS

The goal is that a Mac screenshot and a pearOS screenshot of the same Finder scene are identical, or that each
difference is measured and explained. This page holds the method, the current numbers, what the window server
must do to draw the Finder as the Mac does, and what is still different.

## Method

Both sides are 1280 x 800 at 1x. The Mac reference is the real Finder on the macOS 26.7.2 VM, window bounds
`{180, 64, 1100, 584}` (920 x 520) on `~/Documents/ftest`, `Beta document.txt` selected, sidebar 200 wide,
widgets hidden. Apple's pictures stay on the test machine (`~/.pear/`), never in a repository.

Tools in `apps/finder-cocoa/test/ref/`:

    cd apps/finder-cocoa && sh build-bsd.sh OUT       # on the FreeBSD build VM
    FINDER_BIN=OUT/Finder NC_BIN=... flock /tmp/glvm.lock bash test/ref/capture-pear.sh
    python3 test/ref/compare.py ~/.pear/finder-reference real pear

`capture-pear.sh` takes about 5 minutes and reboots a degraded VM. `ONLY="02-window-icon"` takes some scenes.
Preferences go through the Finder's `pref` aid, because cfprefsd keeps them in memory. `compare.py` masks the
menu bar status items, the Dock, the FPS overlay and a tooltip, and reports the share of pixels that differ by
more than 24 grey levels, with heat maps.

## Current numbers

Mean absolute difference per pixel, 980 x 580 crop, same folder contents and file dates, glass Finder:

| View | Light | Dark |
|---|---|---|
| icon | 3.82 | 4.20 |
| list | 3.41 | 3.68 |
| column | 5.23 | 5.14 |
| gallery | 5.32 | 5.99 |

Remaining differences:

* The view switcher is a four-segment group at 920 pt; the Mac shows one popup.
* List dates read "8:53 AM" where the Mac, in locale `en_US@rg=gb`, reads "08:53" (the guest's locale).
* Sidebar rows under Locations differ (other volumes on the two VMs).
* Sidebar glyphs come from our catalogue (`pearOS-bsd/glyphs`, see `ICONS.md`) and are smaller than SF Symbols.
  Applications and Shared use CoreGlyphsPrivate symbols on the Mac.
* Sidebar and inspector glass tints: the window server's glass is a fitted approximation (`glass_gpu.c`). Light
  is too grey, Dark not blue enough. A fit needs QuartzCore's SDF glass.
* The top row of the window rim is 0.28 white on the Mac, 0.2 here; the outer shadow row in Light differs.
* In Dark, the selected segment's plate is darker than the Mac's.
* The Mac VM draws text file icons as white pages and pearOS draws a text page thumbnail (below).
* Menus and Get Info in Light were not compared: there is no Light reference for them.

## The glass path

AppKit chooses the Liquid Glass layout (floating sidebar, capsule toolbar, 26 pt corners) with
`dyld_program_sdk_at_least` against the version set `0x07E90000` (fall 2025). Apple's open
`AvailabilityVersions` stops at macOS 14.3, so dyld's generated table is extended with rows 14.4 to 26.2
(`dyld/tools/sdk/VersionMap-extra.txt`, `versionmap-extend.py`, applied by `build-dyld.sh`;
`DYLD_VERSIONMAP_EXTRA=0` turns it off).

The table is read once, from the SDK of the main executable
(`ProcessConfig::Process::findVersionSetEquivalent`), so only programs linked with SDK 14.4 or newer change: the
Finder, and Apple's own programs taken from a Mac. Our other programs link with SDK 14.0.

| Switch | Where | Default | Off |
|---|---|---|---|
| extended version map | `build-dyld.sh` | on | `DYLD_VERSIONMAP_EXTRA=0` |
| Finder SDK | `apps/finder-cocoa/build-bsd.sh` | `FC_SDK=26.0` | `FC_SDK=14.0` |
| `/tmp/ca-defer` (the window server paints a glass portal's source above the glass) | `iso/launchd/libexec/macdesktop` | made | `macdesktop_ca_defer=NO` in `pearos.conf` |

Not verified: how the glass path looks in Apple's other SDK 26 programs (QuickLookUIService, installed Mac apps).

Geometry of the glass window on the Mac: radius 26, close button centre at (25.5, 25.5), floating sidebar 8,8
200 x 504 with the content running under it, one view popup, sidebar rows at y offsets from the close button:
Recents 43, Shared 75, Applications 140, Desktop 171, Documents 203, Downloads 235, iCloud Drive 298, AirDrop
427, Trash 459; Back at x +200, Forward +236, title from +267, view popup +611, search +867.

## What the window server does for the Finder

Sources: `WindowServer/src/` and `SkyLight/server/`.

**Shadows and corners.** The window server draws every window's shadow. AppKit sends the parameters in
transaction operation 70 (`SLSTransactionSetWindowShadowProperties`): `com.apple.WindowShadow<Property>
<Active|Inactive>` with Radius, Density, VerticalOffset, RimDensity, RimRadius, InnerRimDensity,
InnerRimRadius, RimStyleHard, InnerRimStyleWhite, ContentAware. A standard window sends Radius 20/12, Density
0.7/0.45, VerticalOffsetActive 18, RimDensity 0.95/0.85, InnerRimDensity 0.2/0.18. Menus send 8, 0.3, 4;
status items send radius 0. The key window is named by `HasKeyAppearance` (78) and `HasMainAppearance` (79).
The corner radius comes from `SetWindowCornerRadius` (102) or a corner mask (72, message 30027). The rim inside
a rounded window is white at 0.2. ContentAware is not implemented.

**Menu bar.** See `MENUBAR.md`.

**Render windows.** Each Core Animation context draws into a render window of its own at the client window's
frame. The render window takes the client window's corner radius and alpha
(`ws_window_set_alpha_parent`): AppKit hides a window by setting its own window's alpha to 0. `FindWindow`
(30014) answers with the client window, so drag and drop finds its target.

**Command stream (`ca_scene.c`).**

* A layer commit record is a delta. The `u32` after the layer object in command 2 is a group mask: groups whose
  bit is clear keep the old values (`CA::Render::Layer::copy_properties`). Bit 0 contents, bit 1 sublayers,
  bit 2 mask flag, bit 3 opacity/hidden/position, bit 4 masksToBounds/geometryFlipped/bounds, bit 13 shadow,
  bit 15 background colour and flags. A layer with opacity 0 hides its sublayers.
* All 41 commands of `CA::Render::Server::CmdStreamMsg::run` are read.
* Animation objects are not decoded. The next record is found by its shape: `02`, an id like the others of the
  commit, a generation near the previous one, `1e`.
* AppKit moves layers such as the automatic focus ring between contexts: an older context takes a layer back if
  its record brings contents and the newer context no longer lists it.
* `CAChameleonLayer` (the Dark window "desktop tint") is painted as a neutral lift of 0.47 times its opacity
  (Mac window background 42,41,42). `/tmp/ca-cham-picture` uses the desktop picture's mean colour instead.
* The `plusL` compositing filter on toolbar bezels adds; `plusD` and `darkenBlendMode` are painted as
  source-over. `vibrantColorMatrix` and `vibrantColorMatrixSourceOver` apply their matrix.
* `CAPortalLayer` is painted only as the source of a glass or a pocket mask.
* `CA::Render::Subtexture` (0x38) is decoded and cut from its texture. An IOSurface-backed texture is not mapped
  by `carender-stub`, so Quick Look's close and full screen buttons are blank.
* NaN corner radius means capsule.

**Scroll pocket.** Content scrolled under the toolbar fades and blurs (`pocket_effect`): the mask is the
`PocketMask` portal source, blurred and sharpened by the portal's colorMatrix; the backdrop is blurred with
sigma up to 2.6 px chosen per pixel; the content is covered with 0.72 x mask of what is behind the scroll view.
On the Mac the fade reaches half at 45 pt from the window top and 1.0 from 75 pt. The pearOS curve is within
0.10 of it (`test/e2e/pocket-mac.txt`, s35). `/tmp/ca-nopocket` turns it off. The Finder runs only its icon view
under the toolbar, with `contentInsets.top` equal to the toolbar height (not while the search scope bar shows).
Not painted: the `variableBlur` of `NSBlurryAlleywayView` at the sidebar edge.

**Toolbar ink.** The tint of a template image is not applied on pearOS (A8 contents keep the colour of their
first commit). The Finder renders its own symbols in ink 233 for Dark, redraws them on
`AppleInterfaceThemeChangedNotification`, and adds the Get Info content to its window only when it is complete.

**Client events.** WindowServer answers `GetPortStreamOutofline` (30117) with whole records up to one message
(`net.local.seqpacket.maxseqpacket` 8192). `wsbridge` ignores SIGPIPE. CreateWindow replies carry the owner's
connection id, which SkyLight needs to send TerminateWindow when a window is finalized; an old `wsbridge` must
not be paired with a new WindowServer.

**Luma reports.** `carender-stub` sends `BackdropDidChangeLuma` (0x9dd9) to every live port of a process. A
program registers one render client per menu, and the toolbar capsules stay Light if only the newest gets it.
Open in `compositor_gl.c`: the 64-entry luma table is never recycled and shapes of one backdrop overwrite each
other's value.

## Desktop pieces

* **Widgets.** In colour style (desktop in front, no level 0 window on screen) they are opaque cards: Calendar
  and Photos white in Light, grey 46 and black in Dark. With a window or another application in front they are
  monochrome Liquid Glass. `notificationcenter-cocoa` uses `NSGlassEffectView` variant 11 (the only variant
  that blurs without a tint here; `tintColor` has no effect) with the tint in a view below the glass: Dark
  (0,0,25) at 0.85, Light (127,185,255) at 0.2.
* **Spotlight.** A 1 px dark ring outside the capsule, a white rim inside, a soft shadow drawn by a view below
  the glass; details in `research/spotlight/README.md`.

## Text file icons, kinds and dates

On the Mac a text file's icon is a white page: 42 x 56 pt at icon size 64, radius 5, soft shadow, the start of
the text at letter page scale. List view and Get Info keep the type icon. `FCEntry.m` makes this thumbnail for
`public.plain-text` files up to 4 MB.

Dates: today and yesterday use the relative short style (`Today, 12:16`), other days the long date
(`4 December 2026 at 08:53`).

Kinds: the Mac uses the `CFBundleTypeName` of the claim of the application that opens the file
(`Plain Text Document`, `CSV Document`, see `ICONS.md`). pearOS Launch Services returns `text` and
`comma-separated values`, so `FCKindOfPath` maps those two types itself.

## Open behaviour

* Closed Finder windows can stay alive as windows with alpha 0; who holds the `NSWindow` in a long run is not
  known.
* A long-running Finder gets slow: about 23 workloop kqueues leak per window
  (`kqueue_workloop_ctl` is a no-op in darwinator).
* CoreDrag's full-screen level 500 window is not released after a drag.
* e2e s20: the picture preview of a session's first Quick Look can stay blank.
* The Dock's folder stacks open a Finder window; the Mac shows a fan or grid.

## VM notes

* `apps/finder-cocoa/test/e2e/dbg/deploy-all.sh ART` installs a full set of artefacts on a freshly booted VM in
  one restart. Wait 11 minutes before a run.
* After `mount -t nullfs NEW Finder`, kill the Finder after the mount, or launchd starts the image's Finder in
  between.
* A Finder started before the window management agent has no window management.
* In `wsd.env`, a variable is removed by writing its name alone, not by writing an empty file.

## Desktop without icons (2027-01-01)

About one Finder start in five showed no files on the desktop, with either CoreFoundation. Finder had listed them; the window server had dropped most of its first commit (`ca_scene: ... unknown command 0x4e at 624 of 1700`). A Surface (0x39) whose Object flags have bit 12 ends with 5 floats, as an Image does, and they were not skipped: everything after it was read one byte off. Whether the commit survived depended on a byte of a layer id. Fixed in WindowServer `src/ca_scene.c`, test in `test/test_cmdops.c`. To find such a fault: `CA_DUMP=DIR` and `CA_DEBUG_UNK=1` for the window server, then `caoffline` (`CA_DEBUG=2`) on the dumped stream.

Still open: a Finder restarted in the first ten minutes after boot often shows no icons although no commit is dropped. Later restarts and the first Finder after boot (one sample) had them. Cause unknown.
