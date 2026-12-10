# What the Dock of the Mac needs and offers (strings + load commands of Dock 26.7.2, and the lookups of the real Dock on the pearOS stack)

Source: `strings` of the x86_64 slice (REA/Ghidra for the symbols) + /tmp/launchd.log of the stack (tools/stack-dock-finder.sh = /root/run26.sh), where every
bootstrap look-up of the real Dock shows.  A kernel trace of the files is not possible (Mach-O syscalls go through darwinator; ktrace sees only the loader), so the files are
the static paths of the binary plus the frameworks it links.

## Mach services the Dock LOOKS UP (it is a client)
cfprefsd.daemon/agent, lsd.mapdb, lsd.modifydb, coreservices.launchservicesd, coreservices.appleevents, coreservices.sharedfilelistd.xpc, coreservices.lsbestappsuggestionmanager.xpc,
iconservicesagent, iconservices(.store), CARenderServer, windowserver.active, windowmanager(.server/.external/.app-service), wallpaper, runningboard, usernoted.dock, analyticsd, tccd.system,
DiskArbitration.diskarbitrationd, CoreServices.coreservicesd, carboncore.csnameddata, FSEvents, pasteboard.1, fonts, system.opendirectoryd.libinfo, system.notification_center, distributed_notifications,
containermanagerd, PowerManagement.control, SystemConfiguration.configd, metadata.mds(.legacy), bird(.token), pluginkit.pkd, extensionkit.pkd, quicklook.ThumbnailsAgent/QuickLookUIService,
uninstall.service, dmd.policy, backlightd, widget-observation, iohideventsystem, axserver, coredrag, notifyd.matching.

`tccd.system` / `tccd` are served by `d/darwin/tccd` (2026-11-27): the Dock's preflights (SLSInitialize asks kTCCServiceListenEvent) get the Mac's answers; the Dock's own entitlement `com.apple.private.tcc.allow` (PostEvent, ScreenCapture, AppleEvents, ...) is read from its code signature. Protocol: research/docs/TCC-WIRE.md.

`system.opendirectoryd.libinfo` / `.membership` are served by `d/darwin/opendirectoryd` and `distributed_notifications@Uv3` / `@1v3` (+ `@0v3`) by `d/darwin/distnoted` (2026-11-27): getpwuid & co and mbr_* answer from /etc/passwd and /etc/group in Apple's reply shapes, distributed notifications are delivered as Apple's distnoted does (suspension, PostToAllSessions through the system instance). Protocol: research/docs/OPENDIRECTORY-DISTNOTED-WIRE.md.

`usernoted.dock`, `coreservices.appleevents`, `ProgressReporting`, `analyticsd`, `carboncore.csnameddata`, `dmd.policy`, `coreservices.lsbestappsuggestionmanager.xpc` and `uninstall.service` are served by `d/darwin/{usernoted,appleeventsd,filecoordinationd,analyticsd,csnameddatad,dmd,useractivityd,uninstalld}` (2026-11-27), wire compatible (Apple's clients get Apple's answers; checked on the Mac VM and on the FreeBSD lab VM). Two of them are synchronous at the Dock's start and must answer when the name exists (AE check-in, the Downloads stack's NSProgress subscription); the others are one-way or asynchronous, none blocks the bar when missing. Ranking and evidence: research/docs/DOCK-SERVICES-2.md.

