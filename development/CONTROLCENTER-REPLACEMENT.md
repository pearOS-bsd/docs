# Control Center

`apps/controlcenter-cocoa` is our ControlCenter. It replaces Apple's on a real macOS and is the one pearOS
runs. Goal: the same XPC services and the same SkyLight calls as Apple's. Method as for the Dock: trace the
real process, reproduce, compare. Install and start on pearOS: `apps/controlcenter-cocoa/pearos/README.md`.

## Apple's ControlCenter (macOS 26.7.2)

* `/System/Library/CoreServices/ControlCenter.app`, job `com.apple.controlcenter`, services
  `com.apple.controlcenter.{ccutil,controlcentermodule,show.toggles,statusitems}`, `com.apple.SystemBanner`,
  `com.apple.SystemBannerService`, `com.apple.usernotifications.delegate.com.apple.controlcenter.notifications.airplay`;
  Aqua only, `KeepAlive SuccessfulExit=false`, `ThrottleInterval 1`. It is an AppKit and SwiftUI application.
* It owns the status items (windows at level 25) and the panel (level 22, 656 x 964 with margins; visible panel
  308 wide at the right edge of a 1280 x 800 display).

## Parity trace

`research/cc-trace/capture.sh` (dtrace; use `launchctl kickstart -k` while `dtrace -W` waits), reference
`real-controlcenter-startup-macos26.7.2.txt`. `cc-switch.sh ours|real|stop` swaps the job; restore with
`cc-switch.sh real`.

| Kind | Real | Ours |
|---|---|---|
| LOOKUP | 13 | 13, same order |
| XPCSVC | 59 | 59, same order |
| PREF | 47 | 47 |
| SLS | 226 | about 120 (the rest happens inside SkyLight and AppKit or needs prototypes) |
| CAContext | 16 | 13 (`addFence:`, `setPayload:`, `dealloc` missing) |

## Status items

Each item is a window from `SLSNewWindowWithOpaqueShape[AndContext]` (type 5) with level 25, registered with
`SLSTransactionSystemStatusBarRegisterSortedWindow(tx, wid, int key, CFString ident, uint, int, float, uint)`
(transaction op 58). On a Mac, AppKit's `NSStatusBar` makes these calls.

The real ControlCenter has three items:

| Item (window title) | Priority | Behavior | Window |
|---|---|---|---|
| Clock | 0x7ffffff5 | 240 | 137 x 30 |
| BentoBox-0 (the Control Center icon) | 0x7fffffe1 | 112 | 42 x 30 |
| WiFi | 1000 | 34 | 38 x 30 |

The content view is at (8, 4), 22 high. The Spotlight magnifier belongs to Spotlight.

Drawing (`CCStatusBar.m`; white alpha 0.9 on a dark bar, the ink rule is in `MENUBAR.md`):

* Clock: monospaced digit system font 13 pt, drawn at (8, 8), width = text + 26.
* Control Center icon: `switch.2` 14 pt medium, at (12, 7).
* Wi-Fi: `wifi.exclamationmark` 14.5 pt semibold at (9, 7); the glyph still differs a little from Apple's.
* Light mode colours are not measured (black 0.85 is used).

### Clock settings

Domain `com.apple.menuextra.clock`: `ShowSeconds`, `ShowAMPM`, `ShowDayOfWeek`, `ShowDate` (0 when space
allows, 1 always, 2 never), `IsAnalog`, `FlashDateSeparators`. 12 or 24 hours from the global keys
`AppleICUForce12HourTime` and `AppleICUForce24HourTime`, applied on `AppleTimePreferencesChangedNotification`.
Date and time are formatted separately and joined with two spaces (one for the day alone).

| Setting | Format | Width (px) |
|---|---|---|
| default | `EEE MMM d` + `HH:mm` | 140 |
| seconds | `HH:mm:ss` | 160 |
| no day of week | `MMM d` | 114 |
| date never | `ccc` + time | 90 |
| 12 hour | `h:mm a` | 162 |
| analog | clock face | 44 |

