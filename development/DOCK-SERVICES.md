# Services the Dock uses and provides

From the strings and load commands of the Dock of macOS 26.7.2 and its bootstrap look-ups on pearOS.

## Looked up

cfprefsd (daemon, agent), lsd (mapdb, modifydb), coreservices (launchservicesd, appleevents, sharedfilelistd,
lsbestappsuggestionmanager), iconservicesagent, iconservices(.store), CARenderServer, windowserver.active,
windowmanager (server, external, app-service), wallpaper, runningboard, usernoted.dock, analyticsd,
tccd.system, diskarbitrationd, carboncore.csnameddata, FSEvents, pasteboard.1, fonts, opendirectoryd.libinfo,
system.notification_center, distributed_notifications, containermanagerd, PowerManagement.control, configd,
metadata.mds, bird, pluginkit.pkd, extensionkit.pkd, quicklook (ThumbnailsAgent, QuickLookUIService),
uninstall.service, dmd.policy, backlightd, widget-observation, iohideventsystem, axserver, coredrag,
notifyd.matching.

## pearOS daemons for them

| Names | Daemon (`d/darwin/`) | Notes |
|---|---|---|
| `tccd`, `tccd.system` | `tccd` | the Dock's preflights and entitlement `com.apple.private.tcc.allow` (`research/docs/TCC-WIRE.md`) |
| `opendirectoryd.libinfo`, `.membership` | `opendirectoryd` | from `/etc/passwd` and `/etc/group` |
| distributed notifications | `distnoted` | (`research/docs/OPENDIRECTORY-DISTNOTED-WIRE.md`) |
| `usernoted.dock`, appleevents, ProgressReporting, analyticsd, csnameddata, dmd.policy, lsbestappsuggestion, uninstall | `usernoted`, `appleeventsd`, `filecoordinationd`, `analyticsd`, `csnameddatad`, `dmd`, `useractivityd`, `uninstalld` | wire compatible, checked on the Mac VM. AE check-in and the Downloads NSProgress subscription are synchronous at the Dock's start; the others do not block the bar (`research/docs/DOCK-SERVICES-2.md`) |

## Provided

`com.apple.dock.server`, `.spaces`, `.fullscreen`, `.launchpad`, `.notificationcenter`, `.ppt`, `.spotlight`,
`.sidecar`, `.appstore`, `.downloads`, `.remotedesktoppicture`, `com.apple.desktoppicture.cache-delete`, all
`HideUntilCheckIn`. Our agent plist (`apps/dock-cocoa/launchd/`) lists them. Implemented: `dock.server`
(`DOCK-SERVER.md`) and `dock.fullscreen`.

## Distributed notifications

Posted or observed by the real Dock include `com.apple.dock.{prefchanged, bounce-app-tile, add-item,
drag.started, drag.ended, windowdrag.started, windowdrag.ended, iconcache, launchpad, hotcorner.updated}`,
`com.apple.launchpad.toggle`, `com.apple.showdesktop.set`, `com.apple.expose.awake`,
`com.apple.springing.prefchanged`. Ours does not yet post or observe this set.

## Frameworks the real Dock links

SkyLight, QuartzCore, CoreUI, IconServices, IconFoundation, CoreServices, WindowManagement, Wallpaper,
DynamicDesktop, RunningBoardServices, TCC, DiskArbitration, IOKit, MultitouchSupport, QuickLook, Sharing,
Uninstall, UniversalControl, CoreAnalytics, ChronoServices, BackgroundTaskManagement, DesktopServicesPriv,
SwiftUICore, Combine, RenderBox. No AppKit.