## Mach services the Dock PROVIDES (other programs look these up)
com.apple.dock.server (CoreDock API: tile size, magnification, orientation, hide, bounce, ...), dock.spaces, dock.fullscreen, dock.notificationcenter, dock.appstore, dock.spotlight,
dock.sidecar, dock.ppt, dock.remotedesktoppicture, com.apple.dock (the Dock's own).  Entitlements: com.apple.private.dock.{ppt,spaces,spotlight}.
Our Dock (GNUstep, WindowServer only) provides none of them.

## Strings that look like names (all com.apple.* in the binary; notifications / ids / services)
- com.apple.addressbook
- com.apple.appkit.disablemcexit
- com.apple.apps.launcher
- com.apple.appstoreagent.legacy
- com.apple.backup.launcher
- com.apple.chrono.controls
- com.apple.desktop.ready
- com.apple.display.reconfig
- com.apple.dock
- com.apple.Dock09
- com.apple.dock.add-item
- com.apple.dock.animation
- com.apple.dock.appstore
- com.apple.dock.autohide
- com.apple.dock.bounce-app-tile
- com.apple.dock.cas
- com.apple.dock.controls
- com.apple.dock.desktoppicture
- com.apple.dock.drag.ended
- com.apple.dock.drag.started
- com.apple.dock.ecap
- com.apple.dock.ecti
- com.apple.dock.external.extra.arm64
- com.apple.dock.external.extra.x86_64
- com.apple.dock.extra
- com.apple.dock.extra-background-task-item
- com.apple.dockfixup
- com.apple.dock.fullscreen
- com.apple.dock.helper
- com.apple.dock.hotcorner.updated
- com.apple.dock.iconcache
- com.apple.dock.launchpad
- com.apple.dock.m5
- com.apple.dock.notificationcenter
- com.apple.dock.ppt
- com.apple.DockPPT
- com.apple.dock.prefchanged
- com.apple.dock.remotedesktoppicture
- com.apple.dock.server
- com.apple.dock.sidecar
- com.apple.dock.spaces
- com.apple.dock.spotlight
- com.apple.dock.windowdrag.ended
- com.apple.dock.windowdrag.started
- com.apple.DownloadFileChanged
- com.apple.DownloadFileFinished
- com.apple.ec.appearance
- com.apple.ec.Application.open
- com.apple.ec.DesktopPicture.databaseFailure
- com.apple.ec.DesktopPicture.failure
- com.apple.ec.DesktopPicture.usage
- com.apple.ec.Dock.appExposeShown
- com.apple.ec.Dock.bindings
- com.apple.ec.Dock.commandTabShown
- com.apple.ec.Dock.desktopShown
- com.apple.ec.Dock.doubleClicked
- com.apple.ec.Dock.preferences
- com.apple.ec.Dock.stackOpened
- com.apple.ec.Dock.switchedDisplays
- com.apple.ec.Dock.windowMinimized
- com.apple.ec.Document.open
- com.apple.ec.Launchpad.appLaunched
- com.apple.ec.Launchpad.appsAdded
- com.apple.ec.Launchpad.databaseFailure
- com.apple.ec.Launchpad.groupMade
- com.apple.ec.Launchpad.initialImport
- com.apple.ec.Launchpad.reordered
- com.apple.ec.Launchpad.shown
- com.apple.ec.MissionControl.preferences
- com.apple.ec.MissionControl.shown
- com.apple.ec.TwoUpFullScreen.acceleratedAction
- com.apple.ec.TwoUpFullScreen.action
- com.apple.expose.awake
- com.apple.expose.front.awake
- com.apple.exposelauncher
- com.apple.finder
- com.apple.FinderInfo
- com.apple.HIToolbox.beginMenuTrackingNotification
- com.apple.HIToolbox.cancelMenuTrackingNotification
- com.apple.HIToolbox.endMenuTrackingNotification
- com.apple.ibooksx
- com.apple.ical
- com.apple.ichat
- com.apple.keychainaccess
- com.apple.launchpad.action
- com.apple.launchpad.changed
- com.apple.launchpad.launcher
- com.apple.launchpad.toggle
- com.apple.LaunchServices.applicationRegistered
- com.apple.loginwindow.logoutNoReturn
- com.apple.mac
- com.apple.pasteboard.promised-file-content-type
- com.apple.pasteboard.promised-file-url
- com.apple.print.printerproxy
- com.apple.private.dmd.policy
- com.apple.private.dock.ppt
- com.apple.private.dock.spaces
- com.apple.private.dock.spotlight
- com.apple.private.eyecandy.sysdiagnose
- com.apple.private.launchpad.list
- com.apple.private.notificationcenter
- com.apple.private.screen-time
- com.apple.private.tcc.allow0
- com.apple.private.wallpaper
- com.apple.private.windowmanager
- com.apple.progress.fractionCompleted
- com.apple.screenIsLocked
- com.apple.screenIsUnlocked
- com.apple.screensaver.action
- com.apple.shortcuts.droplet
- com.apple.showdesktop.awake
- com.apple.showdesktop.set
- com.apple.Siri
- com.apple.siri.launcher
- com.apple.spaces
- com.apple.SpacesTouchBarAgent
- com.apple.spotlight
- com.apple.springing.delay
- com.apple.springing.enabled
- com.apple.springing.prefchanged
- com.apple.system.loginwindow.logoutNoReturn
- com.apple.system.sessionagent.sessionstatechanged
- com.apple.systemuiserver
- com.apple.usernoted.dock
- com.apple.usernoted.isAlive
- com.apple.wallpaper
- com.apple.wallpaper.agent
- com.apple.window_proxies.startup
- com.apple.WindowServer.CGSWindow
- com.apple.workspaces.awake

## Preference keys it reads (com.apple.dock): tilesize, largesize, magnification, orientation, autohide (+ autohide-delay, autohide-time-modifier, autohide-immutable),
minimize-to-application, launchanim, show-process-indicators, mru-spaces, persistent-apps, persistent-others, recent-apps, mod-count, version, region, loc ... (the exact list: `strings Dock | grep -E '^(...)'`).
`version = 1` is required for the tiles to be built; the file is read through cfprefsd (root: /Library/Preferences).

## Paths in the binary
/System/Applications, /Applications, /Applications/Utilities, /System/Applications/Utilities, /Users/Shared, /Volumes, /System/Volumes/Data, /AppleInternal/Applications,
/System/Library/CoreServices/{Dock.app,Finder.app,SystemAppearance.bundle}, /System/Library/PreferencePanes/Expose.prefPane, /MissionControl/, debug: /tmp/DockLayerDump%f.caar.
Frameworks linked: SkyLight, QuartzCore, CoreUI, IconServices, IconFoundation, CoreServices, WindowManager(+ment), Wallpaper, DynamicDesktop, RunningBoardServices, TCC, DiskArbitration, IOKit,
MultitouchSupport, DFRFoundation, QuickLook, Sharing, Uninstall, UniversalControl, CoreAnalytics, ChronoServices, BackgroundTaskManagement, DesktopServicesPriv, SwiftUICore, Combine, RenderBox.

## What ours must do to be "the same" for the rest of the system (plan)
1. Honour the same preference keys and file (done for tilesize/persistent-apps; add largesize, magnification, orientation, autohide, show-process-indicators, minimize-to-application, launchanim, recent-apps, persistent-others).
2. The distributed notifications (com.apple.dock.* above: prefchanged, bounce-app-tile, add-item, drag.*, windowdrag.*, iconcache, launchpad ...): post and observe the same ones.
3. com.apple.dock.server: the CoreDock requests that programs make (the bridge: wsbridge-like service in the stack); minimal answers first (tile size, magnification, orientation, bounce, hide).
4. LaunchServices: running apps (the dot) from the same source (lsd / NSWorkspace notifications) and launching through `open`.
5. Icons: IconServices (the real stack) or the bundle icons (ours today).

## Two Dock processes (ISO 26, 2026-12-10)
Symptom: after some boots two Docks run (pids 5532 and 5732 in the ISO 26 test); the picture shows reflection bands above and below the tiles and faded widgets, and the second Dock's context is a full-screen window that takes clicks.  `launchd-stack.log` shows `started the job com.apple.Dock.agent` twice, the second time right after a look-up of `com.apple.dock.fullscreen`.

ROOT CAUSE (reproduced): `darwin/launchd` of the `d` repository started a job from three places (RunAtLoad, the KeepAlive restart in `reap`, the look-up of one of its Mach names) and none of them asked whether the job's process was running.  The look-up took the dead port of a claimed name for "the job ended" and started the job.  When the Dock ends (crash, `pkill -9`, or the Dock's own `exit(1)` when the icon agent is dead, apps `DockIcons.m`), `reap` starts the new Dock at once (KeepAlive, `SuccessfulExit false`) and the new Dock needs a second or more to check in; every look-up of one of its names in that window found the old instance's dead port and started a third process.  It needs an exit of a job.  Natural case caught in the boot test (`~/.pear/isotest/dock2/runs/base-2/launchd-stack.log`, old launchd, one of six plain boots): `com.apple.lsd` exited with status 0xa and was started TWICE after that one exit (a KeepAlive restart and a look-up of one of its names), the same mechanism for another job; in the other five plain boots no job with a KeepAlive restart ended and the Dock count stayed at one.  Forced: kill -9 the Dock and ask for its names from many processes: 2 Docks every time with the old launchd (log: `the job com.apple.Dock.agent exited, status 00000009`, `started the job`, a look-up of `com.apple.dock.fullscreen`, `started the job` again; picture with the reflection bands: `~/.pear/isotest/dock2/runs/forced-old/desktop.png`).  Why the first Dock ended in the ISO 26 boots is not known (not seen again).