Text variants match Apple's pixel for pixel; the analog hands differ slightly.

### Items of other applications

On macOS 26 every application's `NSStatusItem` is hosted by ControlCenter: AppKit asks for a FrontBoard scene
from the BoardServices domain `com.apple.controlcenter` (`com.apple.controlcenter.statusitems`), and the host
(`NSStatusItemHostListener`) shows it as a `CALayerHost` in its own status window. RunningBoard answers the
process lookups.

`CCAppStatusItems.m` is our host. `d/darwin/runningboardd` answers the handshake
(`research/docs/RUNNINGBOARD-WIRE.md`). The window server lays out the bar (`SkyLight/server/sls_statusbar.c`,
ops 58 to 62), and after moving a window writes its origin to the window's state memory and sends an AppKit
event with subtype 4 (window moved), which `-_windowMoved:` requires together with a valid display seed (MIG
30473). `CA_HOST_DEBUG`, `/tmp/cc_si_log`, `/tmp/cc_os_log` and `CC_TRACE` help debugging.

Not working: the content of another application's hosted item is not painted, hosting is not stable
(Spotlight's own item blocks), and a program started from an ssh session never connects.

## Panel

`CCPanel.m` draws from the model in `CCControls.m` (25 built-in controls plus those from chronod), a 4 column
grid with pitch 76.33 x 76 and cell 63. The panel is an `NSWindow` (`CCModuleWindow.m`), and each glass shape is
an `NSGlassEffectView` with the private `_variant` 9, the system's Control Center glass
(`Solarium/docs/CONTROLCENTER-GLASS.md`). Without a Metal device AppKit builds that view as a `CAPortalLayer`
with a `vibrantColorMatrix` filter (15 % lighter than what is behind); our WindowServer decodes and paints it.
`CC_SLS_PANEL=1` uses a plain SkyLight window with no system glass.

Symbols are the real SF Symbols, read at run time from `CoreGlyphs.bundle` and `CoreGlyphsPrivate.bundle`
through CoreUI. Only one of the two catalogs can be open at a time. AirDrop, `camera.viewfinder` and Stage
Manager still use our vector drawings.

Preferences are the real ones: the layout in
`~/Library/Preferences/ByHost/com.apple.controlcenter.bentoboxes.<host>.plist` (key `boxes`), extension
controls in `ControlCenterDisplayableChronoControlsProviderConfiguration`, the list of controls from chronod's
database (`chrono.sql`, table `Descriptors`).

Edit Controls works: gallery window with search and categories, add, remove, resize, rearrange, drag from the
gallery. Pages exist for Wi-Fi, Bluetooth, AirDrop, Focus, Display and Sound; only the Wi-Fi page was compared
with Apple's.

### Controls

| Control | macOS | pearOS (FreeBSD binding, `CCPlatform.c`) |
|---|---|---|
| Sound | CoreAudio virtual main volume, output list | CoreAudio where `coreaudiod` is installed, else `mixer(8)`, `/dev/sndstat` |
| Display brightness | DisplayServices | `backlight(8)` or `hw.acpi.video.lcd0.brightness` |
| Wi-Fi | CoreWLAN, password panel `CCPassword.m` | `ifconfig` (first `wlan` group member), `wpa_cli` |
| Bluetooth | IOBluetooth | `hcsecd.conf` devices, `hccontrol` connect and disconnect, netgraph with btstack for power |
| Focus | DoNotDisturb framework (needs Apple's entitlements) | usernoted over NSXPC |
| Appearance | `SLSSetAppearanceThemeLegacy` | the same, or `AppleInterfaceStyle` |
| Battery, keyboard backlight | IOPS | `hw.acpi.battery.*`, `dev.clevo_dchu.0.kb_brightness` |

The FreeBSD bindings are temporary; the plan is one repository per framework. They are tested with fake tools
(`make check-platform`), not on real Wi-Fi, Bluetooth or battery hardware. The Wi-Fi interface is the member of
the `wlan` group, never found by name (darwinator names it `enN`). On pearOS Control Center runs with
`CC_NO_SYSTEM_SERVICES=1` and `CC_LISTEN_ONLY=1`, because nothing serves CoreWLAN, IOBluetooth and MediaRemote
and a call into them does not return.

On a Mac, `SLSSetAppearanceThemeLegacy` makes the window server write `AppleInterfaceStyle` itself ("Dark", or
the key removed). Our WindowServer keeps the theme (messages 30175 and 30176, layout of 30175 guessed; default
dark, `WSD_APPEARANCE=light`) but does not write the preference or post the change notification.

## Clicks, banners, notifications

* The clock sends `ncMenuMouseDown` and `ncMenuMouseUp` to `com.apple.notificationcenterui.menu`
  (`NCNotificationCenterMenu`), served by `apps/notificationcenter-cocoa`. Option-click for Do Not Disturb is
  not done.
* The panel of the clock reads delivered notifications from Apple's store
  (`~/Library/Group Containers/group.com.apple.usernoted/db2/db`, `NCStore.m`). `d/darwin/usernoted` serves
  `com.apple.usernoted.dock` and `com.apple.usernotifications.listener` (`USERNOTED-OBSERVED.md`). Not run on a
  desktop.
* Volume and brightness banners: `CCBanner.m` (`VOLUME-HUD.md`). Brightness keys are handled by
  `d/darwin/bezelservices` (graphic 1, steps of 1/16, 1/64 with Shift-Option; backend
  `hw.acpi.video.lcd0.brightness`). The request Apple sends for brightness was not observed.

## Now Playing and MediaRemote

`d/darwin/mediaremoted` serves `com.apple.mediaremoted.xpc`. On a Mac, Apple's unchanged MediaRemote framework
publishes, reads and sends commands through it, with the same notification names and order
(`MEDIAREMOTE-OBSERVED.md`, `MEDIAREMOTE-WIRE.md`). It serves 10 of 133 message ids: no entitlement checks, no
AirPlay routes. The image installs the daemon. Our own client framework (`reef-src/frameworks/MediaRemote`) is
a stub, and Now Playing on a pearOS desktop is not verified.

## Privacy indicator

In Apple's ControlCenter: `SensorIndicatorCoordinator`, `SensorIndicatorsController`, `SensorIndicatorsView`,
`MenuExtraPrivacyIndicatorView`; the entitlement `com.apple.private.skylight.privacy-indicator` suggests the
dot is a SkyLight system window. For screen capture, `replayd` decides the indicator
(`+[SCScreenCaptureSession windowRecordingIndicatorWithClientOutputType:fullDisplayShare:]`, TCC
`kTCCServiceScreenCapture`). The camera and microphone feeds are not observed. Not implemented here; the pearOS
design is in `PRIVACY-INDICATOR.md`.

## Build

`make` on a Mac (needs `../dock-cocoa`), `sh build-bsd.sh OUTDIR` on FreeBSD (clang and `ld64.lld` for
x86_64-apple-macosx with our headers and text stubs). Two traps of the cross build: ravynOS's CoreGraphics
headers declare `CGFloat` as float (the build patches it to double), and a call to an undeclared function
compiles with the wrong ABI (the build refuses implicit declarations). `sh mac/install.sh` and
`sh mac/uninstall.sh` install on a Mac with SIP and AMFI off. `WSD_OPSET=26` is needed for a macOS 26 client.

## Missing

Vibrancy and halo shadow, hover chevron on tiles, page animation growing from its control, menu bar icon
highlight, hiding banners while the panel is open, feedback sound of the volume slider, the Spotlight, Siri and
location items Apple's ControlCenter hosts. Tiles of the panel fill slowly on a test VM (up to 40 s).
