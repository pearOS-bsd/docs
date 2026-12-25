# Desktop widgets (Notification Center)

On macOS the desktop widgets are windows of Notification Center (`com.apple.notificationcenterui`), not of the
Finder, and their state is in that application's preferences. pearOS has the same split:
`apps/notificationcenter-cocoa` hosts the widgets. `iso/build.sh` builds it and installs its job.

## State

| Part | State |
|---|---|
| widget windows (level, size, place, title) | as measured on the Mac |
| glass | `NSGlassEffectView` variant 11 (the one that draws on our window server) with a tint layer and a 1 px rim |
| preferences | read and written in the Mac's format (`tests/check-widgets.py`) |
| widgets drawn by us | Calendar Month (small, medium, large), Calendar Date (small, medium), World Clock (small, medium); placeholders for Weather and Photos |
| editing | context menu, drag with snapping, gallery, edit mode with minus badges |
| WidgetKit extensions | not run |
| battery widget | missing (no power source data) |

"Edit Widgets" in the Finder's desktop menu posts `com.wsbsd.widgets.edit`, a notification of our own; how the
Mac's Finder reaches Notification Center is not known.

## Measured geometry (macOS 26.7.2, 1280 x 800)

| Item | Value |
|---|---|
| windows | one per widget, owned by NotificationCenter; a separate full screen window at level 21 for banners |
| level | -2147483601 (Finder desktop icons are at -2147483603) |
| sizes | small 180 x 180, medium 360 x 180; large 360 x 360 and extra large 720 x 360 assumed |
| origin | x = 8 + 180 * column, y = 38 + 180 * row from the top |
| card | inset 8 pt, corner radius 22 |
| window names | `Month`, `com.apple.weather::com.apple.weather.widget:com.apple.weather`, `Featured` |
| material | with an application in front: dark glass, white text, grey today circle; with the desktop in front: red month label and today circle |
| Month small card (164 x 164) | month label SF 10.5 semibold at x 17, y 23.5; weekday letters y 41.7; day rows y 61.3 + 19.2 * row; columns x 21 + 19.75 * column; days SF 11 semibold; today circle 18; weekends 50 % |
| Photos placeholder | 64 x 64 tile at y 34, two lines SF 11 semibold at y 109 and 121 |

Grid: `floor((width - 8) / 180)` columns by `floor((height - 8) / 180)` rows of the visible area (read from one
screen size).

## Preferences

Domain `com.apple.notificationcenterui`, key `widgets`:

    widgets = {
      vers = 1
      instances = [ <data>, ... ]               one binary plist per widget: {uuid, widget}
      DesktopWidgetPlacementStorage = <data>    a binary plist
    }

`widget` is an NSKeyedArchiver archive of a `CHSWidget`:

    CHSWidget { family, personaIdentifier, activityIdentifier, intent2, kind, extensionIdentity }
    CHSExtensionIdentity { deviceIdentifier, containerBundleIdentifier, extensionBundleIdentifier }

* `family`: 1 small, 2 medium (3 large and 4 extra large assumed).
* Widgets with a configuration have `intent2` = `CHSIntentReference { idata, stableHash }`. We never touch it:
  a resize changes only `family`.
* UIDs are `CFKeyedArchiverUID`. The reader uses `_CFKeyedArchiverUIDGetValue`; the writer builds an XML plist
  with `{CF$UID = n}` and lets CF write it as binary.

Placement:

    { CompatibilityVersion = 1
      NumberedDisplays = [ { Number = 0
          Resolutions = [ { Size = [1280.0, 770.0]
              Groups = [ { Origin = [8.0, 8.0]
                  Items = [ { Identifier = "<uuid>", Column, Row, Size = { Small = {} }, ZOrder }, ... ] } ] } ] } ] }

`Size` is a one key dictionary (`Small`, `Medium`, `Large`, `ExtraLarge`). `ZOrder` counts from 1. A widget
shows only with both an instance and a place.