What the Mac does (Apple open source `launchd-842.92.1`, `src/core.c`): `job_start()` begins with `if (unlikely(job_active(j))) { job_log(j, LOG_DEBUG, "Already started"); return; }` (line 4389), `job_active()` is true while `j->p` (the pid) is valid or a Mach service of the job is still active (line 6235); a respawn inside `ThrottleInterval` is a timer, not a second start (line 4407); the receive right of a service that the job gave up comes back to launchd, which keeps it for the next check-in.  One instance per job label, a look-up of a service of a running job never starts it again.

Fix (d branch `glass/dock2`, `darwin/launchd/launchd.c`): `job_start` returns when the job has a pid (`launchd: the job LABEL runs already (pid N), not started again`); the look-up restarts a job only when its pid is gone, otherwise it makes a new port for the dead one (`the port of NAME is dead, the job runs (pid N): no second instance`) and a hidden name stays not found until the check-in; `reap` marks an exited job not running so the next look-up starts it.  Test: `d/darwin/launchd/test/one-instance.sh` (kill the Dock, ask for its names from 8 processes, expect one Dock 25 s later).

Verification (ISO 26 `dv5.iso` + cache3.img read-only, 16 GB, new launchd put over /sbin by a nullfs mount before the login, `~/.pear/isotest/dock2/`): 10 fresh boots with the fix, one Dock in every one 90 s after the desktop; in each boot `one-instance.sh` (kill -9 the Dock and ask for its names, 12 s) ended with one Dock and a clean Dock picture (`runs/v2b-N/desktop-after-forced.png`; the old launchd: 2 Docks, `runs/forced-old/desktop.png`).  In one plain boot (`runs/v2b-5`) the guard fired by itself: `com.apple.lsd` exited, the KeepAlive instance was starting, a look-up of `com.apple.lsd.mapdb` found the dead port: `no second instance`, lsd was started twice in all (the old launchd: three times in `base-2`).  e2e (`finder-cocoa/test/e2e`, `E2E_LAYOUT=glass E2E_NO_REBOOT=1`, stub vmboot) s02 and s12 alone on four clean boots (three with the fix, one with the old launchd, nothing else running, run after the guest stopped copying its reports): s02 7/7 and s12 6/6 each time.  Not verified: a full ISO build with the fix (the launchd was put in by the nullfs mount), the Dock picture after a Dock exit that happens by itself.
