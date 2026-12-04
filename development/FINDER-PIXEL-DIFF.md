# Finder: pixel comparison of pearOS with the real Mac (2026-12-04)

Goal (owner): a Mac screenshot and a pearOS screenshot of the same scene identical, or the rest measured and listed as impossible.
Mac side: `~/.pear/finder-reference/real-*.png` (real Finder, macOS 26.7.2 VM, Dark appearance, 1280x800, 1 pixel = 1 point; Apple's UI, kept on the laptop, never in a repository).
pearOS side: the GPU test VM (ISO 13, 1280x800, the same size and scale: nothing to normalise; the Mac VM and the pearOS VM both draw at 1x).
Tools (`apps/finder-cocoa/test/ref/`): `capture-pear.sh` (the scene on pearOS), `compare.py` (diff, masks, regions, heat maps).  Heat maps, comparison sheets and `report.md` stay in `~/.pear/finder-reference/diff/` (laptop only).

## Method
1. **Same scene.**  `capture-pear.sh` makes, on a healthy VM (it reboots a degraded one): the e2e Desktop fixture (Alpha Folder, Beta.txt, Delta.png, Epsilon.txt, Gamma.csv), the window folder `~/Documents/ftest` (7 items), the window opened AT the Mac frame 180,64 920x520 (gallery 956x520), "Beta document.txt" selected, the list/icon/column/gallery view, the File / Edit / View / Go menus, the desktop context menu, Get Info.  What the Mac scene has and a bare pearOS boot does not, put there by the script: Dark appearance (Finder test aid `dark`), widgets hidden (`com.apple.WindowManager StandardHideWidgets`, which Notification Center now honours), no status bar and no path bar (the real defaults), 24 hour clock (`AppleICUForce24HourTime`), the guest's report files (`GPU report.txt` ...) removed from the Desktop.
2. **Masks** (cannot be equal, left out of the percentage, drawn blue in the heat maps): menu bar right of x 880 (status items, clock), the Dock (the Mac's own Dock is not pearOS' Dock), the VM's FPS overlay (1080..1280 x 30..60, window server option `-F`), the tooltip of the real icon-view picture.  The wallpaper needs no mask: it is the same picture and differs by 2.3 levels on average.
3. **Metric**: share of the unmasked pixels whose grey value differs by more than 24 levels.

## Result (share of differing pixels, masks applied)
"Before" = first run with the scene made equal (Dark, frame, widgets, status bar).  Without that the naive capture differed by 50 to 96 % (light windows, window at another frame, widgets, a blank desktop on a degraded VM): that is not a Finder difference.

| scene | before | after | what is left (see the causes below) |
|---|---|---|---|
| 01 desktop | 1.88 | 1.88 | the icons of text/csv files (see 3), the menu bar scrim (see 1), Alpha Folder icon position |
| 02 window, icons | 11.81 | 11.57 | 1, 2, 3, 4, 5 |
| 02 window, list | 12.61 | 12.20 | 1, 2, 4, Kind strings (6), row stripes |
| 02 window, columns | 14.05 | 13.84 | 1, 2, 4, preview column |
| 02 window, gallery | 12.67 | 11.00 | 1, 2, 4 |
| 03 menu File | 33.58 | 9.96 (system Dark) | window behind the menu (2, 4), glyph shapes (8), the real one shows the pointer highlight |
| 03 menu Edit | 20.03 | 10.84 | 2, 4, 8 |
| 03 menu View | 25.07 | 11.00 | 2, 4, 8 |
| 03 menu Go | 23.50 | 10.45 | 2, 4, 8 |
| 04 desktop context menu | 2.98 | 3.23 (menu now dark and as the real one; the rest: the highlighted first row under the pointer, dimmed rows that have no command here) | 8 |
| 05 Get Info | 51.00 | 8.00 (best of 4 runs; the harness sometimes leaves the Finder window behind the panel: 51) | text content of the panel, 6, the time of the file |

Where the share went in the icon-view picture (11.6 %): window shape and shadow outside the frame 5.5 %, content 3.0 %, sidebar panel 1.5 %, toolbar 0.8 %, desktop icons 0.7 %.  The same split holds for the other views (outside 5.5 %, sidebar 1.5 %, toolbar 0.8 to 1.1 %).

## Fixed in this work (apps repository)
* `FCSidebar.m`: rows are 32 pt as in the real Finder (AppKit's default gave 28 on pearOS; row pitch, group title and icon rows now sit on the real y positions: Recents 132, Applications 228, Locations 363 ...); tag dots drawn in the tag colour (the tint of a template image is not applied on pearOS: they were black); glyphs are not the cell's `imageView` (AppKit paints a source list's own symbols in its sidebar colours: orange clock, blue house).
* `FCBrowser.m`: Back/Forward are `navigational` (leading edge, the title after them, as in the real toolbar: the title started at x 393 instead of 473); the window opens at the bounds the folder's `.DS_Store` keeps (`bwsp` / `WindowBounds`, as the real Finder; a test aid `/tmp/finder-frame` gives the next window a frame: a frame set on a window that is already on screen leaves the sidebar and toolbar layers at their old places on pearOS); test aids `pref`, `closewin`.
* `FCBrowserViews.m` (`FCSymbol`): in Dark the baked glyph ink is the real Finder's 233 (measured on the Share glyph) in one solid colour, not the dark grey of the Light ink and not a multicolour symbol; menus keep the Light ink because pearOS draws menus light (7).
* `FCMenu.m`, `main.m`: File menu enabled states of the real menu for a selected file (New Smart Folder, Print, Share..., Add to Sidebar, Tags... enabled; Show Original only for an alias), the missing `Tags...` item after the colour row.
* `FCListView.m`: the list takes the key focus when it appears or a selection is made (the selection was grey, an inactive table's), inset style.
* `notificationcenter-cocoa/NCHost.m`: the desktop widgets are hidden when `com.apple.WindowManager StandardHideWidgets` is set (the Mac scene has them hidden; Apple's key).
* e2e harness offsets (`test/e2e/lib.sh`, `scenarios.sh`) for the new toolbar and sidebar geometry.

## Window shape, shadow and menu bar scrim (window server, 2026-12-04)
Layers: SkyLight `server/sls_transaction.c` (decoding), WindowServer `src/server.c`, `src/shadow.c`, `src/compositor_gl.c` (drawing).  Checked live on the GPU VM (ISO 13 with the new window server swapped in by `apps/finder-cocoa/test/e2e/dbg/deploy-ws.sh`), same scenes, `compare.py`.

**What Apple does (evidence: `WSD_TRACE=1` of the window server with real AppKit 26.7.2 windows: the Finder, the lab's `mbapp`).**  The window server draws the shadow of every window itself; AppKit only sends the numbers, in the CA-fenced transaction of
the window (operation 70, `SLSTransactionSetWindowShadowProperties`): a dictionary `com.apple.WindowShadow<Property><Active|Inactive>` with Radius (sigma of the blur), Density, VerticalOffset, RimDensity, RimRadius, InnerRimDensity, InnerRimRadius, the flags
RimStyleHard, InnerRimStyleWhite, ContentAware.  A standard window sends Radius 20/12, Density 0.7/0.45, VerticalOffsetActive 18, RimDensity 0.95/0.85, InnerRimDensity 0.2/0.18 (active/inactive); the first set of a new window is 0.4/0.25 (0.7/0.45 follows once it is key); a window with Radius 8, Density 0.3, offset 4 is probably a menu;
windows with Radius 0 (status items, the menu bar images) have none.  These are the values the earlier fit of UI-MAC.md found (sigma 19, density 0.72, offset 19).  The inner rim of the real Finder window (1 px, 85 on a 42 window = white at 0.2) and the 1 px dark ring outside (4/255)
are the same two parameters.  The key window is the one that has been sent `HasKeyAppearance` (operation 78, `HasMainAppearance` 79) and gets the Active numbers.  The corner shape comes from `SetWindowCornerRadius` (operation 102: the Finder sends 12) or a corner mask
(operation 72 / message 30027: a stretchable picture of one corner; AppKit sends an empty one, 0x0, for a plain window).

**Done.**  The operations 70, 72, 78, 79 and 102 of the transaction are applied (before: 70, 72, 78, 79 were accepted and dropped, so no AppKit window had a shadow); `ws_window_set_shadow_props` keeps the numbers per window, the shadow generator uses them
(shape = the window's rounded rectangle, shifted down by the offset; the rim and inner rim as before); a window of AppKit is drawn active only with the key or main appearance; the render window that carries the pixels of a client window (AppKit's window itself holds no pixels
here) is cut to the radius of the client's window; the corner radius of a mask picture is its uncovered corner area (`ws_corner_radius_of_mask`).  The menu bar scrim is applied to the desktop picture (window level -2147483624) in both compositors (software: `menubar_scrim`;
GL: `u_scrim` in the window shader): measured on the real desktop against the same wallpaper without it, the amount taken off all three channels is `fade(y) * min(0.75 * (luma - 0.43), 0.205)` (dark parts such as the sky are left alone, bright clouds lose up to 52 of 255), `fade` = 1 down to y 6, a cubic to 0 at y 60;
mean error against the real picture 0.6 of 255 (18.2 before).  Tests: `WindowServer/test/test_compose.c` (`test_shadow_props`, `test_scrim`).
Measured (icon view, band of 60 px around the window, without the desktop icons): share of pixels more than 24 levels off 37.0 % -> 0.18 %, mean 26.4 -> 1.5 levels; menu bar strip x 420..880 mean error 18.2 -> 0.8, share off in the top 64 rows 13.0 % -> 0.1 %.

**Not done / for others.**  (1) The Finder window is cut at 12 pt, the real one at about 26 pt (measured on the diagonal of the real corner: 25.6): AppKit chooses the number (12 here; with Solarium on, `SetWindowCornerRadius` should carry 26 and the window server applies whatever it gets, tested with 26).
It follows the same switch as the floating sidebar and the capsules (AppKit's linked-on-or-after check, see 4 below).  (2) The shadow of a window whose pixels are not opaque at the edge is still drawn from the rounded rectangle of its frame, not from its alpha (ContentAware): no window seen so far needs it.
(3) The window server swapped into the VM needs a login again by typing `pear` + Return (deploy-ws.sh does it); a reboot brings the ISO's back.  **For the next ISO: WindowServer f391913 + 801edf0, SkyLight (the commit after adab10a).**

## What is left and why
Measured numbers are shares of the picture (1.0 % = 10 240 pixels).

1. **Menu bar scrim: done in the window server (WindowServer fbf6f48, 2026-12-04).**  See "Window shape, shadow and menu bar scrim" above.
2. **Window shadow: done (WindowServer 1b17e1e + SkyLight adab10a); window corners: the window server rounds them, but AppKit asks for 12 pt, the real Finder has about 26 pt (see below).**
3. **Icons of text and CSV files (the Mac VM draws blank white pages for them, pearOS draws IconServices' document icons).**  Different state of the two systems, not a bug of ours; about 0.5 to 1 % of the pictures.
4. **Glass.**  Real: floating inset sidebar panel on a glass material, capsule toolbar items (Back/Forward, view switcher, Share/Tags/Action, Search each in a translucent capsule).  pearOS: a flat sidebar column over the window colour, and in Dark the capsules AppKit draws are opaque black boxes with the glyph missing (Back/Forward, "...", Search; in Light they are white pills).  The Liquid Glass path exists (setting `com.apple.SwiftUI.IgnoreSolariumLinkedOnCheck` YES makes AppKit build the floating sidebar and one toolbar capsule) but renders garbled on pearOS (the sidebar text is blurred, the content area has no window background), so it is off.  Linking the Finder with SDK 26 (`-platform_version macos 14.0 26.0`) did not switch it on either (checked: LC_BUILD_VERSION sdk 26.0, no change).  Layer: Solarium / QuartzCore (glass shader and backdrop), plus the dyld/AppKit SDK-version check.
5. **Icon positions.**  The real window shows 4 icons per row (positions stored in the Mac's `.DS_Store`, `iloc`), ours lays out 6 per row.  Data of the Mac scene that is not in the references.
6. **Kind strings and dates (analysed, not fixed: ICONS.md 'Kind strings, the real rule').**  The real kind of a file is the localized `CFBundleTypeName` of the claim of the application that opens it (`getKindStringFromState`, REA), the type's description only without such a claim; pearOS has no Claim records and no application localization tables on the cache disk (`macdeps/app-resources.sh` now brings them).  pearOS says "text", "comma-separated values" for Kind; the real Finder says "Plain Text", "CSV Document" (Launch Services' `kind` strings).  Layer: LaunchServices / CoreTypes (`NSURLLocalizedTypeDescriptionKey`), not the Finder.  Dates in the Get Info panel differ because the files were made at another time (time-dependent, cannot be equal).
7. **Menus drawn light (SOLVED 2026-12-04, it was the scene, not the menu).**  The menu material and text follow the SYSTEM appearance (`SLSGetAppearanceThemeLegacy`, the window server's theme: `SkyLight/server/sls_session.c`), not the application's (`NSApp.appearance`, `NSMenu.appearance`: neither reaches the menu window on pearOS, nor does `AppleInterfaceStyle`).  The Mac reference is in the Dark SYSTEM appearance; the capture only set the Finder's own appearance, so the menus (and the bar) stayed Light.  Measured on the GPU VM (`~/.pear/tmp/mn`, Finder test aid `theme dark`, i.e. `SLSSetAppearanceThemeLegacy(1)` as Control Center does): dark glass, white text, light/dark by the theme with no change in WindowServer, QuartzCore or Solarium.  Fixed in the Finder: its menu glyphs are baked with the ink of the system theme (`FCMenu.m` `MenuDark`, 233 in Dark, not template) and refreshed every time a menu opens (the theme can change after the menus were built); `capture-pear.sh` sets the system theme to Dark (aid `theme dark`, then `dark`).  Result: menu pictures 33.6/20.0/25.1/23.5 % -> 10.0/10.8/11.0/10.5 %; what is left of them is the window behind the menu (the same 2 and 4 as the window pictures), and the glyph shapes (8).  **Light** was not compared with Apple: there is no Light capture of the real Finder (only `real-*.png` in Dark); on pearOS Light draws the light blur with black text (checked: `~/.pear/tmp/mn/light-file.png`).  Open for the image: its WindowServer starts without `WSD_APPEARANCE`, so the default system theme is Light (`sls_session.c`) although the desktop picture is the Dark one; decide with the owner whether the image should start Dark.
8. **Glyph shapes.**  Applications and Shared use `CoreGlyphsPrivate` symbols (App Store "A", shared folder) that this system does not have: public look-alikes are drawn; menu item glyphs differ in shape for the same reason.
9. **GPU and text anti-aliasing.**  Text is rendered by the same CoreText on both sides; the remaining per-glyph differences (mean 2.3 levels on the wallpaper, a few levels on text edges) come from software compositing on the VM against the Mac's Metal pipeline.

## How to repeat
```
cd apps/finder-cocoa && sh build-bsd.sh OUT                       # on the build VM; see FINDER-E2E.md
FINDER_BIN=OUT/Finder NC_BIN=<NotificationCenter built by apps/notificationcenter-cocoa/build-bsd.sh> \
  flock /tmp/glvm.lock bash test/ref/capture-pear.sh              # ~5 min on a warm VM (ONLY="02-window-icon 03-menu-file" for some scenes)
python3 test/ref/compare.py ~/.pear/finder-reference real pear    # table + diff/heat-*.png, diff/cmp-*.png, diff/report.md
```
`capture-pear.sh` mounts the NC build over `/usr/libexec/pearos/NotificationCenter.app` with nullfs (the image is read-only), sets the preferences through the Finder's `pref` aid (cfprefsd keeps preferences in memory: a plist written under it is not seen), and reboots a window server that draws wrong.  The scene needs the VM to itself for about five minutes: take `/tmp/glvm.lock`.
