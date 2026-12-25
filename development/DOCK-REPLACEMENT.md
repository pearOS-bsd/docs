# The Dock

`apps/dock-cocoa` is the Dock of pearOS. The goal is two things:

1. Indistinguishable from Apple's under trace: the same Mach services looked up and provided, the same files
   opened, the same preference keys, distributed notifications and SkyLight requests.
2. Able to replace Apple's Dock on a real Mac (`com.apple.Dock.agent` booted out, ours started under the same
   label and service names) without the rest of the system noticing.

It is one Objective-C source on Foundation, QuartzCore, SkyLight, CoreUI, IconServices and CoreServices, without
AppKit, packaged as a bundle with `LSUIElement`, as Apple's is. It links Apple's frameworks on macOS and ours on
pearOS. Behaviour is learned by tracing and decompiling; the code is ours (BSD-2-Clause). Each service is
checked both ways: Apple's client against our server and our client against Apple's server.

Build: `make` on a Mac (`Dock.app`), `sh build-bsd.sh OUTDIR` on FreeBSD. `make check` runs the layout tests on
any host.

## State

Works: bar layout for bottom, left and right, icons through IconServices, running indicators, recents, badges of
running applications, magnification, launch bounce, hover labels, click to open, context menu, drag, resize,
minimize to a tile and restore (without the genie animation), full screen spaces, wallpaper window, first-start
default layout, the glass bar.

Missing: auto-hide, the genie animation, hot corners, Mission Control, Launchpad, folder stacks as a fan or
grid, notification badges from the push path, the Calendar tile's date (`docktileplugin`), most of the services
in `DOCK-SERVICES.md`.

Not verified: parity of the current build with the real Dock's trace.

## Facts about the real Dock (macOS 26.7.2)

* Job `gui/501/com.apple.Dock.agent` (`/System/Library/LaunchAgents/com.apple.Dock.plist`), `RunAtLoad false`,
  `KeepAlive` after the first demand unless it exited successfully, `POSIXSpawnType App`, `ThrottleInterval 1`.
* No hardened runtime, many private entitlements (`com.apple.private.SkyLight.*`, shared file lists,
  `dmd.policy`, `chrono.controls` and others).
* It draws the wallpaper: with the Dock stopped the desktop is black.
* Two windows, both the size of the display: level 20 (the bar) and level -2147483624 (wallpaper).

## Tracing

`research/dock-trace/capture.sh` (dtrace as root; `fs_usage` does not start on the VM). The reference trace is
`real-dock-startup-macos26.7.2.txt`. At startup the real Dock:

* looks up `CARenderServer`, `coreservicesd`, `dock.server`, `fonts`, `logd`, `PowerManagement.control`,
  `system.notification_center`, `windowserver.active`;
* checks in `com.apple.dock.server` and `EyeCandyDiagnose`;
* opens 28 XPC connections (analyticsd, appsleep, backgroundtaskmanagement, cfprefsd agent and daemon, Apple
  Events, lsbestappsuggestionmanager, sharedfilelistd, distributed_notifications, dmd.policy, dock.*,
  iconservices, lsd, ProgressReporting, tccd, trustd, uninstall, usernoted.dock, wallpaper,
  windowmanager.external);
* reads about 40 preference keys with `CFPreferencesCopyAppValue` (see `DOCK-CONFIG.md`);
* opens each application tile's bundle (`CodeResources`, `_CodeSignature`, `Info.plist`, executable,
  `PlugIns/*.docktileplugin`).

`research/dock-trace/compare.py` compares our trace with it; `trace-ours.sh`, `shot-ours.sh` and `pixdiff.py`
capture ours. Running ours on the Mac with the Dock's entitlements needs AMFI relaxed
(`amfi_get_out_of_my_way=1`).

## Creating the window and content

Create the layer context first (`+[CAContext contextWithCGSConnection:options:]`), then
`SLSNewWindowWithOpaqueShapeAndContext` with type 5 and the CAContext object as the context argument (type 2
gives an empty window, 0 and 1 fail), set level and order in an `SLSTransaction`, then `-[CAContext setLayer:]`
and `[CATransaction flush]` with a running run loop.

## Measurements used by the layout

1280 x 800: bar 66 high, 5 px above the bottom, pitch 50 at tile size 46, separators 22.4; the list's
accessibility frame matches within 0.6 px (`make check`). The tile size shrinks until the bar fits (margin 36 at
the bottom, 18 at the sides). After the persistent applications come the running ones that are not in the Dock
(`_LSCopyRunningApplicationArray(0xFFFFFFFE)`), then recents that are not running. A side bar is 5 px from the
edge, tile size + 16 thick, starting 18 below the menu bar.

Hover label: a black pill 27 px high, its top 40 px above the bar, a 12 px pointer ending 9 px above the bar,
white 14 pt text, width text + 26.6.

Badge: a red circle of 17 px (244, 63, 53) at icon right - 19, icon top. The number for a running application is
LaunchServices' `StatusLabel`.

Bar glass (dark), read from the Dock's layers: `CABackdropLayer` with `glassBackground` over a `CASDFLayer` with
corner radius 22, continuous; inner refraction -60 with height 20, blur radius 3, face colour matrix white 0.9,
black 0.075, saturation 1.06, fill black 0.1, shadow offset (0, 8), radius 24, opacity 0.05. A separator is a
1 x 48 layer, grey 0.2549, `plusL`. Icon layers use `minificationFilter` lanczos on 128 x 128, 16 bits per
component, Display P3 images. The default tile size at 1280 x 800 is 52; the rule for other displays is not
known. The light appearance values are not measured.

## Icons when the icon agent dies

A request in flight answers with a placeholder, so `DockIcons.m` uses `getImageForImageDescriptor:completion:`
(nil on failure) and retries every 4 s. A connection to a dead `iconservicesagent` does not recover, so after
20 s of failures for two or more tiles the Dock exits with status 1 and launchd restarts it and the agent (at
most 3 times per boot, `/tmp/dock-icon-restarts`).

## One instance per job

launchd (`d/darwin/launchd`) does not start a job that already has a process: a look-up of a service whose port
died while the job runs makes a new port, as `job_start()` of launchd-842 does with `job_active`. Test:
`d/darwin/launchd/test/one-instance.sh`.
