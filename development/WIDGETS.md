# Desktop widgets (Notification Center)

Owner request (2026-12-01): the Finder must be complete "with widgets like the Mac, compatible with each other".  On the Mac the desktop widgets are not the Finder's: they are windows of **Notification Center** (`com.apple.notificationcenterui`), whose state is kept in that application's preferences.  pearOS has the same split: `apps/notificationcenter-cocoa` is our Notification Center widget host (the Finder only draws the icons), see `FINDER-REPLACEMENT.md` for the Finder side.

## State (2026-12-02)

| piece | state |
|---|---|
| widget windows (level, size, place, title) | done, measured on the Mac, checked on pearOS with `wswins` |
| glass behind the card | done: the system's `NSGlassEffectView` (variant 11 on pearOS: the one with the blur and no tint of its own) with a tint layer below it and a 1 px rim drawn over it, a drawn translucent card when AppKit lacks it |
| preferences (`widgets.instances`, `widgets.DesktopWidgetPlacementStorage`) | read and written back in the Mac's format; round trip tested on pearOS and with python's `plistlib` (`apps/notificationcenter-cocoa/tests/check-widgets.py`); the Mac's own file read, one widget changed, everything else (the intent of Weather) byte for byte unchanged |
| widgets drawn here | Calendar **Month** (small, medium, large), Calendar **Date** (small, medium), **World Clock** (small, medium); placeholders for Weather and Photos with the Mac's own wording |
| editing | context menu (sizes, Remove Widget, Edit Widgets...), drag on the 180 point grid with snapping and no overlap, the **Edit Widgets** gallery; all three tried on pearOS (see "Tested on pearOS") |
| WidgetKit extensions (real Weather, Photos, Notes ...) | **not run**: they need chronod, ExtensionKit and a renderer, see the plan below |
| battery widget | not done: pearOS has no power source data in IOKit yet |

## Edit mode (2026-12-03)

"Edit Widgets..." now does what the Mac does in outline: the Finder's desktop menu item (`cmdEditWidgets:` in `apps/finder-cocoa/main.m`) posts the distributed notification `com.wsbsd.widgets.edit` (a name of our own, like `com.wsbsd.wallpaper.changed`: how the Mac's Finder reaches Notification Center is not known), `NCHost` shows the gallery **and puts every widget into edit mode**: a grey minus badge (22 pt, at the card's top left corner) on each widget; a click on a badge removes that widget (instance and placement, saved at once), dragging still moves a widget, **Done** (or the gallery's close button) ends the mode.  The context menu of a widget has the same items as before (sizes, Remove Widget, Edit Widgets...).  Badge size and position are our reading of macOS screenshots, not measured.

## Measured geometry (Mac VM, macOS 26.7.2, 1280 x 800, 2026-12-01)

| | |
|---|---|
| owner of the windows | the `NotificationCenter` process (pid of `com.apple.notificationcenterui`), one window per widget; the same process has the full-screen "Notification Center" window (level 21) for banners |
| window level | **-2147483601** (the desktop icons of the Finder are at -2147483603) |
| sizes | small 180 x 180, medium 360 x 180 (large 360 x 360 and extra large 720 x 360 follow the same 180 point cell, not measured) |
| origin | x = 8 + 180 * column, y = 30 (menu bar) + 8 + 180 * row, from the top of the screen |
| card | the window holds the card inset by 8 pt on every side (164 x 164 for a small one), corner radius 22 |
| window names | `Month`, `com.apple.weather::com.apple.weather.widget:com.apple.weather`, `Featured` |
| material | glass behind the card; in "monochrome" (another application in front) the card is dark glass with white text, the today circle grey with a dark digit; in colour (the desktop in front) the month label and the today circle are red |
| Calendar Month, small card (164 x 164), points from the card's top left | month label (SF 10.5 semibold, upper case) at x 17, centre y 23.5; weekday letters centre y 41.7; day rows centre y 61.3 + 19.2 * row; column centres x 21 + 19.75 * column; day numbers SF 11 semibold; today circle 18 pt; weekend columns at 50 % |
| Photos placeholder (medium card 344 x 164) | a 64 x 64 rounded tile with the Photos flower, top at y 34, then two text lines (SF 11 semibold, grey) centred at y 109 and 121: "Photos will appear here when they are" / "finished processing" |