Our rules, not observed on a Mac: with no exact resolution match the first layout is packed into our grid and
added; a new widget takes the first free cell; removing removes the instance and its items in all resolutions;
unknown keys are kept; with no preference the default layout is Month, Weather and Photos, written only after a
change.

### Widget identities

| Widget | Extension | Container | Kind |
|---|---|---|---|
| Calendar Month | `com.apple.iCal.CalendarWidgetExtension` | `com.apple.iCal` | `com.apple.CalendarWidget.CalendarMonthWidget` |
| Calendar Date | same | same | `com.apple.CalendarWidget.CalendarDateWidget` |
| World Clock | `com.apple.clock.WorldClockWidget` (inferred) | `com.apple.clock` | same |
| Weather | `com.apple.weather.widget` | `com.apple.weather` | `com.apple.weather` |
| Photos | `com.apple.Photos.PhotosReliveWidget` | `com.apple.Photos` | same as the extension |

## The program

`NCModel.m` (kinds, archives, store, grid), `NCDraw.m`, `NCHost.m` (windows, clock, style, menu),
`NCWidgetView.m` (drag), `NCGallery.m`, `NCPopup.m`, `NCSelfTest.m`. Built with `build-bsd.sh` on FreeBSD;
declarations added to `../finder-cocoa/compat/FCAppKit.h` must not clash with `compat/NCAppKit.h`.

* The content view must be a plain view. With an `NSVisualEffectView` the window is not placed.
* The ink follows `NSApp.effectiveAppearance`. Colour when the desktop is in front, monochrome otherwise (from
  `SLSGetOnScreenWindowList`; any level 0 window counts as an application).
* First weekday and names come from the region.

Workarounds on pearOS: an `NSMenu` of a process that is not active is not placed by WindowServer, so the host
draws its own menu (`NCPopup`, level 101); `+[NSEvent mouseLocation]` answers the screen centre, so drag uses
`locationInWindow`; a one shot timer aligned to the minute does not fire, so a 2 s timer redraws.

Testing: `NC_STYLE=color|mono`, `NC_VARIANT=n`, `NC_OPEN_GALLERY=1`, `NC_DEBUG=1`, `NotificationCenter --reset`,
`NotificationCenter --selftest DIR [SAMPLE.plist]` then `python3 tests/check-widgets.py DIR [SAMPLE.plist]`
(`NC_DOMAIN` keeps a self test out of the real preferences). Do not start a second copy: the job is KeepAlive.
Take screenshots with `wsshot` and click with `wsclick`, because a VNC client connecting sends a click.

## Real widgets: what is needed

A widget is a WidgetKit extension (`com.apple.widgetkit-extension`). The interfaces below are from the macOS
26.7 shared cache.

1. **chronod** (`com.apple.chronod`, `com.apple.chrono.event-service`), reached through BoardServices with
   `CHSChronoWidgetServiceServerInterface` and `...ClientInterface`: subscribe to extensions and descriptors,
   configurations, timeline reload, lifetime and keep alive assertions, relevance, live activities. Messages are
   BSXPC secure coded ChronoServices classes. Its launchd plist and client checks are not yet read.
2. **Extension hosting** through ExtensionKit (`SYSTEM-SETTINGS.md`) and `HostToExtensionXPCInterface`
   (descriptors, timelines, placeholders, control state). The extension binaries are in the user's apps
   (`Contents/PlugIns`), which `macdeps` does not fetch.
3. **Rendering** by `WidgetRenderer` (`com.apple.chrono.WidgetRenderer-Default`), which hands render contexts to
   the host. Needs the SwiftUI runtime and contexts from another process.
4. **Host**: replace the placeholder with a remote view per `CHSWidget`; forward clicks and open URLs. The
   preference format does not change.

## Not verified

How Apple's Notification Center reacts to preference changes (ours reads at start only), other screen sizes, a
second group or display, whether the Finder's icon grid avoids widget cells (ours does not read the placement).
