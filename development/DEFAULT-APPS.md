# The applications macOS ships, and the order we write our own (2026-12-15)

Goal (owner): our own version of every application of macOS, visible and hidden, such that replacing Apple's with ours goes unnoticed: behaviour, windows, menus, shortcuts, preference keys, documents, URL schemes, Apple events, services, bundle structure.  Apple's files, icons and sounds never go into a repository or a bundle of ours.

## Owner's decisions
* Generic names stay as on the Mac (Notes, Clock, Calculator).
* Apple's trademarks get names of our own (Safari is **Pafari**, FaceTime is **FakeTime**, iMovie is **pMovie**, the same pattern for others).  Bundle identifiers, URL schemes, file types and executable names stay compatible, so Mac programs still find them.
* Screenshots are among the first applications.  Accessibility has the lowest priority of all.

## Order
1. **Launchers** (no window of their own): done, `apps/launchers`.
2. **Screenshots**: `screencapture` (screens, rectangles, rectangle selection) and the hot keys work on pearOS (below); window selection, ``Screenshot.app` (launcher: done, `apps/launchers`) and `screencaptureui` (the toolbar) are not done.
3. **Small AppKit applications** (done: Stickies, Digital Color Meter, Calculator Basic mode: `apps/stickies`, `apps/digitalcolormeter`, `apps/calculator`, compared with the originals on the Mac VM, see their READMEs) with their own documents and no private daemon: Stickies (190 KB, 0 private frameworks, 3 nibs), Digital Color Meter, Archive Utility, DiskImageMounter, Ticket Viewer, Dictionary, TextEdit (finish the existing one as a Mach-O).
4. **Utilities**: Script Editor, Console, Activity Monitor, Terminal, Font Book, Grapher, Audio MIDI Setup, Disk Utility, System Information, Keychain Access.
5. **SwiftUI applications and those with daemons**: Calculator, Clock, Calendar, Reminders, Notes, Preview, Mail and the rest of rating 4 and 5.
6. **Accessibility** programs, last.

## Screenshots: who does what on macOS 26.7.2 (measured)
* The hot keys are the window server's symbolic hot keys 28 (Cmd-Shift-3), 29 (with Control), 30 (Cmd-Shift-4), 31 (with Control), 184 (Cmd-Shift-5); our WindowServer already holds the table (`SkyLight/server/sls_hotkey_defaults.c`) but does **not match events against it yet**.
* **SystemUIServer** registers them (its binary imports `CGSSetSymbolicHotKeyWithExclusion`, `CGSIsSymbolicHotKeyEnabled`, names `/usr/sbin/screencapture`) and on a key starts `/usr/sbin/screencapture`.
* Seen with synthetic key events (dtrace `posix_spawn` and `ps`): Cmd-Shift-3 `screencapture -pd`; Control-Cmd-Shift-3 `-pcd`; Cmd-Shift-4 `-pdin -z keyboard.selection`; Control-Cmd-Shift-4 `-pdinc`; Cmd-Shift-5 `-pdiU -z keyboard.interactive`.  (For the first, second and fourth only the first argument was recorded: a `-z` argument may follow.)  The interactive ones start `screencaptureui`.
* The file of Cmd-Shift-3 was `~/Desktop/Screenshot 2026-12-14 at 16.50.28.png`.
* The wire, from the decompiled SkyLight 26.7.2: `HWCaptureDesktop` 30258 (request 0x68: two rects, display at 0x60, options at 0x64; reply 0x54: the port of an IOSurface at 0x1c, the captured rect at 0x30).  A symbolic hot key is registered with `SetSymbolicHotKey...` 30209 (id at 0x20, symbolic number at 0x28; the id is a per-process handle SkyLight makes for the caller's pointer) and comes back as a system-defined event, subtype 6, `data1` = the caller's own value (SkyLight translates the handle back; seen with our server).
* On pearOS (branches `feature/screen-capture` of SkyLight, WindowServer, d; `feature/default-apps` of apps; FreeBSD VM, 2026-12-15): the window server answers 30258 with the composed pixels and `wsbridge` makes the IOSurface; it matches the keys and sends the event; `systemuiserver-cocoa` starts `screencapture`.  Command-Shift-3 wrote the screen (identical to the window server's own dump except for the pointer); Command-Shift-4 and an injected drag wrote exactly that rectangle.
* Window capture is NOT answered: on macOS 26 `CGWindowListCreateImage` sends `WindowListIsDefaultScreenCapturable` (32061) and `WindowListCreateImage` (32045, complex, 0x7c bytes: a port descriptor@0x1c, rects@0x30 and @0x50, options@0x70..0x78; the server filters the list by what the caller may capture, using its audit token and TCC), and then `HWCaptureWindowListToIOSurface` (30259: request 0x6c + 4 * count with the rects@0x20 and @0x40, the count@0x60 and the ids@0x64; reply 0x34 with the IOSurface port@0x1c).  Not implemented: the compositor can draw only chosen windows if `sorted()` in `WindowServer/src/server.c` is given a filter (tried, reverted untested).  The client also needs a TCC row (`kTCCServiceScreenCapture`) or it returns no pictures of other programs' windows (`tccd` reads `TCC.db`).
* Open: the selection overlay is invisible in the minimal lab stack of the FreeBSD VM: a window of more than about 500 KB of pixels (about 450 x 280) is never drawn there, whatever its style (the layer's contents arrive as an object that `ca_scene.c` parses wrongly: image 1065353216x0, "image MISSING"), while the same window is fine at 400 x 300; whether the full stack of the ISO draws such windows was not checked (the Finder's windows are larger and are drawn there); `screencaptureui` / the toolbar of `Screenshot.app` (Command-Shift-5: `screencapture -U`) are not done; nothing of this is in the ISO; the key presses were injected, not typed.
* What Apple's tool writes (macOS 26 runner, `apps/screencapture/test/oracle.sh`): PNG by default whatever the file's extension, `-R` 1:1 in points, 72 dpi on a 1x screen, the metadata `kMDItemIsScreenCapture`, `kMDItemScreenCaptureType` (`display` for a screen, `selection` for `-R`), `kMDItemScreenCaptureGlobalRect` (four reals); with `-p` the file goes to the preference's `location` as `<name> <date> at <time>.<type>`, a taken name gets ` 1`.

## The applications on pearOS (state 2026-12-15, FreeBSD VM, the Mac-built binaries)
Stickies (a borderless window) starts, draws and saves its files.  The programs that make a titled window stopped in `-[NSWindow initWithContentRect:styleMask:backing:defer:]` in the minimal lab stack of the FreeBSD VM.  **Cause (found 2026-12-15, evidence below): that stack had no server for `com.apple.iohideventsystem`.**  Every titled AppKit window asks it once (`-[NSThemeFrame _updateButtons]` ... `+[NSEvent doubleClickInterval]` -> `NXClickTime` -> `IOHIDEventSystemClientCreateWithType` -> `io_hideventsystem_open`, a Mach message to the port that our launchd makes at its start); with nobody reading the port the main thread waits in `mach_msg` for ever.  Stack of the stuck main thread (machstack + symaddr on the stuck Digital Color Meter): `mach_msg` <- `io_hideventsystem_open` <- `__IOHIDEventSystemClientRefresh` <- `IOHIDEventSystemClientCreateWithType` <- `IOHIDCopyHIDParameterFromEventSystem` <- `NXClickTime` <- `GetDblTime` <- `+[NSEvent doubleClickInterval]` <- `-[NSPressGestureRecognizer initWithTarget:action:]` <- `-[NSControl _setupGestureRecognizers]` <- `-[NSThemeFrame _updateButtons]` <- `-[NSFrameView initWithFrame:styleMask:owner:]` <- `-[NSWindow initWithContentRect:styleMask:backing:defer:]`.  The `ulock ... lost wakeup` lines and the death of Apple's `coreservicesd` are not the cause: `coreservicesd` is not in that stack (the lab stack ran `svc-stub` for it), and the FileIDTree routines were never called.  The image of the ISO (and `d/session/stack-dock-finder.sh`) already starts `hid-stub` (IOKit/hid-stub, since 2026-12-01); a lab stack built by hand must start it too (`hid-stub` takes the service from launchd).
A/B on a throwaway ISO VM (dv11.iso, 2026-12-15): `kill -STOP` of hid-stub, start Digital Color Meter: only 1x1 windows, the process waits in `mach_msg`; `kill -CONT`: the 409 x 217 window appears.  With hid-stub running, Digital Color Meter (409 x 217) and Calculator (230 x 408) show their titled windows (screenshots by `wsshot`).  TextEdit (`apps/textedit-mac`) now gets past `NSWindow init` as well, but its windows (603 x 537, two of them, and a 500 x 500 helper) are never ordered in: `WSD_WINLOG=1` shows no order-in operation from the program (only the helper is ordered out), a click on its Dock tile changes nothing.  Not solved; it is a document-based application, Digital Color Meter and Calculator order their windows themselves.  Apple's own TextEdit from the cache disk needs `com.apple.appkit.xpc.openAndSavePanelService` (an untitled document opens an Open panel; the service is missing), so it shows no document window either.

## Trademarks
The column "trademark" follows Apple's list (apple.com/legal/intellectual-property/trademark/appletmlist.html, read 2026-12-15).  "check" means the name is not on that list but may be protected.  "contains Mac/iPhone/iOS" means the hardware or system name is inside.  The proposals are proposals: only Pafari, FakeTime and pMovie were decided by the owner, and none was searched for conflicts with other companies' marks.  "Pission Control" was rejected as a reading of the pattern (Pear Control proposed).  iMovie and the other purchasable Apple applications (Pages, Numbers, Keynote, GarageBand) are not part of macOS itself and were not in the inventory.

## Inventory (339 bundles)
Read on the Mac VM (macOS 26.7.2, x86_64 slices, vGPU boot, 2026-12-17): EVERY `.app` directory on every volume, nested ones included (`Contents/Applications`, `Contents/Library/LoginItems`, `Contents/Support`, `Frameworks/**/Resources`, `PrivateFrameworks/**`, `Input Methods`, `Image Capture`, `Services`, `Templates`, the App cryptex under `/System/Volumes/Preboot/Cryptexes/App`, `/Library/**`, `/usr/libexec`, `/Applications`).  One row per bundle path: the column "where" is the full parent directory (the bundle is `where/app.app`; the same name in two places is two rows).  Not counted: daemons, XPC services, `.appex` extensions and `.service` bundles that are not `.app` directories, and our own test builds under the user's home.  Raw result: `~/.pear/tmp/inventory/out/` (the scan lists, `mdfind`, `system_profiler`, one folder per bundle with Info.plist, `otool -L`, `lipo`, entitlements).
Columns: KB = x86_64 executable (KiB); MB = whole bundle; priv = private frameworks linked directly; mach = names in the sandbox's mach-lookup exceptions (the daemons it talks to; 0 for programs that are not sandboxed even if they use daemons); nib = interface files.  The 200 rows of the first pass keep their first-pass numbers; the rows added later were measured the same way except MB (disk blocks of `du -sk`) and nib (every `.nib` and `.storyboardc` in the bundle), so their numbers can differ a little.
Rating 1 (launcher or stub) to 5 (very large), computed: 1 = at most 140 KB, 3 private frameworks, 2 mach names, 1 nib, no SwiftUI; 2 = 500 KB, 8, 6, 8 nibs; 3 = 2 MB, 16, 30; 4 = 8 MB, 40, 100, 64 nibs; 5 = beyond; one more for SwiftUI (we have no complete open SwiftUI).  It measures size and coupling, not the work of the window: read it as an estimate.
Cross-check: `find` over every volume found 340 bundle paths, 339 after dropping our own test build `/Users/Shared/lsq/Calc.app` (plus the symlink `/Applications/Safari.app`, which is the same bundle as the cryptex one); `mdfind 'kMDItemKind == "Application"'` and `system_profiler SPApplicationsDataType` list the same apps except the nested helper bundles they do not index (34 of ours) and the `.service` bundles and `iTerm.app` terminfo file they wrongly list.  The only `/Applications` bundles are GarageBand, iMovie and the Keynote, Numbers and Pages "Creator Studio" stubs.

| app | where | identifier | UI | KB | MB | priv | mach | nib | rating | trademark | our name (proposal) | status |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| PassViewer | /System/Library/CoreServices | com.apple.PassViewer | none/C | 0 | 0.3 | 0 | 0 | 0 | 1 | no |  |  |
| Apps | /System/Applications | com.apple.apps.launcher | none/C | 26 | 1.3 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Mission Control | /System/Applications | com.apple.exposelauncher | none/C | 26 | 0.5 | 0 | 0 | 0 | 1 | yes | Pear Control | done (apps/launchers) |
| ShortcutDroplet | /System/Library/CoreServices | com.apple.shortcuts.droplet | none/C | 26 | 0.1 | 1 | 0 | 0 | 1 | no |  |  |
| Siri | /System/Applications | com.apple.siri.launcher | none/C | 26 | 6.2 | 0 | 0 | 0 | 1 | yes | Piri | done (apps/launchers) |
| Time Machine | /System/Applications | com.apple.backup.launcher | none/C | 26 | 1.9 | 0 | 0 | 0 | 1 | yes | Pime Machine | done (apps/launchers) |
| AirDrop | /System/Library/CoreServices/Finder.app/Contents/Applications | com.apple.finder.Open-AirDrop | none/C | 30 | 0.3 | 0 | 0 | 0 | 1 | yes | PearDrop | done (apps/launchers) |
| All My Files | /System/Library/CoreServices/Finder.app/Contents/Applications | com.apple.finder.Open-AllMyFiles | none/C | 30 | 1.4 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Computer | /System/Library/CoreServices/Finder.app/Contents/Applications | com.apple.finder.Open-Computer | none/C | 30 | 0.2 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Network | /System/Library/CoreServices/Finder.app/Contents/Applications | com.apple.finder.Open-Network | none/C | 30 | 2.5 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Recents | /System/Library/CoreServices/Finder.app/Contents/Applications | com.apple.finder.Open-Recents | none/C | 30 | 1.4 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| iCloud Drive | /System/Library/CoreServices/Finder.app/Contents/Applications | com.apple.finder.Open-iCloudDrive | none/C | 30 | 0.5 | 0 | 0 | 0 | 1 | yes | Pear Cloud Drive | done (apps/launchers) |
| Screen Time | /System/Library/CoreServices | com.apple.ScreenTimeWidgetApplication | none/C | 31 | 1.5 | 0 | 0 | 0 | 1 | no |  | done (apps/screentime): measured 2026-12-18: one empty 1024x705 window "Screen Time" at (128,30), menus Screen Time, File, Edit, Format, View, Window, Help; ours equal (same frame, empty); File/Format item lists not read (AX probe timed out) |
| Game Center | /System/Library/CoreServices | com.apple.gamecenter | AppKit | 34 | 3.0 | 1 | 0 | 1 | 1 | check | Pame Center | no window (12 s probe after open, 2026-12-18: process starts, CG window list empty): nothing to write |
| AddressBookUrlForwarder | /System/Library/CoreServices | com.apple.AddressBook.UrlForwarder | AppKit | 35 | 0.3 | 0 | 0 | 1 | 1 | no |  |  |
| About This Mac | /System/Library/CoreServices/Applications | com.apple.AboutThisMacLauncher | AppKit | 36 | 0.8 | 0 | 1 | 1 | 1 | contains Mac | About This Pear | done (apps/launchers) |
| Paired Devices | /System/Library/CoreServices | com.apple.PairedDevices | AppKit | 36 | 0.6 | 3 | 0 | 0 | 1 | no |  |  |
| Batteries | /System/Library/CoreServices | com.apple.Batteries | none/C | 39 | 0.6 | 0 | 0 | 0 | 1 | no |  |  |
| AOSUIPrefPaneLauncher | /System/Library/CoreServices | com.apple.AOSUIPrefPaneLauncher | AppKit | 43 | 0.1 | 2 | 2 | 1 | 1 | no |  |  |
| Shortcuts Events | /System/Library/CoreServices | com.apple.shortcuts.events | AppKit | 43 | 0.1 | 3 | 2 | 0 | 1 | no |  |  |
| CalendarFileHandler | /System/Library/CoreServices | com.apple.CalendarFileHandler | AppKit | 44 | 1.4 | 2 | 0 | 1 | 1 | no |  |  |
| Memory Slot Utility | /System/Library/CoreServices | com.apple.MemorySlotUtility | AppKit | 44 | 0.3 | 1 | 0 | 1 | 1 | no |  | written (apps/memoryslotutility, branch feature/memoryslotutility, not merged to main) |
| Automator Installer | /System/Library/CoreServices | com.apple.AutomatorInstaller | AppKit | 46 | 2.0 | 0 | 0 | 1 | 1 | no |  |  |
| Pass Viewer | /System/Library/CoreServices | com.apple.Pass-Viewer | AppKit | 48 | 3.2 | 2 | 0 | 1 | 1 | no |  | 2026-12-18 12 s probe: menu bar (File: New, Open...) but no window; needs a .pkpass; not written |
| RegisterPluginIMApp | /System/Library/CoreServices | com.apple.pluginIM.pluginIMRegistrator | AppKit | 48 | 0.3 | 0 | 0 | 1 | 1 | no |  |  |
| UIKitSystem | /System/Library/CoreServices | com.apple.UIKitSystemApp | none/C | 48 | 0.2 | 2 | 0 | 0 | 1 | no |  |  |
| RapportUIAgent | /System/Library/CoreServices | com.apple.RapportUIAgent | AppKit | 49 | 0.3 | 3 | 0 | 0 | 1 | no |  |  |
| Coverage Details | /System/Library/CoreServices | com.apple.NewDeviceOutreachApp | AppKit | 50 | 0.3 | 1 | 1 | 0 | 1 | no |  |  |
| AppleScript Utility | /System/Library/CoreServices | com.apple.AppleScriptUtility | AppKit | 52 | 2.0 | 1 | 0 | 1 | 1 | yes | PearScript Utility |  |
| Automator Application Stub | /System/Library/CoreServices | com.apple.Automator.Automator-Application-Stub | AppKit | 52 | 2.9 | 1 | 0 | 0 | 1 | no |  |  |
| Install in Progress | /System/Library/CoreServices | com.apple.PackageUIKit.Install-in-Progress | AppKit | 54 | 0.6 | 2 | 0 | 1 | 1 | no |  | 2026-12-18 12 s probe: process ends, no window (started by the installer); not written |
| JavaLauncher | /System/Library/CoreServices | com.apple.JavaLauncher | AppKit | 54 | 1.2 | 1 | 0 | 1 | 1 | no |  |  |
| TextInputSwitcher | /System/Library/CoreServices | com.apple.TextInputSwitcher | AppKit | 54 | 0.2 | 1 | 1 | 1 | 1 | no |  |  |
| Database Events | /System/Library/CoreServices | com.apple.databaseevents | AppKit | 63 | 0.3 | 0 | 0 | 1 | 1 | no |  |  |
| DiskImageMounter | /System/Library/CoreServices | com.apple.DiskImageMounter | AppKit | 63 | 0.4 | 2 | 0 | 1 | 1 | no |  | written (apps/diskimagemounter, branch feature/diskimagemounter, not merged to main) |
| Screenshot | /System/Applications/Utilities | com.apple.screenshot.launcher | none/C | 63 | 1.6 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| WatchFaceAlert | /System/Library/CoreServices | com.apple.WatchFaceAlert | AppKit | 65 | 0.4 | 1 | 1 | 1 | 1 | no |  |  |
| Image Capture | /System/Applications | com.apple.Image_Capture | AppKit | 67 | 5.8 | 0 | 0 | 0 | 1 | no |  |  |
| Rosetta 2 Updater | /System/Library/CoreServices | com.apple.OAHSoftwareUpdateApp | none/C | 68 | 2.4 | 0 | 0 | 1 | 1 | yes | Translator Updater | no window (12 s probe, 2026-12-18): nothing to write |
| Script Menu | /System/Library/CoreServices | com.apple.ScriptMenuApp | AppKit | 68 | 0.4 | 0 | 0 | 1 | 1 | no |  |  |
| Folder Actions Setup | /System/Library/CoreServices/Applications | com.apple.FolderActionsSetup | AppKit | 79 | 1.9 | 1 | 0 | 1 | 1 | no |  | written (apps/folderactionssetup): window 480 x 378, enable box, folders and scripts tables, through System Events' folder action suite, compared on the Mac VM 2026-12-18; the script chooser sheet is ours, not measured |
| StageManagerOnboarding | /System/Library/CoreServices | com.apple.windowmanager.StageManagerOnboarding | AppKit | 81 | 2.4 | 3 | 0 | 0 | 1 | yes | Stage Planner introduction |  |
| FileProvider-Feedback | /System/Library/CoreServices | com.apple.FileProvider-Feedback | AppKit | 93 | 1.6 | 1 | 0 | 0 | 1 | no |  |  |
| FolderActionsDispatcher | /System/Library/CoreServices | com.apple.FolderActionsDispatcher | AppKit | 107 | 1.7 | 1 | 0 | 1 | 1 | no |  |  |
| OSDUIHelper | /System/Library/CoreServices | com.apple.OSDUIHelper | AppKit | 115 | 0.7 | 0 | 0 | 0 | 1 | no |  |  |
| Image Events | /System/Library/CoreServices | com.apple.imageevents | AppKit | 121 | 0.5 | 0 | 0 | 1 | 1 | no |  |  |
| AirPort Base Station Agent | /System/Library/CoreServices | com.apple.AirPortBaseStationAgent | none/C | 122 | 0.3 | 1 | 0 | 0 | 1 | yes | PirPort Base Station Agent |  |
| Digital Color Meter | /System/Applications/Utilities | com.apple.DigitalColorMeter | AppKit | 128 | 2.4 | 1 | 0 | 1 | 1 | no |  | done: apps/digitalcolormeter |
| MTLReplayer | /System/Library/CoreServices | com.apple.MTLReplayer | AppKit | 135 | 0.9 | 3 | 1 | 0 | 1 | no |  |  |
| ScreenSaverEngine | /System/Library/CoreServices | com.apple.ScreenSaver.Engine | AppKit | 34 | 1.4 | 0 | 3 | 1 | 2 | no |  | 2026-12-18 probe: full-screen saver view, no window for Accessibility, menu Quit/Edit only; loads the chosen .saver module; not written |
| ShortcutsActions | /System/Library/CoreServices | com.apple.ShortcutsActions | SwiftUI | 38 | 0.1 | 0 | 0 | 0 | 2 | no |  |  |
| SystemIntents | /System/Library/CoreServices | com.apple.SystemIntents | SwiftUI | 39 | 0.1 | 1 | 0 | 0 | 2 | no |  |  |
| MusicRecognitionMac | /System/Library/CoreServices | com.apple.musicrecognition.mac | SwiftUI | 40 | 2.2 | 0 | 0 | 0 | 2 | no |  |  |
| WorkoutAlert-Mac | /System/Library/CoreServices | com.apple.WorkoutAlert-Mac | SwiftUI+AppKit | 49 | 0.2 | 0 | 0 | 0 | 2 | no |  |  |
| rcd | /System/Library/CoreServices | com.apple.rcd | none/C | 49 | 0.2 | 6 | 1 | 0 | 2 | no |  |  |
| TipsSpotlightHandler | /System/Library/CoreServices | com.apple.tips | SwiftUI+AppKit | 53 | 1.6 | 1 | 0 | 0 | 2 | no |  |  |
| GameTrampoline | /System/Library/CoreServices | com.apple.GameTrampoline | SwiftUI+AppKit | 54 | 1.6 | 1 | 0 | 0 | 2 | no |  |  |
| iCloud+ | /System/Library/CoreServices | com.apple.icq | AppKit | 54 | 9.6 | 3 | 4 | 1 | 2 | yes | Pear Cloud+ |  |
| Install Command Line Developer Tools | /System/Library/CoreServices | com.apple.dt.CommandLineTools.installondemand | AppKit | 55 | 3.3 | 2 | 0 | 2 | 2 | no |  | 2026-12-18 60 s probe on the Mac VM: no window (no process left after 12 polls of 5 s; tools already installed); not written |
| ScriptMonitor | /System/Library/CoreServices | com.apple.ScriptMonitor | AppKit | 58 | 0.2 | 0 | 0 | 2 | 2 | no |  |  |
| PeopleViewService | /System/Library/CoreServices | com.apple.PeopleViewService | AppKit | 66 | 2.7 | 7 | 0 | 0 | 2 | no |  |  |
| Software Update | /System/Library/CoreServices | com.apple.SoftwareUpdate | AppKit | 70 | 1.2 | 3 | 0 | 2 | 2 | no |  | no window of its own (2026-12-18): opening it shows System Settings > General > Software Update (ours); nothing to write |
| Ticket Viewer | /System/Library/CoreServices/Applications | com.apple.Ticket-Viewer | AppKit | 70 | 3.5 | 1 | 0 | 2 | 2 | no |  | written (apps/ticketviewer): window and toolbar equal to the original on the Mac VM |
| DiscHelper | /System/Library/CoreServices | com.apple.DiscHelper | AppKit | 77 | 0.4 | 1 | 1 | 3 | 2 | no |  |  |
| CoreLocationAgent | /System/Library/CoreServices | com.apple.CoreLocationAgent | AppKit | 78 | 0.4 | 4 | 0 | 1 | 2 | no |  |  |
| iOS App Installer | /System/Library/CoreServices/Applications | com.apple.IPAInstaller | AppKit | 78 | 0.6 | 5 | 2 | 1 | 2 | contains iOS | Phone App Installer |  |
| Keychain Circle Notification | /System/Library/CoreServices | com.apple.security.Keychain-Circle-Notification | AppKit | 96 | 0.3 | 7 | 0 | 1 | 2 | yes | Keyring Circle Notification |  |
| ThermalTrap | /System/Library/CoreServices | com.apple.ThermalTrap | AppKit | 100 | 0.3 | 0 | 0 | 3 | 2 | no |  |  |
| ProfileHelper | /System/Library/CoreServices | com.apple.mcx.ProfileHelper | AppKit | 105 | 1.3 | 2 | 4 | 0 | 2 | no |  |  |
| Captive Network Assistant | /System/Library/CoreServices | com.apple.CaptiveNetworkAssistant | AppKit | 107 | 0.4 | 3 | 2 | 2 | 2 | no |  | no window (probe, 2026-12-18; shown only when a captive portal is detected): nothing to write |
| Expansion Slot Utility | /System/Library/CoreServices/Applications | com.apple.ExpansionSlotUtility | AppKit | 108 | 1.1 | 1 | 0 | 4 | 2 | no |  | done: `apps/expansionslotutility` (the not-intended-for-this-system alert, 260 x 218, menus Expansion Slot Utility and File) |
| KeyboardSetupAssistant | /System/Library/CoreServices | com.apple.KeyboardSetupAssistant | AppKit | 112 | 2.9 | 3 | 0 | 3 | 2 | no |  | exists: apps/ksa (GNUstep); 2026-12-18 probe of the original: bundle is KeyboardSetupAssistant.app, one 800x632 window "Keyboard Setup Assistant" at (240,84) with Quit and Continue at the bottom |
| Migration Assistant | /System/Applications/Utilities | com.apple.MigrateAssistant | AppKit | 114 | 1.3 | 8 | 0 | 4 | 2 | no |  | written (apps/migrationassistant): intro page only (no transfer) |
| UnmountAssistantAgent | /System/Library/CoreServices | com.apple.UnmountAssistantAgent | AppKit | 126 | 0.9 | 4 | 0 | 1 | 2 | no |  |  |
| Bluetooth File Exchange | /System/Applications/Utilities | com.apple.BluetoothFileExchange | AppKit | 128 | 2.4 | 1 | 1 | 3 | 2 | no |  | written (apps/bluetoothfileexchange): 'Bluetooth Hardware is Off' dialog and menus compared on the Mac VM (no controller); Send File and Browse Device not written |
| Problem Reporter | /System/Library/CoreServices | com.apple.ProblemReporter | AppKit | 131 | 1.5 | 7 | 0 | 3 | 2 | no |  |  |
| TextInputMenuAgent | /System/Library/CoreServices | com.apple.TextInputMenuAgent | AppKit | 133 | 0.5 | 7 | 0 | 1 | 2 | no |  |  |
| BluetoothUIServer | /System/Library/CoreServices | com.apple.BluetoothUIServer | AppKit | 138 | 3.2 | 3 | 0 | 8 | 2 | no |  |  |
| UserNotificationCenter | /System/Library/CoreServices | com.apple.UserNotificationCenter | AppKit | 140 | 0.4 | 4 | 0 | 2 | 2 | no |  |  |
| AddPrinter | /System/Library/CoreServices | com.apple.print.add | AppKit | 141 | 4.1 | 3 | 0 | 3 | 2 | no |  |  |
| OBEXAgent | /System/Library/CoreServices | com.apple.OBEXAgent | AppKit | 142 | 1.4 | 1 | 0 | 2 | 2 | no |  |  |
| PowerChime | /System/Library/CoreServices | com.apple.PowerChime | AppKit | 147 | 0.6 | 6 | 0 | 3 | 2 | no |  |  |
| BluetoothSetupAssistant | /System/Library/CoreServices | com.apple.BluetoothSetupAssistant | AppKit | 155 | 1.9 | 1 | 0 | 3 | 2 | no |  |  |
| Directory Utility | /System/Library/CoreServices/Applications | com.apple.DirectoryUtility | AppKit | 168 | 3.8 | 1 | 0 | 5 | 2 | no |  | written (apps/directoryutility): 809 x 637, Services, Search Policy, Directory Editor (read only, OpenDirectory), lock via Authorization Services, compared on the Mac VM 2026-12-18; editing, Active Directory/LDAP setup, Connect not written |
| NetAuthAgent | /System/Library/CoreServices | com.apple.NetAuthAgent | AppKit | 177 | 1.4 | 5 | 0 | 5 | 2 | no |  |  |
| DVD Player | /System/Library/CoreServices/Applications | com.apple.DVDPlayer | AppKit | 187 | 3.5 | 1 | 0 | 1 | 2 | no |  | done: `apps/dvdplayer` (empty grey Viewer 731 x 576, all menus, disc items dimmed; no DVD engine, so Open DVD Media says playback is unavailable) |
| Stickies | /System/Applications | com.apple.Stickies | AppKit | 190 | 2.2 | 0 | 0 | 3 | 2 | no |  | done: apps/stickies |
| System Events | /System/Library/CoreServices | com.apple.systemevents | AppKit | 201 | 0.8 | 2 | 0 | 1 | 2 | no |  |  |
| Installer Progress | /System/Library/CoreServices | com.apple.Installer-Progress | AppKit | 205 | 0.5 | 4 | 0 | 1 | 2 | no |  | 2026-12-18 12 s probe: process ends, no window (started by the installer); not written |
| SpacesTouchBarAgent | /System/Library/CoreServices | com.apple.SpacesTouchBarAgent | AppKit | 222 | 0.5 | 2 | 0 | 0 | 2 | no |  |  |
| iCloud | /System/Library/CoreServices | com.apple.CloudKit.ShareBear | AppKit | 222 | 3.1 | 3 | 2 | 1 | 2 | yes | Pear Cloud | no window (12 s probe, 2026-12-18; process starts, no window): nothing to write |
| IOUIAgent | /System/Library/CoreServices | com.apple.IOUIAgent | AppKit | 224 | 0.6 | 2 | 1 | 0 | 2 | no |  |  |
| Desk View | /System/Library/CoreServices/Applications | com.apple.DeskCam | AppKit | 229 | 2.9 | 2 | 0 | 0 | 2 | no |  | done: `apps/deskview` (907 x 680 dark window, Share with Desk View sheet, menus; no camera, Start Desk View dimmed). 2026-12-18 retry on a fresh boot: under the sheet the window (bg 42/255) shows only the camera-off symbol and bold grey "No Desk View camera is connected"; Continue just closes the sheet; View > Always Show Setup reopens it; the accessibility tree also holds a set-up panel (Set up Desk View, three steps, zoom slider, dimmed Start Desk View) that is invisible without a camera, so not drawn; the sheet artwork (animated monitor + iPhone) is Apple's, ours is a symbol |
| NowPlayingTouchUI | /System/Library/CoreServices | com.apple.NowPlayingTouchUI | AppKit | 240 | 0.6 | 4 | 0 | 1 | 2 | no |  |  |
| Certificate Assistant | /System/Library/CoreServices | com.apple.CertificateAssistant | AppKit | 254 | 9.3 | 0 | 0 | 5 | 2 | no |  | written (apps/certificateassistant): Introduction, Options, Create Your Certificate (self-signed into the login keychain), compared on the Mac VM 2026-12-18; other five choices, override defaults, CA pages not written |
| Installer | /System/Library/CoreServices | com.apple.installer | AppKit | 274 | 5.3 | 8 | 0 | 2 | 2 | no |  | written (apps/installer): Open panel, Install window, Introduction, Installation Type, install with /usr/sbin/installer; compared on the Mac VM 2026-12-18; Read Me / License / Summary / Change Install Location / Installer Log not measured or written |
| TextEdit | /System/Applications | com.apple.TextEdit | AppKit | 338 | 1.9 | 1 | 0 | 8 | 2 | no |  | exists: apps/textedit (GNUstep) |
| Dictionary | /System/Applications | com.apple.Dictionary | AppKit | 359 | 2.4 | 3 | 2 | 7 | 2 | no |  | written (apps/dictionary, branch feature/dictionary, not merged to main) |
| Automator | /System/Applications | com.apple.Automator | AppKit | 370 | 4.8 | 1 | 0 | 11 | 2 | no |  | written (apps/automator): document type sheet, window 1000 x 699, real library from the .action bundles, description pane, workflow cards, compared on the Mac VM 2026-12-18; running, saving, Variables, parameters, Media not written |
| Archive Utility | /System/Library/CoreServices/Applications | com.apple.archiveutility | AppKit | 383 | 2.8 | 4 | 1 | 5 | 2 | no |  | written (apps/archiveutility): expands zip/tar/gz like the original (same files), Settings window |
| Wireless Diagnostics | /System/Library/CoreServices/Applications | com.apple.wifi.diagnostics | AppKit | 407 | 4.8 | 3 | 0 | 24 | 2 | no |  | 2026-12-18 60 s probe on the Mac VM: no window (process gone, the VM has no Wi-Fi interface); not written |
| Script Editor | /System/Applications/Utilities | com.apple.ScriptEditor2 | AppKit | 435 | 2.5 | 0 | 0 | 10 | 2 | no |  | written (apps/scripteditor): run/compile with OSAKit, compared on the Mac VM |
| ColorSync Utility | /System/Applications/Utilities | com.apple.ColorSyncUtility | AppKit | 460 | 7.7 | 1 | 0 | 28 | 2 | yes | ColorPink Utility |  |
| BluetoothUIService | /System/Library/CoreServices | com.apple.BluetoothUIService | none/C | 34 | 2.4 | 2 | 15 | 0 | 3 | no |  |  |
| AirPlayUIAgent | /System/Library/CoreServices | com.apple.AirPlayUIAgent | AppKit | 92 | 0.4 | 7 | 8 | 3 | 3 | yes | PirPlayUIAgent |  |
| Family | /System/Library/CoreServices | com.apple.Family | AppKit | 97 | 0.3 | 3 | 10 | 1 | 3 | no |  | no window (12 s probe, 2026-12-18; process starts, no window): nothing to write |
| EscrowSecurityAlert | /System/Library/CoreServices | com.apple.EscrowSecurityAlert | none/C | 102 | 0.3 | 9 | 0 | 0 | 3 | no |  |  |
| FamilyExtensionHost | /System/Library/CoreServices | com.apple.FamilyExtensionHost | SwiftUI+AppKit | 106 | 0.8 | 2 | 4 | 0 | 3 | no |  |  |
| PreviewShellMac | /System/Library/CoreServices | com.apple.PreviewShellMac | SwiftUI+AppKit | 139 | 0.4 | 6 | 1 | 0 | 3 | no |  |  |
| WindowManagerShowDesktopEducation | /System/Library/CoreServices | com.apple.windowmanager.ShowDesktopEducation | SwiftUI+AppKit | 155 | 0.4 | 2 | 0 | 0 | 3 | no |  |  |
| PeopleMessageService | /System/Library/CoreServices | com.apple.PeopleMessageService | none/C | 159 | 3.0 | 9 | 8 | 0 | 3 | no |  |  |
| Image Playground | /System/Applications | com.apple.GenerativePlaygroundApp | none/C | 192 | 8.4 | 0 | 25 | 0 | 3 | yes | Image Sandbox | 2026-12-18 probe: "The application cannot be opened because it has an incorrect executable format" on this image, no window; not written |
| Diagnostics Reporter | /System/Library/CoreServices | com.apple.DiagnosticsReporter | SwiftUI+AppKit | 209 | 1.8 | 4 | 0 | 1 | 3 | no |  |  |
| Language Chooser | /System/Library/CoreServices | com.apple.Language-Chooser | AppKit | 274 | 3.1 | 16 | 0 | 1 | 3 | no |  | no window of its own (12 s probe, 2026-12-18; only the menu bar strip, nothing else shown): nothing to write |
| WiFiAgent | /System/Library/CoreServices | com.apple.wifi.WiFiAgent | AppKit | 300 | 1.1 | 9 | 6 | 1 | 3 | no |  |  |
| Enhanced Logging | /System/Library/CoreServices | com.apple.EnhancedLogging | SwiftUI+AppKit | 367 | 2.9 | 4 | 1 | 1 | 3 | no |  |  |
| MDMMigrationTrampoline | /System/Library/CoreServices | com.apple.MDMMigrationTrampoline | SwiftUI+AppKit | 387 | 0.9 | 4 | 4 | 0 | 3 | no |  |  |
| CoreServicesUIAgent | /System/Library/CoreServices | com.apple.coreservices.uiagent | AppKit | 406 | 4.4 | 9 | 0 | 3 | 3 | no |  |  |
| Apple Diagnostics | /System/Library/CoreServices | com.apple.DiagnosticsModeAssistant | SwiftUI+AppKit | 418 | 3.0 | 5 | 1 | 1 | 3 | no |  |  |
| PreviewShell | /System/Library/CoreServices | com.apple.PreviewShell | none/C | 472 | 1.1 | 11 | 0 | 0 | 3 | no |  |  |
| SystemUIServer | /System/Library/CoreServices | com.apple.systemuiserver | AppKit | 541 | 1.6 | 9 | 0 | 3 | 3 | no |  | exists: apps/topbar (GNUstep) |
| Chess | /System/Applications | com.apple.Chess | AppKit | 584 | 14.0 | 0 | 0 | 3 | 3 | no |  | written (apps/chess, branch feature/chess, not merged to main) |
| ControlStrip | /System/Library/CoreServices | com.apple.controlstrip | AppKit | 612 | 2.7 | 8 | 0 | 5 | 3 | no |  |  |
| Activity Monitor | /System/Applications/Utilities | com.apple.ActivityMonitor | AppKit | 680 | 5.5 | 7 | 0 | 10 | 3 | no |  | written (apps/activitymonitor): CPU table and load panel, compared on the Mac VM |
| Console | /System/Applications/Utilities | com.apple.Console | AppKit | 699 | 3.2 | 2 | 0 | 14 | 3 | no |  | done (apps/console, merged to main) |
| Boot Camp Assistant | /System/Applications/Utilities | com.apple.bootcampassistant | AppKit | 730 | 5.2 | 5 | 0 | 11 | 3 | yes | Boot Pamp Assistant | written (apps/bootcampassistant): Introduction page only (no partitioning) |
| Photo Booth | /System/Applications | com.apple.PhotoBooth | AppKit | 797 | 5.9 | 7 | 2 | 4 | 3 | yes | Photo Pooth | written (apps/photobooth, branch feature/photobooth, not merged to main) |
| Medical Imaging Calibrator | /System/Library/CoreServices | com.apple.MedicalImagingCalibrator | none/C | 814 | 4.4 | 0 | 2 | 0 | 3 | no |  | 2026-12-18: `open` fails on the x86 Mac VM ("incorrect executable format": arm64-only binary); no window seen; not written |
| Clock | /System/Applications | com.apple.clock | AppKit | 897 | 8.3 | 15 | 7 | 0 | 3 | no |  | written (apps/clock, branch feature/clock, not merged to main) |
| Audio MIDI Setup | /System/Applications/Utilities | com.apple.audio.AudioMIDISetup | AppKit | 1182 | 13.2 | 2 | 0 | 14 | 3 | no |  | written (apps/audiomidisetup, branch feature/audiomidisetup, not merged to main) |
| Terminal | /System/Applications/Utilities | com.apple.Terminal | AppKit | 1194 | 7.7 | 2 | 0 | 12 | 3 | no |  | exists: apps/terminal (GNUstep) |
| Disk Utility | /System/Applications/Utilities | com.apple.DiskUtility | AppKit | 1253 | 7.3 | 12 | 0 | 30 | 3 | no |  | written (apps/diskutility, branch feature/diskutility, not merged to main) |
| Pro Display Calibrator | /System/Library/CoreServices | com.apple.displaycalibrator | AppKit | 1331 | 7.5 | 9 | 2 | 1 | 3 | yes | Pear Display Calibrator | done: `apps/prodisplaycalibrator` (496 x 636, the cannot-be-calibrated state: display name, serial, Not supported; tiles dimmed; no Pro Display support) |
| ManagedClient | /System/Library/CoreServices | com.apple.ManagedClient | AppKit | 1635 | 16.9 | 16 | 0 | 0 | 3 | no |  |  |
| Grapher | /System/Applications/Utilities | com.apple.grapher | AppKit | 1846 | 18.6 | 1 | 0 | 22 | 3 | no |  | written (apps/grapher, branch feature/grapher, not merged to main) |
| Passwords | /System/Applications | com.apple.Passwords | SwiftUI+AppKit | 111 | 4.4 | 2 | 19 | 0 | 4 | no |  |  |
| Erase Assistant | /System/Library/CoreServices | com.apple.EraseAssistant | AppKit | 156 | 2.2 | 18 | 1 | 7 | 4 | no |  | done (apps/eraseassistant): measured 2026-12-18: one 260x192 alert at (510,157), "Erase Assistant is not supported on this Mac", buttons Learn More and Quit; menus Erase Assistant, Edit, Window, Help; ours equal in frame and texts (the real state on pearOS: no secure-enclave erase); Learn More address not verified; corner shadow of the borderless window shows a square edge |
| iPhone Mirroring | /System/Applications | com.apple.ScreenContinuity | SwiftUI+AppKit | 170 | 51.2 | 2 | 12 | 0 | 4 | contains iPhone | Phone Mirroring | done: apps/phonemirroring (Pear Cloud Signed Out window, menus; mirroring not written) |
| System Information | /System/Applications/Utilities | com.apple.SystemProfiler | SwiftUI+AppKit | 290 | 2.2 | 15 | 6 | 2 | 4 | no |  | written (apps/systeminformation, branch feature/systeminformation, not merged to main) |
| Phone | /System/Applications | com.apple.mobilephone | none/C | 318 | 3.5 | 19 | 57 | 0 | 4 | no |  |  |
| Games | /System/Applications | com.apple.games | SwiftUI+AppKit | 330 | 10.8 | 9 | 19 | 0 | 4 | yes | Pames |  |
| Messages | /System/Applications | com.apple.MobileSMS | none/C | 356 | 7.6 | 9 | 92 | 0 | 4 | no |  |  |
| Siri | /System/Library/CoreServices | com.apple.Siri | AppKit | 406 | 8.6 | 15 | 50 | 0 | 4 | yes | Piri |  |
| Stocks | /System/Applications | com.apple.stocks | none/C | 459 | 4.8 | 24 | 33 | 0 | 4 | no |  | written (apps/stocks, feature/stocks): welcome page, watchlist panel, news column, no data; original is Mac Catalyst |
| PIPAgent | /System/Library/CoreServices | com.apple.PIPAgent | SwiftUI+AppKit | 561 | 1.3 | 2 | 0 | 0 | 4 | no |  |  |
| Keychain Access | /System/Library/CoreServices/Applications | com.apple.keychainaccess | SwiftUI+AppKit | 648 | 3.8 | 1 | 0 | 17 | 4 | yes | Keyring Access | written (apps/keychainaccess, branch feature/keychainaccess, not merged to main) |
| Print Center | /System/Applications/Utilities | com.apple.printcenter | SwiftUI+AppKit | 691 | 4.3 | 5 | 1 | 0 | 4 | no |  | done: apps/printcenter (No Printers state, menus; printers and jobs not written) |
| WidgetKit Simulator | /System/Library/CoreServices | com.apple.widgetkit.simulator | SwiftUI+AppKit | 726 | 4.1 | 5 | 4 | 2 | 4 | yes | Widget Simulator | 2026-12-18 done: `apps/widgetkitsimulator` ("Choose a Widget" 800 x 500 at (240,82): source list headed Applications, built from the apps' own `.appex` bundles with NSExtensionPointIdentifier com.apple.widgetkit-extension, widget list, Cancel, Open disabled); built and run on the Mac VM; Apple's own widget list stayed empty there, the Open preview window was not measured |
| screencaptureui | /System/Library/CoreServices | com.apple.screencaptureui | SwiftUI+AppKit | 982 | 3.1 | 6 | 1 | 5 | 4 | no |  |  |
| Home | /System/Applications | com.apple.Home | none/C | 1038 | 21.1 | 24 | 63 | 0 | 4 | no |  | written (apps/home, feature/home): signed-out window and menus; HomeKit not available; original is Mac Catalyst |
| Screen Sharing | /System/Applications/Utilities | com.apple.ScreenSharing | SwiftUI+AppKit | 1191 | 5.9 | 11 | 16 | 6 | 4 | no |  | done: apps/screensharing (window, sidebar, toolbar, menus; connections not written) |
| Feedback Assistant | /System/Library/CoreServices/Applications | com.apple.appleseed.FeedbackAssistant | SwiftUI+AppKit | 1417 | 9.6 | 8 | 13 | 40 | 4 | no |  | 2026-12-18 done: `apps/feedbackassistant` (646 x 546 Welcome window, licence sheet with Decline / Accept / Open in New Window, menus; the licence text is Apple's and is read at run time from the system bundle's License.rtf, empty when absent; "Pear Account" wording; Decline quits, as measured; no sign-in, drafts or Seed pages) |
| Tips | /System/Applications | com.apple.helpviewer | SwiftUI+AppKit | 1456 | 6.8 | 8 | 1 | 0 | 4 | no |  | written (apps/tips, feature/tips): window, home page and menus as the original (own texts); original is SwiftUI, id com.apple.helpviewer |
| Calculator | /System/Applications | com.apple.calculator | SwiftUI+AppKit | 1575 | 6.0 | 6 | 3 | 0 | 4 | no |  | Basic mode done: apps/calculator |
| QuickTime Player | /System/Applications | com.apple.QuickTimePlayerX | SwiftUI+AppKit | 1627 | 7.2 | 8 | 6 | 20 | 4 | yes | PickTime Player | written (apps/quicktimeplayer, branch feature/quicktimeplayer, not merged to main) |
| AVB Configuration | /System/Library/CoreServices | com.apple.AVB-Audio-Configuration | AppKit | 2009 | 8.9 | 3 | 0 | 49 | 4 | no |  |  |
| WallpaperAgent | /System/Library/CoreServices | com.apple.wallpaper.agent | AppKit | 2098 | 5.2 | 13 | 3 | 0 | 4 | no |  |  |
| AirPort Utility | /System/Applications/Utilities | com.apple.airport.airportutility | AppKit | 2355 | 42.5 | 3 | 0 | 36 | 4 | yes | PirPort Utility | written (apps/airportutility): main window, no base station support |
| VoiceMemos | /System/Applications | com.apple.VoiceMemos | AppKit | 3104 | 9.3 | 21 | 12 | 0 | 4 | no |  | written (apps/voicememos, feature/voicememos): window and menus as the original; recording untested; original is Mac Catalyst |
| UniversalControl | /System/Library/CoreServices | com.apple.universalcontrol | none/C | 3203 | 7.8 | 15 | 4 | 0 | 4 | no |  |  |
| Calendar | /System/Applications | com.apple.iCal | AppKit | 3687 | 13.6 | 30 | 32 | 35 | 4 | no |  | written (apps/calendar, branch feature/calendar, not merged to main) |
| WindowManager | /System/Library/CoreServices | com.apple.WindowManager | AppKit | 4924 | 10.5 | 15 | 0 | 0 | 4 | no |  | exists: apps/windowmanager-cocoa |
| Dock | /System/Library/CoreServices | com.apple.dock | none/C | 5289 | 18.0 | 30 | 0 | 0 | 4 | no |  | exists: apps/dock-cocoa |
| Podcasts | /System/Applications | com.apple.podcasts | AppKit | 6342 | 106.1 | 33 | 48 | 0 | 4 | no (Apple Podcasts is) |  | written (apps/podcasts, feature/podcasts): window, sidebar, player bar, first-run sheet, menus; directory online |
| FindMy | /System/Applications | com.apple.findmy | AppKit | 6389 | 47.4 | 30 | 34 | 2 | 4 | yes | FindIt |  |
| Safari | /System/Volumes/Preboot/Cryptexes/App/System/Applications | com.apple.Safari | none/C | 67 | 36.3 | 1 | 88 | 28 | 5 | yes | Pafari |  |
| News | /System/Applications | com.apple.news | AppKit | 1020 | 9.5 | 54 | 50 | 1 | 5 | no (Apple News is) |  | written (apps/news, feature/news): first-run page, window shell, menus; all content online |
| FaceTime | /System/Applications | com.apple.FaceTime | AppKit | 1254 | 6.2 | 43 | 63 | 0 | 5 | yes | FakeTime | done: apps/faketime (sign-in dialog, Pear Account wording, menus; sign-in not written) |
| Contacts | /System/Applications | com.apple.AddressBook | SwiftUI+AppKit | 1351 | 13.5 | 21 | 26 | 30 | 5 | no |  |  |
| GameOverlayUI | /System/Library/CoreServices | com.apple.GameOverlayUI | SwiftUI+AppKit | 1354 | 5.0 | 17 | 28 | 0 | 5 | no |  |  |
| Spotlight | /System/Library/CoreServices | com.apple.Spotlight | SwiftUI+AppKit | 1379 | 7.8 | 24 | 26 | 7 | 5 | yes | Potlight | exists: apps/spotlight-cocoa |
| Shortcuts | /System/Applications | com.apple.shortcuts | SwiftUI+AppKit | 1416 | 10.6 | 17 | 51 | 0 | 5 | no |  |  |
| loginwindow | /System/Library/CoreServices | com.apple.loginwindow | AppKit | 1554 | 4.8 | 41 | 4 | 8 | 5 | no |  | exists: apps/loginwindow |
| System Settings | /System/Applications | com.apple.systempreferences | SwiftUI+AppKit | 1631 | 9.1 | 17 | 0 | 1 | 5 | no |  |  |
| Preview | /System/Applications | com.apple.Preview | SwiftUI+AppKit | 3295 | 12.8 | 10 | 3 | 65 | 5 | no |  | window, toolbar, sidebar, menus, open/zoom/rotate/find/print: apps/preview-cocoa/mac (Mac build; BSD build unchanged); saving, markup, forms not written |
| Setup Assistant | /System/Library/CoreServices | com.apple.SetupAssistant | SwiftUI+AppKit | 3544 | 36.4 | 85 | 18 | 73 | 5 | no |  | done as far as measurable (apps/setupassistant, 18 pages: country, languages + customize (preferred languages, input sources, dictation), accessibility, data and privacy, transfer, Pear Account sign in (offline = Apple's server-error text), terms, create account, express set up + customize (location, analytics, screen time, Siri), appearance, update); texts are the original's own from Localizable.loctable / SiriSetup, Apple Account shown as Pear Account; layout of every page except the update page NOT observed (first-run mode cannot be started with a user logged in: autologin returns, user-session launch shows only the update page); writes DidSee* / LastSeen* keys (names from the original's defaults) + AppleLanguages/AppleLocale/AppleInterfaceStyle; account creation only as root via sysadminctl. Measured 2026-12-18: full-screen blurred backdrop (layer -1) and an 800x600 panel at (240,100), page "Update Mac Automatically", buttons "Only Download Automatically" and "Continue"; ours equal in frame and texts, backdrop is paler than the original, artwork is a symbol; the keys written (AutomaticDownload, AutomaticallyInstallMacOSUpdates in com.apple.SoftwareUpdate) are not verified against the original; later pages not written |
| Font Book | /System/Applications | com.apple.FontBook | SwiftUI+AppKit | 3617 | 10.0 | 4 | 2 | 0 | 5 | no |  | written (apps/fontbook, branch feature/fontbook): window, sidebar, grid/sample/list, compared with the original on the Mac VM |
| NotificationCenter | /System/Library/CoreServices | com.apple.notificationcenterui | SwiftUI+AppKit | 3709 | 10.7 | 34 | 23 | 1 | 5 | no |  | exists: apps/notificationcenter-cocoa |
| Reminders | /System/Applications | com.apple.reminders | SwiftUI+AppKit | 6101 | 21.7 | 22 | 7 | 10 | 5 | no |  | written (apps/reminders, branch feature/reminders, not merged to main) |
| App Store | /System/Applications | com.apple.AppStore | SwiftUI+AppKit | 6479 | 17.8 | 25 | 21 | 7 | 5 | yes | Pear Store |  |
| Mail | /System/Applications | com.apple.mail | SwiftUI+AppKit | 6505 | 29.9 | 50 | 43 | 62 | 5 | no |  |  |
| Notes | /System/Applications | com.apple.Notes | SwiftUI+AppKit | 7119 | 30.8 | 31 | 29 | 88 | 5 | no |  | written (apps/notes, branch feature/notes, not merged to main) |
| ControlCenter | /System/Library/CoreServices | com.apple.controlcenter | SwiftUI+AppKit | 8936 | 25.4 | 66 | 19 | 0 | 5 | no |  | exists: apps/controlcenter-cocoa |
| Photos | /System/Applications | com.apple.Photos | SwiftUI+AppKit | 10121 | 43.0 | 53 | 47 | 76 | 5 | no |  | written (apps/photos, branch feature/photos, not merged to main) |
| Journal | /System/Applications | com.apple.journal | AppKit | 10825 | 47.0 | 27 | 13 | 0 | 5 | no |  | done: apps/journal (window, Welcome sheet, timeline, all menus; entries not written) |
| Books | /System/Applications | com.apple.iBooksX | AppKit | 11582 | 119.4 | 29 | 36 | 7 | 5 | no (Apple Books is) |  | written (apps/books, feature/books): window, sidebar, first-run sheet, menus; local library list; Book Store online |
| Finder | /System/Library/CoreServices | com.apple.finder | SwiftUI+AppKit | 12528 | 49.5 | 41 | 8 | 78 | 5 | yes | Pinder | exists: apps/finder-cocoa |
| Weather | /System/Applications | com.apple.weather | AppKit | 12778 | 37.4 | 25 | 13 | 1 | 5 | no |  | written (apps/weather, feature/weather): window and panels as the original, no data (WeatherKit); original is Mac Catalyst |
| TV | /System/Applications | com.apple.TV | AppKit | 20265 | 79.7 | 36 | 23 | 28 | 5 | no (Apple TV is) |  | written (apps/tv, feature/tv): window, sidebar, first-run dialog, ~/Movies list, menus; service online |
| Maps | /System/Applications | com.apple.Maps | AppKit | 24339 | 83.4 | 61 | 54 | 1 | 5 | no |  | written (apps/maps, feature/maps): window, sidebar, first-run page, menus; no map data (online) |
| Freeform | /System/Applications | com.apple.freeform | SwiftUI+AppKit | 28865 | 126.6 | 27 | 12 | 15 | 5 | yes | Peeform |  |
| Music | /System/Applications | com.apple.Music | SwiftUI+AppKit | 36544 | 118.7 | 47 | 11 | 37 | 5 | no (Apple Music is) |  | written (apps/music, feature/music): window, sidebar, player bar, first-run dialog, ~/Music songs list; service online |
| KeyboardAccessAgent | /System/Library/CoreServices | com.apple.KeyboardAccessAgent | none/C | 36 | 0.1 | 2 | 2 | 0 | 1 | no |  |  |
| VoiceOver | /System/Library/CoreServices | com.apple.VoiceOver | none/C | 44 | 1.0 | 2 | 4 | 0 | 2 | check | VoicePear |  |
| Magnifier | /System/Applications/Utilities | com.apple.Magnifier | SwiftUI | 52 | 1.1 | 1 | 5 | 1 | 2 | no |  | done: apps/magnifier (window, sidebar, menus; capture and filters not written) |
| UniversalAccessControl | /System/Library/CoreServices | com.apple.UniversalAccessControl | AppKit | 103 | 0.6 | 5 | 1 | 6 | 2 | no |  |  |
| Dwell Control | /System/Library/CoreServices | com.apple.DwellControl | AppKit | 112 | 0.3 | 4 | 0 | 0 | 2 | no |  | 2026-12-18 12 s probe: the process ends at once, no window (an agent started by Switch Control/Dwell settings); not written |
| Accessibility Reader | /System/Library/CoreServices | com.apple.accessibility.AccessibilityReader | SwiftUI+AppKit | 264 | 1.0 | 6 | 1 | 0 | 3 | no |  | 2026-12-18 12 s probe: menu bar (File > New Window, New Tab) but no window; the trigger (text sent from another app) is not known; not written |
| AccessibilityUIServer | /System/Library/CoreServices | com.apple.AccessibilityUIServer | SwiftUI+AppKit | 122 | 1.6 | 7 | 109 | 0 | 5 | no |  |  |
| VoiceOver Utility | /System/Applications/Utilities | com.apple.VoiceOverUtility | SwiftUI+AppKit | 1532 | 12.8 | 22 | 1 | 37 | 5 | check | VoicePear Utility | 2026-12-18 12 s probe on the Mac VM: process starts, no window, no menu bar (the window needs VoiceOver turned on); not written |
| AppleMobileDeviceHelper | /Library/Apple/System/Library/PrivateFrameworks/MobileDevice.framework/Versions/A | com.apple.SyncServices.AppleMobileDeviceHelper | none/C | 124 | 0.3 | 2 | 0 | 0 | 1 | contains Apple | PearMobileDeviceHelper |  |
| Cocoa-AppleScript Applet | /Library/Application Support/Script Editor/Templates | com.apple.ScriptEditor.id.cocoa-applet-template | AppKit | 12 | 0.4 | 0 | 0 | 1 | 1 | no |  | no window (60 s probe, activated, 2026-12-18): nothing to write |
| Droplet with Settable Properties | /Library/Application Support/Script Editor/Templates/Droplets | com.apple.ScriptEditor.id.droplet-with-settable-properties-template | none/C | 0 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| Recursive File Processing Droplet | /Library/Application Support/Script Editor/Templates/Droplets | com.apple.ScriptEditor.id.file-processing-droplet-template | none/C | 0 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| Recursive Image File Processing Droplet | /Library/Application Support/Script Editor/Templates/Droplets | com.apple.ScriptEditor.id.image-file-processing-droplet-template | none/C | 0 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| AirScanLegacyDiscovery | /Library/Image Capture/Support/LegacyDeviceDiscoveryHelpers | com.apple.print.AirScanLegacyDiscovery | none/C | 26 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| ClassroomStudentMenuExtra | /System/Library/Classroom | com.apple.ClassroomStudentMenuExtra | AppKit | 50 | 0.1 | 1 | 0 | 0 | 1 | no |  |  |
| liquiddetectiond | /System/Library/CoreServices |  | none/C | 0 | 0.1 | 0 | 0 | 0 | 1 | no |  | path found, no Info.plist read (stub or bundle not readable): numbers are 0 |
| FileSystemUIAgent | /System/Library/CoreServices/KernelEventAgent.bundle/Contents/Resources | com.apple.FileSystemUIAgent | none/C | 43 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| MCXDiskAuthorization | /System/Library/CoreServices/ManagedClient.app/Contents/Resources | com.apple.mcx.MCXDiskAuthorization | AppKit | 30 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| Remote Desktop Message | /System/Library/CoreServices/RemoteManagement | com.apple.RemoteDesktopMessageAgent | AppKit | 59 | 1.8 | 1 | 0 | 1 | 1 | no |  |  |
| LockScreen | /System/Library/CoreServices/RemoteManagement/AppleVNCServer.bundle/Contents/Support | com.apple.LockScreen | AppKit | 73 | 1.8 | 1 | 1 | 1 | 1 | no |  |  |
| SSDragHelper | /System/Library/CoreServices/RemoteManagement/AppleVNCServer.bundle/Contents/Support | com.apple.VNCDragHelper | AppKit | 101 | 1.7 | 1 | 0 | 0 | 1 | no |  |  |
| Share Screen Request | /System/Library/CoreServices/RemoteManagement/AppleVNCServer.bundle/Contents/Support | com.apple.VNCGuestRequest | AppKit | 36 | 1.7 | 1 | 0 | 1 | 1 | no |  | no window (60 s probe, activated, 2026-12-18): nothing to write |
| SSAssistanceCursor | /System/Library/CoreServices/RemoteManagement/ScreensharingAgent.bundle/Contents/Support |  | none/C | 0 | 0.0 | 0 | 0 | 0 | 1 | no |  | path found by the scan; the probe row was damaged by parallel output, numbers not measured (0) |
| mbproximityhelper | /System/Library/CoreServices/Setup Assistant.app/Contents/Resources | com.apple.mbproximityhelper | AppKit | 98 | 0.6 | 2 | 0 | 0 | 1 | no |  |  |
| SoftwareUpdateLauncher | /System/Library/CoreServices/Software Update.app/Contents/Resources | com.apple.SoftwareUpdateLauncher | AppKit | 35 | 0.0 | 0 | 0 | 1 | 1 | no |  | no window (60 s probe, activated, 2026-12-18; no process stays): nothing to write |
| TMHelperAgent | /System/Library/CoreServices/TimeMachine | com.apple.timemachine.HelperAgent | AppKit | 69 | 0.1 | 2 | 0 | 1 | 1 | no |  |  |
| check_afp | /System/Library/Filesystems/AppleShare | com.apple.check-afp | none/C | 0 | 0.1 | 0 | 0 | 0 | 1 | no |  |  |
| webdav_cert_ui | /System/Library/Filesystems/webdav.fs/Contents/Resources | com.apple.WebDAVFS.webdav-cert-ui | AppKit | 37 | 0.1 | 0 | 0 | 1 | 1 | no |  |  |
| AddressBookSync | /System/Library/Frameworks/AddressBook.framework/Helpers | com.apple.AddressBook.sync | AppKit | 135 | 0.1 | 2 | 0 | 0 | 1 | no |  |  |
| ABAssistantService | /System/Library/Frameworks/AddressBook.framework/Versions/A/Helpers | com.apple.ABAssistantService | none/C | 48 | 0.1 | 0 | 0 | 0 | 1 | no |  |  |
| AddressBookManager | /System/Library/Frameworks/AddressBook.framework/Versions/A/Helpers | com.apple.AddressBook.abd | AppKit | 47 | 0.0 | 2 | 0 | 0 | 1 | no |  |  |
| AddressBookSourceSync | /System/Library/Frameworks/AddressBook.framework/Versions/A/Helpers | com.apple.AddressBookSourceSync | AppKit | 79 | 0.1 | 2 | 0 | 0 | 1 | no |  |  |
| ContinuityCaptureOnboardingUI | /System/Library/Frameworks/CoreMediaIO.framework/Versions/A/Resources | com.apple.ContinuityCaptureOnboardingUI | none/C | 54 | 0.1 | 2 | 0 | 0 | 1 | no |  |  |
| LinkedNotesUIService | /System/Library/Frameworks/PaperKit.framework/Contents | com.apple.LinkedNotesUIService | AppKit | 117 | 0.1 | 2 | 0 | 1 | 1 | no |  |  |
| SyncServer | /System/Library/Frameworks/SyncServices.framework/Versions/A/Resources | com.apple.syncserver | AppKit | 52 | 0.3 | 0 | 0 | 0 | 1 | no |  |  |
| Wish | /System/Library/Frameworks/Tk.framework/Versions/8.5/Resources | com.tcltk.wish | none/C | 35 | 0.2 | 0 | 0 | 0 | 1 | no (Tcl/Tk) |  | 2026-12-18 upstream Tk, not ours: Tk 8.5.9 shell, windows "Wish" 200 x 232 and "Console" 501 x 372, Tk.framework ships license.terms (Tcl/Tk licence); no wrapper written |
| Build Web Page | /System/Library/Image Capture/Automatic Tasks | com.apple.BuildWebPage | AppKit | 46 | 0.1 | 0 | 0 | 1 | 1 | no |  | 2026-12-18 60 s probe, activated: still 0 windows |
| MakePDF | /System/Library/Image Capture/Automatic Tasks | com.apple.MakePDF | AppKit | 62 | 0.2 | 0 | 0 | 1 | 1 | no |  | 2026-12-18 60 s probe, activated: still 0 windows |
| 50onPaletteServer | /System/Library/Input Methods | com.apple.50onPaletteIM | AppKit | 54 | 0.1 | 0 | 0 | 1 | 1 | no |  |  |
| EmojiFunctionRowIM | /System/Library/Input Methods | com.apple.EmojiFunctionRowItem-Container | AppKit | 50 | 0.1 | 2 | 0 | 1 | 1 | no |  |  |
| JapaneseIM-KanaTyping | /System/Library/Input Methods | com.apple.JapaneseIM.KanaTyping | AppKit | 34 | 0.3 | 0 | 0 | 1 | 1 | no |  | no window (60 s probe, 2026-12-18; the process runs): nothing to write |
| JapaneseIM-RomajiTyping | /System/Library/Input Methods | com.apple.JapaneseIM.RomajiTyping | AppKit | 34 | 0.3 | 0 | 0 | 1 | 1 | no |  | no window (60 s probe, 2026-12-18; the process runs): nothing to write |
| PressAndHold | /System/Library/Input Methods | com.apple.PAH-Container | AppKit | 34 | 0.2 | 0 | 0 | 1 | 1 | no |  |  |
| TamilIM | /System/Library/Input Methods | com.apple.inputmethod.Tamil | AppKit | 41 | 0.1 | 0 | 0 | 0 | 1 | no |  |  |
| TransliterationIM | /System/Library/Input Methods | com.apple.TransliterationIM-Container | AppKit | 34 | 0.2 | 0 | 0 | 1 | 1 | no |  |  |
| HanjaTool | /System/Library/Input Methods/KoreanIM.app/Contents/PlugIns/KIM_Extension.appex/Contents/Resources | com.apple.inputmethod.Korean.HanjaTool | AppKit | 41 | 1.2 | 0 | 0 | 1 | 1 | no |  |  |
| MirrorDisplays | /System/Library/PreferencePanes/Displays.prefPane/Contents/Resources | com.apple.preference.displays.MirrorDisplays | AppKit | 49 | 0.1 | 2 | 0 | 1 | 1 | no |  |  |
| iCloudUserNotificationsd | /System/Library/PrivateFrameworks/AOSAccounts.framework/Versions/A/Resources | com.apple.iCloudUserNotificationsd | none/C | 59 | 0.5 | 1 | 0 | 1 | 1 | yes | Pear Cloud User Notificationsd |  |
| AOSAlertManager | /System/Library/PrivateFrameworks/AOSKit.framework/Versions/A/Helpers | com.apple.AOSAlertManager | AppKit | 59 | 0.1 | 2 | 0 | 1 | 1 | no |  |  |
| AOSHeartbeat | /System/Library/PrivateFrameworks/AOSKit.framework/Versions/A/Helpers | com.apple.AOSHeartbeat | AppKit | 41 | 0.1 | 1 | 0 | 1 | 1 | no |  |  |
| AOSPushRelay | /System/Library/PrivateFrameworks/AOSKit.framework/Versions/A/Helpers | com.apple.AOSPushRelay | AppKit | 51 | 0.1 | 3 | 0 | 1 | 1 | no |  |  |
| Calibration Assistant | /System/Library/PrivateFrameworks/AmbientDisplay.framework/Versions/A/Resources | com.apple.Calibration-Assistant | AppKit | 74 | 0.5 | 1 | 0 | 1 | 1 | no |  |  |
| KerberosMenuExtra | /System/Library/PrivateFrameworks/AppSSOKerberos.framework/Support | com.apple.KerberosMenuExtra | AppKit | 61 | 0.1 | 2 | 2 | 1 | 1 | no |  |  |
| AutomationModeUI | /System/Library/PrivateFrameworks/AutomationMode.framework | com.apple.dt.AutomationModeUI | AppKit | 114 | 0.1 | 2 | 0 | 0 | 1 | no |  |  |
| eaptlstrust | /System/Library/PrivateFrameworks/EAP8021X.framework/Support | com.apple.eap8021x.eaptlstrust | AppKit | 38 | 0.1 | 1 | 0 | 1 | 1 | no |  |  |
| nbagent | /System/Library/PrivateFrameworks/Noticeboard.framework/Versions/A/Resources | com.apple.nbagent | AppKit | 67 | 0.1 | 2 | 0 | 1 | 1 | no |  |  |
| AquaAppearanceHelper | /System/Library/PrivateFrameworks/SkyLight.framework/Versions/A/Resources | com.apple.AquaAppearanceHelper | AppKit | 49 | 0.0 | 1 | 0 | 0 | 1 | no |  |  |
| sociallayerd | /System/Library/PrivateFrameworks/SocialLayer.framework | com.apple.sociallayerd | none/C | 44 | 0.1 | 2 | 0 | 0 | 1 | no |  |  |
| SpeechRecognitionServer | /System/Library/PrivateFrameworks/SpeechObjects.framework/Versions/A | com.apple.speech.SpeechRecognitionServer | AppKit | 51 | 0.1 | 2 | 0 | 1 | 1 | no |  |  |
| STMUIHelper | /System/Library/PrivateFrameworks/StorageManagement.framework/Versions/A/Resources | com.apple.STMFramework.UIHelper | AppKit | 37 | 0.0 | 1 | 1 | 0 | 1 | no |  |  |
| DFRHUD | /System/Library/PrivateFrameworks/UniversalAccess.framework/Versions/A/Resources | com.apple.accessibility.DFRHUD | AppKit | 136 | 0.1 | 3 | 0 | 1 | 1 | no |  |  |
| UASharedPasteboardProgressUI | /System/Library/PrivateFrameworks/UserActivity.framework/Agents | com.apple.coreservices.UASharedPasteboardProgressUI | AppKit | 58 | 0.1 | 1 | 0 | 1 | 1 | no |  |  |
| iCloud Drive | /System/Library/PrivateFrameworks/iCloudDriveCore.framework/Versions/A/Resources | com.apple.bird | none/C | 22 | 0.5 | 1 | 0 | 0 | 1 | yes | Pear Cloud Drive |  |
| ChineseTextConverterService | /System/Library/Services | com.apple.ChineseTextConverterService | AppKit | 36 | 0.7 | 0 | 0 | 0 | 1 | no |  |  |
| Summary Service | /System/Library/Services | com.apple.SummaryService | AppKit | 44 | 1.4 | 0 | 0 | 1 | 1 | no |  |  |
| AppleMobileDeviceHelper | /System/Library/Templates/Data/Library/Apple/System/Library/PrivateFrameworks/MobileDevice.framework/Versions/A | com.apple.SyncServices.AppleMobileDeviceHelper | none/C | 124 | 0.3 | 2 | 0 | 0 | 1 | contains Apple | PearMobileDeviceHelper |  |
| Cocoa-AppleScript Applet | /System/Library/Templates/Data/Library/Application Support/Script Editor/Templates | com.apple.ScriptEditor.id.cocoa-applet-template | AppKit | 12 | 0.4 | 0 | 0 | 1 | 1 | no |  | no window (60 s probe, activated, 2026-12-18): nothing to write |
| Droplet with Settable Properties | /System/Library/Templates/Data/Library/Application Support/Script Editor/Templates/Droplets | com.apple.ScriptEditor.id.droplet-with-settable-properties-template | none/C | 0 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| Recursive File Processing Droplet | /System/Library/Templates/Data/Library/Application Support/Script Editor/Templates/Droplets | com.apple.ScriptEditor.id.file-processing-droplet-template | none/C | 0 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| Recursive Image File Processing Droplet | /System/Library/Templates/Data/Library/Application Support/Script Editor/Templates/Droplets | com.apple.ScriptEditor.id.image-file-processing-droplet-template | none/C | 0 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| AirScanLegacyDiscovery | /System/Library/Templates/Data/Library/Image Capture/Support/LegacyDeviceDiscoveryHelpers | com.apple.print.AirScanLegacyDiscovery | none/C | 26 | 0.0 | 0 | 0 | 0 | 1 | no |  |  |
| MiniTerm | /usr/libexec | com.apple.pppminiterm | none/C | 0 | 0.1 | 0 | 0 | 1 | 1 | no |  |  |
| XProtect | /Library/Apple/System/Library/CoreServices | com.apple.XProtectFramework.XProtect | none/C | 192 | 24.8 | 0 | 0 | 0 | 2 | no |  |  |
| AppleMobileSync | /Library/Apple/System/Library/PrivateFrameworks/MobileDevice.framework/Versions/A | com.apple.SyncServices.AppleMobileSync | AppKit | 198 | 0.2 | 2 | 0 | 0 | 2 | contains Apple | PearMobileSync |  |
| MobileDeviceUpdater | /Library/Apple/System/Library/PrivateFrameworks/MobileDevice.framework/Versions/A/Resources | com.apple.MobileDeviceUpdater | AppKit | 80 | 1.2 | 3 | 0 | 2 | 2 | no |  |  |
| FontRegistryUIAgent | /System/Library/Frameworks/ApplicationServices.framework/Versions/A/Frameworks/ATS.framework/Versions/A/Support | com.apple.FontRegistryUIAgent | AppKit | 96 | 0.2 | 0 | 0 | 2 | 2 | no |  |  |
| System Speech | /System/Library/Frameworks/ApplicationServices.framework/Versions/A/Frameworks/SpeechSynthesis.framework/Versions/A | com.apple.speech.synthesis.SpeechSynthesisServer | AppKit | 82 | 0.1 | 4 | 0 | 0 | 2 | no |  |  |
| CinematicFramingOnboardingUI | /System/Library/Frameworks/CoreMediaIO.framework/Versions/A/Resources | com.apple.CMViewSrvc | none/C | 55 | 0.1 | 3 | 1 | 3 | 2 | no |  |  |
| ctkbind | /System/Library/Frameworks/CryptoTokenKit.framework | com.apple.ctkbind | AppKit | 147 | 0.6 | 3 | 0 | 2 | 2 | no |  |  |
| qlmanage | /System/Library/Frameworks/QuickLook.framework/Versions/A/Resources | com.apple.quicklook.qlmanage | AppKit | 203 | 0.5 | 1 | 0 | 2 | 2 | no |  |  |
| quicklookd | /System/Library/Frameworks/QuickLook.framework/Versions/A/Resources | com.apple.QuickLookDaemon | AppKit | 121 | 0.4 | 4 | 0 | 1 | 2 | no |  |  |
| Quick Look Simulator | /System/Library/Frameworks/QuickLookUI.framework/Versions/A/Resources | com.apple.quicklook.QuickLookSimulator | AppKit | 50 | 0.1 | 0 | 0 | 4 | 2 | no |  | 2026-12-18 done: `apps/quicklooksimulator` (no window at launch as measured; File > Open shows a QLPreviewView window; window size and toolbar not measured; Apple's own showed no window for `open -a ... file.txt`) |
| QuickLookUIHelper | /System/Library/Frameworks/QuickLookUI.framework/Versions/A/Resources | com.apple.quicklook.ui.helper | AppKit | 187 | 0.2 | 1 | 6 | 1 | 2 | no |  |  |
| AirScanScanner | /System/Library/Image Capture/Devices | com.apple.AirScanScanner | AppKit | 233 | 1.4 | 1 | 0 | 0 | 2 | no |  |  |
| AinuIM | /System/Library/Input Methods | com.apple.inputmethod.Ainu | AppKit | 156 | 0.2 | 0 | 0 | 0 | 2 | no |  |  |
| KoreanIM | /System/Library/Input Methods | com.apple.KIM-Container | AppKit | 34 | 1.5 | 0 | 0 | 3 | 2 | no |  |  |
| PluginIM | /System/Library/Input Methods | com.apple.inputmethod.PluginIM | AppKit | 58 | 0.1 | 0 | 0 | 2 | 2 | no |  |  |
| SCIM | /System/Library/Input Methods | com.apple.SCIM-Container | AppKit | 35 | 0.7 | 0 | 0 | 2 | 2 | no |  |  |
| TCIM | /System/Library/Input Methods | com.apple.TCIM-Container | AppKit | 35 | 0.7 | 0 | 0 | 2 | 2 | no |  |  |
| TYIM | /System/Library/Input Methods | com.apple.TYIM-Container | AppKit | 35 | 0.7 | 0 | 0 | 2 | 2 | no |  |  |
| TrackpadIM | /System/Library/Input Methods | com.apple.TrackpadIM-Container | AppKit | 34 | 0.4 | 0 | 0 | 2 | 2 | no |  |  |
| VietnameseIM | /System/Library/Input Methods | com.apple.VIM-Container | AppKit | 34 | 0.5 | 0 | 0 | 3 | 2 | no |  |  |
| Panel Editor | /System/Library/Input Methods/Assistive Control.app/Contents/Resources | com.apple.AssistiveControl.editor | AppKit | 400 | 2.1 | 3 | 0 | 6 | 2 | no |  | 2026-12-18 60 s probe: window 1100 x 699 on a Switch Control panel collection document (table of custom panels, layout area); done: apps/paneleditor (default collection, panel list, graph paper, inspector, menus; opening/saving .ascconfig not written) |
| AccessibilityVisualsAgent | /System/Library/PrivateFrameworks/AccessibilitySupport.framework/Versions/A/Resources | com.apple.AccessibilityVisualsAgent | AppKit | 136 | 0.2 | 1 | 0 | 2 | 2 | no |  |  |
| AppSSOAgent | /System/Library/PrivateFrameworks/AppSSO.framework/Support | com.apple.AppSSOAgent | AppKit | 51 | 1.1 | 5 | 0 | 1 | 2 | no |  |  |
| AMSEngagementViewService | /System/Library/PrivateFrameworks/AppleMediaServicesUI.framework/Versions/A/Resources | com.apple.AMSEngagementViewService | AppKit | 139 | 0.2 | 4 | 0 | 1 | 2 | no |  |  |
| AskPermissionUI | /System/Library/PrivateFrameworks/AskPermission.framework/Versions/A/Resources | com.apple.AskPermissionUI | AppKit | 176 | 0.2 | 6 | 0 | 1 | 2 | no |  |  |
| BackgroundTaskManagementAgent | /System/Library/PrivateFrameworks/BackgroundTaskManagement.framework/Support | com.apple.backgroundtaskmanagement.agent | AppKit | 219 | 0.2 | 3 | 0 | 0 | 2 | no |  |  |
| storeuid | /System/Library/PrivateFrameworks/CommerceKit.framework/Versions/A/Resources | com.apple.storeuid | AppKit | 153 | 0.2 | 5 | 0 | 2 | 2 | no |  |  |
| CIMFindInputCodeTool | /System/Library/PrivateFrameworks/CoreChineseEngine.framework/Versions/A/SharedSupport | com.apple.CCE.CIMFindInputCode | AppKit | 80 | 0.2 | 1 | 0 | 3 | 2 | no |  |  |
| FollowUpUI | /System/Library/PrivateFrameworks/CoreFollowUp.framework/Versions/A/Resources | com.apple.FollowUpUI | AppKit | 59 | 0.5 | 2 | 0 | 4 | 2 | no |  |  |
| DiskImages UI Agent | /System/Library/PrivateFrameworks/DiskImages.framework/Versions/A/Resources | com.apple.frameworks.diskimages.diuiagent | AppKit | 94 | 0.1 | 1 | 0 | 4 | 2 | no |  |  |
| ParentalControls | /System/Library/PrivateFrameworks/FamilyControls.framework/Versions/A/Resources | com.apple.familycontrols.useragent | AppKit | 107 | 1.3 | 5 | 0 | 4 | 2 | no |  |  |
| FeedbackRemoteView | /System/Library/PrivateFrameworks/FeedbackService.framework/Versions/A/Support | com.apple.FeedbackRemoteView | AppKit | 83 | 0.1 | 2 | 1 | 4 | 2 | no |  |  |
| FindMyMacMessenger | /System/Library/PrivateFrameworks/FindMyMac.framework/Versions/A/Resources | com.apple.FindMyMacMessenger | AppKit | 60 | 0.2 | 2 | 0 | 2 | 2 | yes | FindIt Messenger |  |
| IDSRemoteURLConnectionAgent | /System/Library/PrivateFrameworks/IDSFoundation.framework | com.apple.idsfoundation.IDSRemoteURLConnectionAgent | none/C | 72 | 0.1 | 5 | 0 | 0 | 2 | no |  |  |
| privatecloudcomputed | /System/Library/PrivateFrameworks/PrivateCloudCompute.framework | com.apple.privatecloudcomputed | none/C | 55 | 0.0 | 7 | 0 | 0 | 2 | no |  |  |
| ScreenReaderUIServer | /System/Library/PrivateFrameworks/ScreenReader.framework/Versions/A/Resources | com.apple.ScreenReaderUIServer | AppKit | 69 | 0.8 | 7 | 0 | 7 | 2 | no |  |  |
| SpeechDataInstallerd | /System/Library/PrivateFrameworks/SpeechObjects.framework/Versions/A | com.apple.speech.SpeechDataInstallerd | AppKit | 115 | 1.5 | 5 | 0 | 1 | 2 | no |  |  |
| universalAccessAuthWarn | /System/Library/PrivateFrameworks/UniversalAccess.framework/Versions/A/Resources | com.apple.accessibility.universalAccessAuthWarn | AppKit | 66 | 1.5 | 4 | 0 | 2 | 2 | no |  |  |
| XProtect | /System/Library/Templates/Data/Library/Apple/System/Library/CoreServices | com.apple.XProtectFramework.XProtect | none/C | 176 | 23.0 | 0 | 0 | 0 | 2 | no |  |  |
| AppleMobileSync | /System/Library/Templates/Data/Library/Apple/System/Library/PrivateFrameworks/MobileDevice.framework/Versions/A | com.apple.SyncServices.AppleMobileSync | AppKit | 198 | 0.2 | 2 | 0 | 0 | 2 | contains Apple | PearMobileSync |  |
| MobileDeviceUpdater | /System/Library/Templates/Data/Library/Apple/System/Library/PrivateFrameworks/MobileDevice.framework/Versions/A/Resources | com.apple.MobileDeviceUpdater | AppKit | 80 | 1.2 | 3 | 0 | 2 | 2 | no |  |  |
| XProtect | /private/var/db/SystemPolicyConfiguration | com.apple.XProtectFramework.XProtect | none/C | 192 | 24.8 | 0 | 0 | 0 | 2 | no |  |  |
| MRT | /Library/Apple/System/Library/CoreServices | com.apple.MRT | AppKit | 1673 | 5.4 | 2 | 0 | 0 | 3 | no |  |  |
| Display Calibrator | /System/Library/ColorSync/Calibrators | com.apple.ColorSyncCalibrator | AppKit | 100 | 1.3 | 0 | 0 | 12 | 3 | no |  |  |
| ARDAgent | /System/Library/CoreServices/RemoteManagement | com.apple.RemoteDesktopAgent | AppKit | 1035 | 6.5 | 6 | 0 | 3 | 3 | no |  |  |
| SSMenuAgent | /System/Library/CoreServices/RemoteManagement | com.apple.SSMenuAgent | AppKit | 247 | 2.4 | 2 | 8 | 1 | 3 | no |  |  |
| Assistive Control | /System/Library/Input Methods | com.apple.inputmethod.AssistiveControl | AppKit | 847 | 3.1 | 10 | 0 | 8 | 3 | no |  |  |
| CharacterPalette | /System/Library/Input Methods | com.apple.CharacterPaletteIM | AppKit | 360 | 5.4 | 4 | 14 | 15 | 3 | no |  |  |
| Live Captions | /System/Library/PrivateFrameworks/AccessibilitySharedSupport.framework/Versions/A/Resources | com.apple.accessibility.LiveTranscriptionAgent | SwiftUI+AppKit | 440 | 0.5 | 5 | 0 | 1 | 3 | no |  | 2026-12-18 12 s probe: no process stays, no window (agent of the Live Captions switch); not written |
| LiveSpeech | /System/Library/PrivateFrameworks/AccessibilitySharedSupport.framework/Versions/A/Resources | com.apple.accessibility.LiveSpeech | SwiftUI+AppKit | 299 | 0.3 | 4 | 0 | 1 | 3 | no |  | 2026-12-18 12 s probe: no process stays, no window (agent of the Live Speech switch); not written |
| AutoFillPanelService | /System/Library/PrivateFrameworks/AutoFillUI.framework/Contents | com.apple.AutoFillPanelService | AppKit | 61 | 1.4 | 4 | 8 | 1 | 3 | no |  |  |
| imagent | /System/Library/PrivateFrameworks/IMCore.framework | com.apple.imagent | none/C | 704 | 0.6 | 14 | 0 | 0 | 3 | no |  |  |
| IMAutomaticHistoryDeletionAgent | /System/Library/PrivateFrameworks/IMDPersistence.framework | com.apple.IMAutomaticHistoryDeletionAgent | none/C | 48 | 0.0 | 9 | 0 | 0 | 3 | no |  |  |
| IMTransferAgent | /System/Library/PrivateFrameworks/IMTransferServices.framework | com.apple.imtransferservices.IMTransferAgent | none/C | 66 | 0.1 | 14 | 0 | 0 | 3 | no |  |  |
| VoiceOver Quickstart | /System/Library/PrivateFrameworks/ScreenReader.framework/Versions/A/Resources | com.apple.VoiceOverQuickstart | AppKit | 36 | 24.5 | 1 | 0 | 27 | 3 | check | VoicePear Quickstart | done: `apps/voiceoverquickstart` (900 x 612 window, the turn-on dialog, all 11 pages of "Learn VoiceOver essentials" with texts, key tiles, step boxes, grid, slider, summary; measured 2026-12-18: "Continue without VoiceOver" is AXPress on the sheet button, the next/previous chevrons turn pages without VoiceOver, home menu Icon and Text / Icon Only grows the title bar by 14). Not written: the practice (needs a running VoiceOver), later collections (only 2 pages seen), hidden steps of page 10 |
| SoftwareUpdateNotificationManager | /System/Library/PrivateFrameworks/SoftwareUpdate.framework/Versions/A/Resources | com.apple.SoftwareUpdateNotificationManager | AppKit | 329 | 2.2 | 10 | 0 | 1 | 3 | no |  |  |
| Accessibility Tutorial | /System/Library/PrivateFrameworks/UniversalAccess.framework/Versions/A/Resources | com.apple.AccessibilityOnboarding | SwiftUI+AppKit | 93 | 1.8 | 4 | 0 | 0 | 3 | no |  | done: apps/accessibilitytutorial (home page, menus; lessons not written) |
| PasswordManagerBrowserExtensionHelper | /System/Volumes/Preboot/Cryptexes/App/System/Library/CoreServices | com.apple.PasswordManagerBrowserExtensionHelper | AppKit | 201 | 0.9 | 3 | 14 | 2 | 3 | no |  |  |
| PasswordsMenuBarExtra | /System/Applications/Passwords.app/Contents/Library/LoginItems | com.apple.Passwords.MenuBarExtra | SwiftUI | 72 | 1.9 | 2 | 16 | 0 | 4 | no |  |  |
| WeatherMenu | /System/Applications/Weather.app/Contents/Library/LoginItems | com.apple.weather.menu | SwiftUI | 730 | 1.0 | 9 | 5 | 0 | 4 | no |  |  |
| Shared Screen Viewer | /System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Support | com.apple.ARDForcedViewer | AppKit | 2164 | 3.4 | 17 | 0 | 3 | 4 | no |  |  |
| SSInvitationAgent | /System/Library/CoreServices/RemoteManagement/ScreensharingAgent.bundle/Contents/Support | com.apple.ssinvitationagent | AppKit | 655 | 2.6 | 19 | 15 | 9 | 4 | no |  |  |
| AXVisualSupportAgent | /System/Library/PrivateFrameworks/UniversalAccess.framework/Versions/A/Resources | com.apple.accessibility.AXVisualSupportAgent | SwiftUI+AppKit | 993 | 2.9 | 14 | 0 | 2 | 4 | no |  |  |
| Web App | /System/Volumes/Preboot/Cryptexes/App/System/Library/CoreServices | com.apple.Safari.WebApp | AppKit | 68 | 0.6 | 1 | 89 | 2 | 4 | no |  |  |
| VoiceOverUtilityCacheBuilder | /System/Applications/Utilities/VoiceOver Utility.app/Contents/OtherBinaries | com.apple.VoiceOverUtilityCacheBuilder | SwiftUI+AppKit | 1527 | 1.3 | 20 | 0 | 0 | 5 | check | VoicePear Utility Cache Builder |  |
| DictationIM | /System/Library/Input Methods | com.apple.inputmethod.ironwood | SwiftUI+AppKit | 1428 | 5.5 | 19 | 0 | 6 | 5 | no |  |  |
| identityservicesd | /System/Library/PrivateFrameworks/IDS.framework | com.apple.identityservicesd | none/C | 12634 | 15.1 | 30 | 0 | 0 | 5 | no |  |  |
| Conflict Resolver | /System/Library/PrivateFrameworks/SyncServicesUI.framework/Versions/A/Resources | com.apple.syncservices.ConflictResolver | AppKit | 137 | 1.2 | 1 | 0 | 80 | 5 | no |  |  |
| syncuid | /System/Library/PrivateFrameworks/SyncServicesUI.framework/Versions/A/Resources | com.apple.syncservices.syncuid | AppKit | 224 | 5.3 | 1 | 0 | 360 | 5 | no |  |  |

## Status of the rows added 2026-12-17 (probe on the Mac VM, vGPU, 2026-12-17; 10 s after `open`, menus and windows through System Events)
Scope: only what ships with macOS (App Store apps, Xcode and Command Line Tools are out).

| app | state |
|---|---|
| Display Calibrator | done: `apps/displaycalibrator` (Introduction pane; Continue disabled, later panes not written) |
| Calibration Assistant | done: `apps/calibrationassistant` (controls move, nothing applied to the display) |
| Summary Service | done: `apps/summaryservice` (real extractive summary, Summarize service) |
| KoreanIM, SCIM, TCIM, TYIM, VietnameseIM, PressAndHold, TrackpadIM, TransliterationIM, EmojiFunctionRowIM | done: `apps/inputmethods` (containers: empty 480 x 392 window, menus) |
| Wish | not written: Tcl/Tk's own program (Tk, not ours); opens windows "Wish" 200 x 232 and "Console" 501 x 372 |
| Quick Look Simulator, Accessibility Tutorial, Panel Editor, Build Web Page, MakePDF, Share Screen Request, JapaneseIM-KanaTyping, JapaneseIM-RomajiTyping, SoftwareUpdateLauncher, Cocoa-AppleScript Applet | not written: the process stays with a menu bar (Cocoa-AppleScript Applet and SoftwareUpdateLauncher: none) and no window 10 s after launch; a trigger (a file, a document, a service call) is not known |
| DictationIM, FileSystemUIAgent, MCXDiskAuthorization, Remote Desktop Message, Shared Screen Viewer, Web App | no UI: nothing to write; no process after `open` (agents or helpers started by their daemon); a launcher stub only if a pearOS component needs the bundle to exist (not checked in `launchservicesd`) |
Per-app documents for the four finished items are not written yet (the documents tool refused the files); the READMEs in each `apps/<name>` directory hold what was measured and what is missing.

## Floating sidebars (2026-12-17, apps branch feature/sidebars)

macOS 26 shows a sidebar as a floating inset glass panel (margin, rounded corners, shadow, the wallpaper shows through). AppKit draws it itself when an app uses the standard API: `NSWindowStyleMaskFullSizeContentView` (and a toolbar or a transparent title bar), an `NSSplitViewController` whose first `NSSplitViewItem` is `+sidebarWithViewController:`, and, as the item's view, a scroll view with a source-list `NSTableView` / `NSOutlineView` (`NSTableViewStyleSourceList`) or any plain `NSView`. An app that wraps the list in its own `NSVisualEffectView`, draws its own rounded panel or uses a plain `NSSplitView` gets the old flat edge-to-edge bar (or its own copy of the panel). Our binaries are linked with SDK 26.5, so no link flag is missing: it was always the app's own view tree.

What changed (every app builds on the Mac VM and was run there with the vGPU, `macvm-gpu-boot`; pictures `~/.pear/pics/apps/<app>-sidebar.png` and `-full.png`, rows in INDEX.md):

| Group | Apps | Change |
|---|---|---|
| flat bar, NSSplitView + NSVisualEffectView | Font Book, Image Capture, Notes, Reminders, Calendar, Photos | `NSSplitViewController` with a sidebar item; the scroll view / container is the item's view; Notes has three items (sidebar, list, editor); Calendar's sidebar starts collapsed as before; Image Capture needs the unified (empty) toolbar so the panel runs up to the top |
| hand-drawn panel and rows (one shared template) | Books, Music, News, Podcasts, TV, Maps | the panel, its corner radius and the drawn rows are gone: the sidebar is a source-list `NSTableView` (group rows for the section headers, `NSTableCellView` rows with symbol and title, accent colour on the selected row) in a split view controller; the account footer, search field and toggle button stay as subviews of the item's view; the first-run page collapses the item |
| own panel (visual effect view with a corner radius) | Weather, Stocks, Shortcuts, FindIt, Peeform, Pear Store | split view controller with a sidebar item around the former panel contents; Shortcuts rows are now a real source list (AppKit's selection capsule); the gradient / map colour of Weather and FindIt is the split view's own layer so it runs behind the panel |
| visual effect view as wrapper | Contacts, Mail, Messages | wrapper removed: the source list (Messages: container with the search field and the list) is the item's view |
| already standard, window style or scrollers | Keychain Access, System Information | `FullSizeContentView` added (the panel now starts at the top, as the original's); Console, Disk Utility, Audio MIDI Setup, Mail, Calendar, Font Book: scrollers autohide as the original's; Audio MIDI Setup: separator and the gear row |
| already standard, nothing to change | System Settings (settings-cocoa), Voice Memos, Tips | `sidebarWithViewController:` + source list + full-size content view already |
| no sidebar in the original's first state | Activity Monitor, Script Editor, Terminal (no sidebar at all), Home, Passwords, Pames (sign-in / locked pages), Chess | nothing to do |

Differences from the original that remain (measured by the pictures, see the table in the task report): Reminders (smart-list tiles are our buttons, not the original's SwiftUI cards), Weather, Stocks, FindIt, Peeform and Pear Store keep their own row views inside the panel (the originals are SwiftUI lists: the panel is equal, the rows are ours), unfocused selection colour (the original shows grey when the list is not first responder, ours stays blue until the first click elsewhere), in the first run on the Mac VM Notes showed no folder rows with its default store (~/Library/Containers/com.apple.Notes/...: cause not found, not a sidebar matter), the picture was taken with `NOTES_DB` set to a fresh file.

On pearOS (ISO VM) AppKit is Apple's own, so the same view tree gives the same panel when the WindowServer glass works: the panel's backdrop is a compositor effect (not tested in this task; nothing was run on pearOS). Apps whose bar depends on the compositor: all of the above (the panel is AppKit's glass view); Weather and FindIt in addition draw a gradient / colour layer behind the panel that the compositor has to blur.

Test method: `apps/*/test/shot.sh` style on the Mac VM; the batch used one `macvm-turn` job (`~/.pear/tmp/sb/batch/job.sh`, `remote.sh`: build each app with its build.sh, open it, show the sidebar through System Events where it starts collapsed, take the screen and the window box, crop window + 40 px).