The grid has `floor((visible width - 8) / 180)` columns and `floor((visible height - 8) / 180)` rows (7 x 4 at 1280 x 770); this is our reading of the sample, not measured on other sizes.

## Preferences (domain `com.apple.notificationcenterui`)

The domain's key **`widgets`** is a dictionary with three keys (decoded from the Mac's own file, `~/Library/Preferences/com.apple.notificationcenterui.plist`, 2026-12-01):

```
widgets = {
  vers = 1
  instances = [ <data>, ... ]                         one binary plist per widget
  DesktopWidgetPlacementStorage = <data>              a binary plist
}
```

**instance** (a binary plist, `{uuid, widget}`, nothing else):

```
{ uuid   = "DF604F3D-3CB2-4FF4-8474-6770B538317C"
  widget = <data>  an NSKeyedArchiver archive (binary plist, $version 100000) of a CHSWidget }
```

The archive of a Calendar month widget, as the Mac writes it (the object table is the one our writer produces; the reader accepts any order):

```
$top = { root = UID 1 }
$objects = [ "$null",
  { $class = UID 7, family = 1, personaIdentifier = UID 0, activityIdentifier = UID 0, intent2 = UID 0, kind = UID 6, extensionIdentity = UID 2 },   # 1  the CHSWidget
  { $class = UID 5, deviceIdentifier = UID 0, containerBundleIdentifier = UID 4, extensionBundleIdentifier = UID 3 },                                 # 2  CHSExtensionIdentity
  "com.apple.iCal.CalendarWidgetExtension",                                                                                                          # 3
  "com.apple.iCal",                                                                                                                                  # 4
  { $classname = "CHSExtensionIdentity", $classes = [ "CHSExtensionIdentity", "NSObject" ] },                                                        # 5
  "com.apple.CalendarWidget.CalendarMonthWidget",                                                                                                    # 6  the kind
  { $classname = "CHSWidget", $classes = [ "CHSWidget", "NSObject" ] } ]                                                                             # 7
```

* `family`: 1 small, 2 medium (both read from the Mac's file); 3 large and 4 extra large follow the sequence of `CHSWidgetFamily` (not seen in a file yet).
* `kind` is whatever the extension calls the widget: for Calendar a name of the form `com.apple.CalendarWidget.CalendarMonthWidget`, for Weather `com.apple.weather` (the same string object as the container), for Photos the extension's own identifier.  Equal strings share one object of the table.
* Widgets with a configuration (Weather, Photos) have `intent2` = a `CHSIntentReference { idata, stableHash }`; `idata` is an archive of its own that only the extension understands.  **Our writer never touches it**: for a widget it did not make, resizing parses the archive as a mutable property list, changes `family` and writes it back, so the intent stays as it was (tested with the Mac's own sample: only `family` differs).
* A UID is a `CFKeyedArchiverUID` in the binary plist (marker 0x8n); in Foundation it is a CF type without an Objective-C class of its own (`__NSCFType`).  Our reader reads its value through CF's `_CFKeyedArchiverUIDGetValue`; our writer builds the archive as an XML property list in which each UID is `{CF$UID = n}` and lets CF parse it (CF turns it into a real UID) and write it as a binary plist.

**placement** (`DesktopWidgetPlacementStorage`, binary plist):

```
{ CompatibilityVersion = 1
  NumberedDisplays = [ { Number = 0                          the display
      Resolutions = [ { Size = [1280.0, 770.0]               the usable screen below the menu bar, one entry per resolution
          Groups = [ { Origin = [8.0, 8.0]
              Items = [ { Identifier = "<uuid of an instance>", Column = 0, Row = 0, Size = { Small = {} }, ZOrder = 1 }, ... ] } ] } ] } ] }
```

* `Size` is a one key dictionary (a Swift enum without payload): `Small`, `Medium`, `Large`, `ExtraLarge`, each with an empty dictionary as value.
* Column and Row count in 180 point cells from the group's `Origin`; `ZOrder` counts from 1.
* A widget is shown when it is in the placement **and** has an instance (an instance without a place is not shown; a place without an instance is kept untouched).

Our rules (assumptions are marked, none of them was seen on the Mac):
* the resolution is chosen by an exact match of `Size`; **assumption**: when there is none (another screen size) the first resolution's layout is packed into our grid, and a resolution of ours is added at the next save;
* a new widget goes to the first free cell, row by row, into the first group; a drop snaps to the nearest free cell (the old cell when nothing is free);
* removing a widget removes its instance and its items in every resolution; other keys of the domain and of `widgets` are kept;
* without any preference the first layout is that of the Mac the measurements come from (Calendar month small, Weather small, Photos medium below); nothing is written until the first change.

### Identities of the widgets we know

| widget | extension bundle id | container | kind | source |
|---|---|---|---|---|
| Calendar Month | `com.apple.iCal.CalendarWidgetExtension` | `com.apple.iCal` | `com.apple.CalendarWidget.CalendarMonthWidget` | Mac file |
| Calendar Date | same | same | `com.apple.CalendarWidget.CalendarDateWidget` | string in the 26.7 dyld cache (the other kinds there: `CalendarListWidget`, `CalendarUpNextWidget`) |
| World Clock | `com.apple.clock.WorldClockWidget` | `com.apple.clock` | same string | the string is in the 26.7 cache; that the extension id equals the kind is inferred from Photos (iOS: `com.apple.mobiletimer.WorldClockWidget`) |
| Weather | `com.apple.weather.widget` | `com.apple.weather` | `com.apple.weather` | Mac file |
| Photos | `com.apple.Photos.PhotosReliveWidget` | `com.apple.Photos` | same as the extension | Mac file |

Other identities that the cache names (not offered, not drawn): `com.apple.Notes.WidgetExtension` (`NoteWidget`, `FolderWidget`, `QuickNoteWidget`), `com.apple.Batteries.BatteriesAvocadoWidgetExtension` / `BatteriesWidget`, `com.apple.reminders.WidgetExtension`, `com.apple.stocks.widget`, `com.apple.news.widget`, `com.apple.shortcuts.ShortcutsWidget`, `com.apple.tips.Widget`, `com.apple.Maps.GeneralMapsWidget`, `com.apple.Music.MusicWidgets`, `com.apple.Home.HomeWidget`, `com.apple.findmy.FindMyWidget...`.

## The program (`apps/notificationcenter-cocoa`)

One Objective-C source for the real AppKit: a Mach-O on pearOS (built by `build-bsd.sh` with the open headers, the AppKit declarations come from `../finder-cocoa/compat/FCAppKit.h` plus our own `compat/NCAppKit.h`) and a program on macOS (`<Cocoa/Cocoa.h>`).

| file | what |
|---|---|
| `NCModel.m` | kinds, the keyed archive writer and reader, the store: load, save, the grid rules |
| `NCDraw.m` | the widgets that are drawn here and the placeholders |
| `NCHost.m` | one window per widget, the clock, the style (appearance and colour), the context menu |
| `NCWidgetView.m` | the widget's view: drawing, drag |
| `NCGallery.m` | Edit Widgets |
| `NCSelfTest.m`, `tests/check-widgets.py` | the preference round trip |

Details that cost time on pearOS:
* **The window must not have an `NSVisualEffectView` as content view**: with it the window is not placed (level 0, centred) and the material is a flat grey that ignores `maskImage`.  A plain content view holding the glass and the drawing is placed correctly.
* The glass is `NSGlassEffectView` (corner radius 22) with `_variant` 11 (scan of 1..12 on the GPU VM, FINDER-PIXEL-DIFF.md 'Desktop pieces next to the Finder'; the order of SwiftUI's `Material._GlassVariant` counted from 1 gave 5 for `widgets`, which draws nothing on the window server of pearOS).  The Mac's tint is a layer below the glass, its rim a 1 px stroke over it.
* Light and dark: the ink follows `NSApp.effectiveAppearance` (light ink on dark glass, dark ink on light glass).  Colour or monochrome: the desktop in front (Finder with no window on screen, Spotlight, this process) = colour; an application in front, or the Finder with a window on screen = monochrome glass with light ink in both appearances (the window list comes from `SLSGetOnScreenWindowList`).
* The first weekday and the weekday letters come from the region (`NSCalendar.currentCalendar.firstWeekday`, i.e. `AppleFirstWeekday`), the month name from `NSDateFormatter`; a minute-aligned timer redraws every widget, so the month changes at midnight and the clock hands move.

Test aids: `NC_DOMAIN=<domain>` keeps a test out of the real preferences (use it for `--selftest` only: on pearOS a second running copy doubles the glass windows, because the launchd job `com.apple.notificationcenterui` (KeepAlive) starts the killed one again; the e2e test s18 resets the job's own layout with `NotificationCenter --reset` instead), `NC_STYLE=color|mono`, `NC_VARIANT=<n>`, `NC_OPEN_GALLERY=1`, `NC_DEBUG=1`; `NotificationCenter --selftest DIR [SAMPLE.plist]` writes and re-reads a layout and leaves the blobs for `python3 tests/check-widgets.py DIR [SAMPLE.plist]` (the sample is a decoded copy of a Mac's `com.apple.notificationcenterui.plist`, not in the repository).

## What does not run: a plan for chronod

A real widget is a WidgetKit extension (`.appex`, extension point `com.apple.widgetkit-extension`, built by the app that owns it) whose timelines are produced by the extension and rendered by the system.  Four pieces stand between our host and such an extension.

Evidence: the Objective-C interfaces were read from the macOS 26.7 dyld shared cache of the laptop (`ipsw class-dump` of ChronoServices, ChronoCore, ChronoKit, WidgetKit, NotificationCenterUI; nothing from Apple is copied into the repositories, the names and signatures below are our notes).

1. **chronod**, the daemon (a LaunchAgent of the Mac; Mach service `com.apple.chronod` and the event service `com.apple.chrono.event-service`; the plist itself is not on the VMs, read it on the Mac before writing ours).  Clients use `CHSChronoServicesConnection` (ChronoServices) which talks to it through BoardServices (`BSServiceConnection`) with `CHSChronoWidgetServiceServerInterface` (client to chronod) and `CHSChronoWidgetServiceClientInterface` (chronod to client).
   * client to chronod: `subscribeToExtensionsWithProviderOptions:completion:` (the list of widget extensions: `CHSWidgetExtension`, descriptors per kind: supported families, display name, configuration), `fetchDescriptorsForContainerBundleIdentifier:completion:`, `reloadDescriptorsForContainerBundleIdentifier:completion:`, `performDescriptorDiscoveryForHost:`, `modifyDescriptorEnablement:completion:`, `allWidgetConfigurationsByHostWithCompletion:`, `setWidgetConfiguration:activationState:forWidgetHostWithIdentifier:`, `setActivationState:forWidgetHostWithIdentifier:`, `removeWidgetHostWithIdentifier:`, `reloadTimeline:error:`, `acquireLifetimeAssertionForWidget:metrics:prewarm:timeout:completion:`, `acquireKeepAliveAssertionForExtensionBundleIdentifier:reason:error:`, `widgetEnvironmentDataForBundleIdentifier:`, `getAppIntentsXPCListenerEndpointForBundleIdentifier:completion:`, relevance (`subscribeToWidgetRelevance:`, `reloadWidgetRelevanceForExtensionIdentifier:kind:completion:`), live activities, paired devices (can answer "none");
   * chronod to client: `widgetExtensionsDidChange:`, `timelineEntryRelevanceDidChange:`, `handleWidgetRelevanceEvent:`, `nearbyDevicesDidChange:`, `activityDidUpdate:payloadID:`.
   Messages are BSXPC secure coding (`BSXPCSecureCoding`): `CHSWidget`, `CHSExtensionIdentity`, `CHSIntentReference`, `CHSWidgetDescriptor`, `CHSWidgetExtension` ... must be encoded exactly as the Mac's classes do, which needs the `libxpc` and BoardServices layers of pearOS (the Control Center already uses BoardServices domains) and the real class definitions of ChronoServices (loaded from the cache, not re-implemented).  First step: a daemon that answers `subscribeToExtensions...` with an empty set, so that the clients of ChronoServices (Control Center's controls, the Dock, the gallery of the real Notification Center) start without waiting; then descriptors for the extensions found by step 3.
2. **Extension hosting**: `WidgetKit` hosts an extension through ExtensionKit / ExtensionFoundation (`_EXQueryController`, `EXExtensionIdentity`): the host asks the extension through `HostToExtensionXPCInterface` (`getCurrentDescriptorsWithCompletion:`, `getAllCurrentDescriptorsWithCompletion:`, `getTimelinesWithRequests:isPreview:completion:`, `getPlaceholdersWithRequests:completion:`, `getWidgetRelevancesWithRequest:completion:`, `setControlState:`, `performCleanup`) and the extension answers with timelines (entries with a date and a view tree).  What it needs on pearOS: the extension point database (`pkd` / ExtensionKit's `extensionkitservice`, which registers `.appex` bundles from the apps in `/System/Applications` and `/Applications`), launching an extension process under runningboardd, and **the extensions' binaries**: they are Mach-O files inside the apps, i.e. on the user's Mac (`macdeps`; the apps on our VMs have only `Info.plist` and `Resources`, so the fetch step must be extended to `Contents/PlugIns`).
3. **Rendering**: a timeline entry is a SwiftUI view tree.  `WidgetRenderer` (`WRWidgetRendererServiceXPCServer`: `subscribe:completion:`, `reloadWidget:reason:`, `setEnvironmentModifiers:forSession:`, `setVisiblySettled:forSession:`, `handleInteraction:...`) renders it in a separate process (`com.apple.chrono.WidgetRenderer-Default`) and hands out snapshots / render-server contexts (`WRWidgetRendererServiceXPCClient`: `snapshotsDidChange:`, `timelinesDidChange:`, `placeholdersDidChange:`) which the host composes with a CA context (`RemoteViews` in the real Notification Center: `WidgetHostContext` in WidgetKit).  This needs the SwiftUI runtime of pearOS (`apps` of the Control Center already run SwiftUI from the cache, see `SWIFTUI.md`) and our render server taking contexts from another process (Control Center's glass does).
4. **The host side** (our `notificationcenter-cocoa`): replace the placeholder by a remote view for each `CHSWidget` whose descriptor chronod knows: ask chronod for `acquireLifetimeAssertionForWidget:`, subscribe to the renderer for that widget, show its context in the card, forward clicks (`handleInteraction`) and `handleOpenEventWithURL:` (`CHSWidgetEventServiceServerInterface`) to the app's URL scheme through `open`.  The preferences, the archives and the grid stay as they are; **no change of format is needed**: instances already carry `CHSWidget` archives and the intent references of the extensions.

Order: (1) chronod stub answering empty extension sets (visible effect: nothing; unblocks clients), (2) macdeps fetches `Contents/PlugIns` of the system apps and our ExtensionKit registration lists them (visible: the gallery can list real descriptors, with their names, instead of our five), (3) hosting of one extension process, (4) the renderer for one simple widget (Calendar's Month is SwiftUI too, so it is the best first test: it can be compared pixel by pixel with our drawn version), (5) the others, (6) intents / configuration (`getAppIntentsXPCListenerEndpoint...`), live activities last.

What is read from the Mac VM must be written down before it is built: the chronod LaunchAgent plist (Mach services, entitlements), the code requirements of its clients (like `usernoted` only serves `com.apple.dock`), the bootstrap names the real Notification Center looks up (`ncBridgeConnection` in `CHSChronoServicesConnection` is the connection Notification Center uses), and a trace of the three connections while a Weather widget is added.

## Not done / open

* The real Notification Center is not started in parallel, so how it behaves while the preferences change under it (it observes `com.apple.widgetkit.configurationHasChanged`) is not known; we read the preferences at start only.
* "Edit Widgets" of the real application (a gallery over all the extensions, with search and the widget's own configuration sheets) is a window of our own with the five widgets that can be drawn.
* `ExtraLarge` size is accepted in the files but no widget offers it; the real grid rules for another screen size, a second group (`Origin`) and a second display are untested.
* Context menus: on pearOS the pop-up window of an `NSMenu` of a process that is not the active application is not placed by WindowServer (it appears at level 0, centred, off screen, and the tracking loop swallows the events), so the widget host draws its own menu window (`NCPopup.m`, level 101, with a click catcher at 100); a Mac build uses `NSMenu`.  Find out why WindowServer does not place it (the Finder's own pop-ups are placed) and drop `NCPopup`.
* `+[NSEvent mouseLocation]` does not follow the pointer on pearOS (it answers the screen centre); the drag therefore follows `locationInWindow`.
* The "Automatic" style counts any level 0 window on screen as an application window (the owner of another process's window cannot be read on pearOS).
* A one-shot `NSTimer` aligned to the minute did not fire in this process; the 2 second timer that watches the appearance also redraws when the minute changes.

## Tested on pearOS (GPU VM, 2026-12-02)

Windows: `wswins` lists one window per widget at level -2147483601, 180 x 180 / 360 x 180 / 360 x 360 at x = 8 + 180 * column, y = 38 + 180 * row (the Mac's numbers).  Look: system glass (blurred wallpaper, rounded corner 22, 8 pt inset), text in the ink of the appearance; Calendar Month as in the A/B image of the Mac (same label, weekday row and grid positions), World Clock with four zones, Weather and Photos placeholders with the Mac's wording.
Edit: right click shows the menu and Small / Medium / Large resizes (a Large month moved to the nearest free cells), Remove Widget removes (instance and item), Edit Widgets... opens the gallery, a click on a preview adds that widget at the first free cell, a drag moves a widget and snaps it (a drop at (993, 543) landed on column 5, row 3).  After these edits the preferences file written by the program passes `check-widgets.py` (7 instances, 7 placed items).
Test harness notes: `vncctl` / `vncshot` connect to the VM's VNC server, and QEMU delivers a click at the pointer when a client connects (a widget or a gallery preview under the pointer is hit): take screenshots with `wsshot`, click with `wsclick`.  A session restart of the VM (the Finder end-to-end tests do it, and `pkill -x NotificationCenter` at the start of each run) kills the host; the program has to be started again by launchd.

## Integration still to do (main agent)

* `iso/build.sh`: build `apps/notificationcenter-cocoa` with `build-bsd.sh` into `/usr/libexec/pearos/NotificationCenter.app` (binary `Contents/MacOS/NotificationCenter`, `Info.plist`) and install `launchd/com.apple.notificationcenterui.plist` into `/usr/libexec/pearos/jobs/`; the current ISO has neither (the job file and the app are missing, `wsbsd_macstack` only loads what is in `jobs/`).  Until then the host is started by hand: `daemon -u alex env HOME=/Users/alex USER=alex WS_SOCKET=/var/run/WindowServer.sock .../NotificationCenter`.
* The Finder's end-to-end tests kill the host at their start because the widgets cover the icon column; the icons of the Finder and the widgets share the 8 / 38 margin of the same grid, whether the Mac's icon grid avoids the widgets' cells was not checked, and the Finder here does not read the placement.

**2026-12-04 (ISO 16 had no widgets):** `build-bsd.sh` failed on `NCAppKit.h` (`NSEventType` / `NSEventMask` redeclared: `FCAppKit.h` has them since the Quick Look declarations) and `iso/build.sh` only prints a note when the Notification Center does not build.  `NCAppKit.h` now adds only the mouse members (apps 0087b09); any new declaration in `FCAppKit.h` has to be checked against `compat/NCAppKit.h` (`sh build-bsd.sh /tmp/nc-out` on the build VM).
