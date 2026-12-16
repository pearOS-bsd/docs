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

## Inventory (200 bundles)
Read on the Mac VM (macOS 26.7.2, x86_64 slices): every `.app` of `/System/Applications`, `Utilities`, `/System/Library/CoreServices` (and its `Applications`, `Finder.app/Contents/Applications`) and the Safari cryptex.  Not counted: daemons, XPC services and extensions that are not `.app` bundles.
Columns: KB = x86_64 executable; MB = whole bundle; priv = private frameworks linked directly; mach = names in the sandbox's mach-lookup exceptions (the daemons it talks to; 0 for programs that are not sandboxed even if they use daemons); nib = interface files.
Rating 1 (launcher or stub) to 5 (very large), computed: 1 = at most 140 KB, 3 private frameworks, 2 mach names, 1 nib, no SwiftUI; 2 = 500 KB, 8, 6; 3 = 2 MB, 16, 30; 4 = 8 MB, 40; 5 = beyond; one more for SwiftUI (we have no complete open SwiftUI).  It measures size and coupling, not the work of the window: read it as an estimate.

| app | where | identifier | UI | KB | MB | priv | mach | nib | rating | trademark | our name (proposal) | status |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| PassViewer | CoreServices | com.apple.PassViewer | none/C | 0 | 0.3 | 0 | 0 | 0 | 1 | no |  |  |
| Apps | Applications | com.apple.apps.launcher | none/C | 26 | 1.3 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Mission Control | Applications | com.apple.exposelauncher | none/C | 26 | 0.5 | 0 | 0 | 0 | 1 | yes | Pear Control | done (apps/launchers) |
| ShortcutDroplet | CoreServices | com.apple.shortcuts.droplet | none/C | 26 | 0.1 | 1 | 0 | 0 | 1 | no |  |  |
| Siri | Applications | com.apple.siri.launcher | none/C | 26 | 6.2 | 0 | 0 | 0 | 1 | yes | Piri | done (apps/launchers) |
| Time Machine | Applications | com.apple.backup.launcher | none/C | 26 | 1.9 | 0 | 0 | 0 | 1 | yes | Pime Machine | done (apps/launchers) |
| AirDrop | Finder.app | com.apple.finder.Open-AirDrop | none/C | 30 | 0.3 | 0 | 0 | 0 | 1 | yes | PearDrop | done (apps/launchers) |
| All My Files | Finder.app | com.apple.finder.Open-AllMyFiles | none/C | 30 | 1.4 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Computer | Finder.app | com.apple.finder.Open-Computer | none/C | 30 | 0.2 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Network | Finder.app | com.apple.finder.Open-Network | none/C | 30 | 2.5 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| Recents | Finder.app | com.apple.finder.Open-Recents | none/C | 30 | 1.4 | 0 | 0 | 0 | 1 | no |  | done (apps/launchers) |
| iCloud Drive | Finder.app | com.apple.finder.Open-iCloudDrive | none/C | 30 | 0.5 | 0 | 0 | 0 | 1 | yes | Pear Cloud Drive | done (apps/launchers) |
| Screen Time | CoreServices | com.apple.ScreenTimeWidgetApplication | none/C | 31 | 1.5 | 0 | 0 | 0 | 1 | no |  |  |
| Game Center | CoreServices | com.apple.gamecenter | AppKit | 34 | 3.0 | 1 | 0 | 1 | 1 | check | Pame Center |  |
| AddressBookUrlForwarder | CoreServices | com.apple.AddressBook.UrlForwarder | AppKit | 35 | 0.3 | 0 | 0 | 1 | 1 | no |  |  |
| About This Mac | CoreServices/Applications | com.apple.AboutThisMacLauncher | AppKit | 36 | 0.8 | 0 | 1 | 1 | 1 | contains Mac | About This Pear | done (apps/launchers) |
| Paired Devices | CoreServices | com.apple.PairedDevices | AppKit | 36 | 0.6 | 3 | 0 | 0 | 1 | no |  |  |
| Batteries | CoreServices | com.apple.Batteries | none/C | 39 | 0.6 | 0 | 0 | 0 | 1 | no |  |  |
| AOSUIPrefPaneLauncher | CoreServices | com.apple.AOSUIPrefPaneLauncher | AppKit | 43 | 0.1 | 2 | 2 | 1 | 1 | no |  |  |
| Shortcuts Events | CoreServices | com.apple.shortcuts.events | AppKit | 43 | 0.1 | 3 | 2 | 0 | 1 | no |  |  |
| CalendarFileHandler | CoreServices | com.apple.CalendarFileHandler | AppKit | 44 | 1.4 | 2 | 0 | 1 | 1 | no |  |  |
| Memory Slot Utility | CoreServices | com.apple.MemorySlotUtility | AppKit | 44 | 0.3 | 1 | 0 | 1 | 1 | no |  |  |
| Automator Installer | CoreServices | com.apple.AutomatorInstaller | AppKit | 46 | 2.0 | 0 | 0 | 1 | 1 | no |  |  |
| Pass Viewer | CoreServices | com.apple.Pass-Viewer | AppKit | 48 | 3.2 | 2 | 0 | 1 | 1 | no |  |  |
| RegisterPluginIMApp | CoreServices | com.apple.pluginIM.pluginIMRegistrator | AppKit | 48 | 0.3 | 0 | 0 | 1 | 1 | no |  |  |
| UIKitSystem | CoreServices | com.apple.UIKitSystemApp | none/C | 48 | 0.2 | 2 | 0 | 0 | 1 | no |  |  |
| RapportUIAgent | CoreServices | com.apple.RapportUIAgent | AppKit | 49 | 0.3 | 3 | 0 | 0 | 1 | no |  |  |
| Coverage Details | CoreServices | com.apple.NewDeviceOutreachApp | AppKit | 50 | 0.3 | 1 | 1 | 0 | 1 | no |  |  |
| AppleScript Utility | CoreServices | com.apple.AppleScriptUtility | AppKit | 52 | 2.0 | 1 | 0 | 1 | 1 | yes | PearScript Utility |  |
| Automator Application Stub | CoreServices | com.apple.Automator.Automator-Application-Stub | AppKit | 52 | 2.9 | 1 | 0 | 0 | 1 | no |  |  |
| Install in Progress | CoreServices | com.apple.PackageUIKit.Install-in-Progress | AppKit | 54 | 0.6 | 2 | 0 | 1 | 1 | no |  |  |
| JavaLauncher | CoreServices | com.apple.JavaLauncher | AppKit | 54 | 1.2 | 1 | 0 | 1 | 1 | no |  |  |
| TextInputSwitcher | CoreServices | com.apple.TextInputSwitcher | AppKit | 54 | 0.2 | 1 | 1 | 1 | 1 | no |  |  |
| Database Events | CoreServices | com.apple.databaseevents | AppKit | 63 | 0.3 | 0 | 0 | 1 | 1 | no |  |  |
| DiskImageMounter | CoreServices | com.apple.DiskImageMounter | AppKit | 63 | 0.4 | 2 | 0 | 1 | 1 | no |  |  |
| Screenshot | Applications/Utilities | com.apple.screenshot.launcher | none/C | 63 | 1.6 | 0 | 0 | 0 | 1 | no |  |  |
| WatchFaceAlert | CoreServices | com.apple.WatchFaceAlert | AppKit | 65 | 0.4 | 1 | 1 | 1 | 1 | no |  |  |
| Image Capture | Applications | com.apple.Image_Capture | AppKit | 67 | 5.8 | 0 | 0 | 0 | 1 | no |  |  |
| Rosetta 2 Updater | CoreServices | com.apple.OAHSoftwareUpdateApp | none/C | 68 | 2.4 | 0 | 0 | 1 | 1 | yes | Translator Updater |  |
| Script Menu | CoreServices | com.apple.ScriptMenuApp | AppKit | 68 | 0.4 | 0 | 0 | 1 | 1 | no |  |  |
| Folder Actions Setup | CoreServices/Applications | com.apple.FolderActionsSetup | AppKit | 79 | 1.9 | 1 | 0 | 1 | 1 | no |  |  |
| StageManagerOnboarding | CoreServices | com.apple.windowmanager.StageManagerOnboarding | AppKit | 81 | 2.4 | 3 | 0 | 0 | 1 | yes | Stage Planner introduction |  |
| FileProvider-Feedback | CoreServices | com.apple.FileProvider-Feedback | AppKit | 93 | 1.6 | 1 | 0 | 0 | 1 | no |  |  |
| FolderActionsDispatcher | CoreServices | com.apple.FolderActionsDispatcher | AppKit | 107 | 1.7 | 1 | 0 | 1 | 1 | no |  |  |
| OSDUIHelper | CoreServices | com.apple.OSDUIHelper | AppKit | 115 | 0.7 | 0 | 0 | 0 | 1 | no |  |  |
| Image Events | CoreServices | com.apple.imageevents | AppKit | 121 | 0.5 | 0 | 0 | 1 | 1 | no |  |  |
| AirPort Base Station Agent | CoreServices | com.apple.AirPortBaseStationAgent | none/C | 122 | 0.3 | 1 | 0 | 0 | 1 | yes | PirPort Base Station Agent |  |
| Digital Color Meter | Applications/Utilities | com.apple.DigitalColorMeter | AppKit | 128 | 2.4 | 1 | 0 | 1 | 1 | no |  | done: apps/digitalcolormeter |
| MTLReplayer | CoreServices | com.apple.MTLReplayer | AppKit | 135 | 0.9 | 3 | 1 | 0 | 1 | no |  |  |
| ScreenSaverEngine | CoreServices | com.apple.ScreenSaver.Engine | AppKit | 34 | 1.4 | 0 | 3 | 1 | 2 | no |  |  |
| ShortcutsActions | CoreServices | com.apple.ShortcutsActions | SwiftUI | 38 | 0.1 | 0 | 0 | 0 | 2 | no |  |  |
| SystemIntents | CoreServices | com.apple.SystemIntents | SwiftUI | 39 | 0.1 | 1 | 0 | 0 | 2 | no |  |  |
| MusicRecognitionMac | CoreServices | com.apple.musicrecognition.mac | SwiftUI | 40 | 2.2 | 0 | 0 | 0 | 2 | no |  |  |
| WorkoutAlert-Mac | CoreServices | com.apple.WorkoutAlert-Mac | SwiftUI+AppKit | 49 | 0.2 | 0 | 0 | 0 | 2 | no |  |  |
| rcd | CoreServices | com.apple.rcd | none/C | 49 | 0.2 | 6 | 1 | 0 | 2 | no |  |  |
| TipsSpotlightHandler | CoreServices | com.apple.tips | SwiftUI+AppKit | 53 | 1.6 | 1 | 0 | 0 | 2 | no |  |  |
| GameTrampoline | CoreServices | com.apple.GameTrampoline | SwiftUI+AppKit | 54 | 1.6 | 1 | 0 | 0 | 2 | no |  |  |
| iCloud+ | CoreServices | com.apple.icq | AppKit | 54 | 9.6 | 3 | 4 | 1 | 2 | yes | Pear Cloud+ |  |
| Install Command Line Developer Tools | CoreServices | com.apple.dt.CommandLineTools.installondemand | AppKit | 55 | 3.3 | 2 | 0 | 2 | 2 | no |  |  |
| ScriptMonitor | CoreServices | com.apple.ScriptMonitor | AppKit | 58 | 0.2 | 0 | 0 | 2 | 2 | no |  |  |
| PeopleViewService | CoreServices | com.apple.PeopleViewService | AppKit | 66 | 2.7 | 7 | 0 | 0 | 2 | no |  |  |
| Software Update | CoreServices | com.apple.SoftwareUpdate | AppKit | 70 | 1.2 | 3 | 0 | 2 | 2 | no |  |  |
| Ticket Viewer | CoreServices/Applications | com.apple.Ticket-Viewer | AppKit | 70 | 3.5 | 1 | 0 | 2 | 2 | no |  | written (apps/ticketviewer): window and toolbar equal to the original on the Mac VM |
| DiscHelper | CoreServices | com.apple.DiscHelper | AppKit | 77 | 0.4 | 1 | 1 | 3 | 2 | no |  |  |
| CoreLocationAgent | CoreServices | com.apple.CoreLocationAgent | AppKit | 78 | 0.4 | 4 | 0 | 1 | 2 | no |  |  |
| iOS App Installer | CoreServices/Applications | com.apple.IPAInstaller | AppKit | 78 | 0.6 | 5 | 2 | 1 | 2 | contains iOS | Phone App Installer |  |
| Keychain Circle Notification | CoreServices | com.apple.security.Keychain-Circle-Notification | AppKit | 96 | 0.3 | 7 | 0 | 1 | 2 | yes | Keyring Circle Notification |  |
| ThermalTrap | CoreServices | com.apple.ThermalTrap | AppKit | 100 | 0.3 | 0 | 0 | 3 | 2 | no |  |  |
| ProfileHelper | CoreServices | com.apple.mcx.ProfileHelper | AppKit | 105 | 1.3 | 2 | 4 | 0 | 2 | no |  |  |
| Captive Network Assistant | CoreServices | com.apple.CaptiveNetworkAssistant | AppKit | 107 | 0.4 | 3 | 2 | 2 | 2 | no |  |  |
| Expansion Slot Utility | CoreServices/Applications | com.apple.ExpansionSlotUtility | AppKit | 108 | 1.1 | 1 | 0 | 4 | 2 | no |  |  |
| KeyboardSetupAssistant | CoreServices | com.apple.KeyboardSetupAssistant | AppKit | 112 | 2.9 | 3 | 0 | 3 | 2 | no |  | exists: apps/ksa (GNUstep) |
| Migration Assistant | Applications/Utilities | com.apple.MigrateAssistant | AppKit | 114 | 1.3 | 8 | 0 | 4 | 2 | no |  |  |
| UnmountAssistantAgent | CoreServices | com.apple.UnmountAssistantAgent | AppKit | 126 | 0.9 | 4 | 0 | 1 | 2 | no |  |  |
| Bluetooth File Exchange | Applications/Utilities | com.apple.BluetoothFileExchange | AppKit | 128 | 2.4 | 1 | 1 | 3 | 2 | no |  |  |
| Problem Reporter | CoreServices | com.apple.ProblemReporter | AppKit | 131 | 1.5 | 7 | 0 | 3 | 2 | no |  |  |
| TextInputMenuAgent | CoreServices | com.apple.TextInputMenuAgent | AppKit | 133 | 0.5 | 7 | 0 | 1 | 2 | no |  |  |
| BluetoothUIServer | CoreServices | com.apple.BluetoothUIServer | AppKit | 138 | 3.2 | 3 | 0 | 8 | 2 | no |  |  |
| UserNotificationCenter | CoreServices | com.apple.UserNotificationCenter | AppKit | 140 | 0.4 | 4 | 0 | 2 | 2 | no |  |  |
| AddPrinter | CoreServices | com.apple.print.add | AppKit | 141 | 4.1 | 3 | 0 | 3 | 2 | no |  |  |
| OBEXAgent | CoreServices | com.apple.OBEXAgent | AppKit | 142 | 1.4 | 1 | 0 | 2 | 2 | no |  |  |
| PowerChime | CoreServices | com.apple.PowerChime | AppKit | 147 | 0.6 | 6 | 0 | 3 | 2 | no |  |  |
| BluetoothSetupAssistant | CoreServices | com.apple.BluetoothSetupAssistant | AppKit | 155 | 1.9 | 1 | 0 | 3 | 2 | no |  |  |
| Directory Utility | CoreServices/Applications | com.apple.DirectoryUtility | AppKit | 168 | 3.8 | 1 | 0 | 5 | 2 | no |  |  |
| NetAuthAgent | CoreServices | com.apple.NetAuthAgent | AppKit | 177 | 1.4 | 5 | 0 | 5 | 2 | no |  |  |
| DVD Player | CoreServices/Applications | com.apple.DVDPlayer | AppKit | 187 | 3.5 | 1 | 0 | 1 | 2 | no |  |  |
| Stickies | Applications | com.apple.Stickies | AppKit | 190 | 2.2 | 0 | 0 | 3 | 2 | no |  | done: apps/stickies |
| System Events | CoreServices | com.apple.systemevents | AppKit | 201 | 0.8 | 2 | 0 | 1 | 2 | no |  |  |
| Installer Progress | CoreServices | com.apple.Installer-Progress | AppKit | 205 | 0.5 | 4 | 0 | 1 | 2 | no |  |  |
| SpacesTouchBarAgent | CoreServices | com.apple.SpacesTouchBarAgent | AppKit | 222 | 0.5 | 2 | 0 | 0 | 2 | no |  |  |
| iCloud | CoreServices | com.apple.CloudKit.ShareBear | AppKit | 222 | 3.1 | 3 | 2 | 1 | 2 | yes | Pear Cloud |  |
| IOUIAgent | CoreServices | com.apple.IOUIAgent | AppKit | 224 | 0.6 | 2 | 1 | 0 | 2 | no |  |  |
| Desk View | CoreServices/Applications | com.apple.DeskCam | AppKit | 229 | 2.9 | 2 | 0 | 0 | 2 | no |  |  |
| NowPlayingTouchUI | CoreServices | com.apple.NowPlayingTouchUI | AppKit | 240 | 0.6 | 4 | 0 | 1 | 2 | no |  |  |
| Certificate Assistant | CoreServices | com.apple.CertificateAssistant | AppKit | 254 | 9.3 | 0 | 0 | 5 | 2 | no |  |  |
| Installer | CoreServices | com.apple.installer | AppKit | 274 | 5.3 | 8 | 0 | 2 | 2 | no |  |  |
| TextEdit | Applications | com.apple.TextEdit | AppKit | 338 | 1.9 | 1 | 0 | 8 | 2 | no |  | exists: apps/textedit (GNUstep) |
| Dictionary | Applications | com.apple.Dictionary | AppKit | 359 | 2.4 | 3 | 2 | 7 | 2 | no |  |  |
| Automator | Applications | com.apple.Automator | AppKit | 370 | 4.8 | 1 | 0 | 11 | 2 | no |  |  |
| Archive Utility | CoreServices/Applications | com.apple.archiveutility | AppKit | 383 | 2.8 | 4 | 1 | 5 | 2 | no |  | written (apps/archiveutility): expands zip/tar/gz like the original (same files), Settings window |
| Wireless Diagnostics | CoreServices/Applications | com.apple.wifi.diagnostics | AppKit | 407 | 4.8 | 3 | 0 | 24 | 2 | no |  |  |
| Script Editor | Applications/Utilities | com.apple.ScriptEditor2 | AppKit | 435 | 2.5 | 0 | 0 | 10 | 2 | no |  | written (apps/scripteditor): run/compile with OSAKit, compared on the Mac VM |
| ColorSync Utility | Applications/Utilities | com.apple.ColorSyncUtility | AppKit | 460 | 7.7 | 1 | 0 | 28 | 2 | yes | ColorPink Utility |  |
| BluetoothUIService | CoreServices | com.apple.BluetoothUIService | none/C | 34 | 2.4 | 2 | 15 | 0 | 3 | no |  |  |
| AirPlayUIAgent | CoreServices | com.apple.AirPlayUIAgent | AppKit | 92 | 0.4 | 7 | 8 | 3 | 3 | yes | PirPlayUIAgent |  |
| Family | CoreServices | com.apple.Family | AppKit | 97 | 0.3 | 3 | 10 | 1 | 3 | no |  |  |
| EscrowSecurityAlert | CoreServices | com.apple.EscrowSecurityAlert | none/C | 102 | 0.3 | 9 | 0 | 0 | 3 | no |  |  |
| FamilyExtensionHost | CoreServices | com.apple.FamilyExtensionHost | SwiftUI+AppKit | 106 | 0.8 | 2 | 4 | 0 | 3 | no |  |  |
| PreviewShellMac | CoreServices | com.apple.PreviewShellMac | SwiftUI+AppKit | 139 | 0.4 | 6 | 1 | 0 | 3 | no |  |  |
| WindowManagerShowDesktopEducation | CoreServices | com.apple.windowmanager.ShowDesktopEducation | SwiftUI+AppKit | 155 | 0.4 | 2 | 0 | 0 | 3 | no |  |  |
| PeopleMessageService | CoreServices | com.apple.PeopleMessageService | none/C | 159 | 3.0 | 9 | 8 | 0 | 3 | no |  |  |
| Image Playground | Applications | com.apple.GenerativePlaygroundApp | none/C | 192 | 8.4 | 0 | 25 | 0 | 3 | yes | Image Sandbox |  |
| Diagnostics Reporter | CoreServices | com.apple.DiagnosticsReporter | SwiftUI+AppKit | 209 | 1.8 | 4 | 0 | 1 | 3 | no |  |  |
| Language Chooser | CoreServices | com.apple.Language-Chooser | AppKit | 274 | 3.1 | 16 | 0 | 1 | 3 | no |  |  |
| WiFiAgent | CoreServices | com.apple.wifi.WiFiAgent | AppKit | 300 | 1.1 | 9 | 6 | 1 | 3 | no |  |  |
| Enhanced Logging | CoreServices | com.apple.EnhancedLogging | SwiftUI+AppKit | 367 | 2.9 | 4 | 1 | 1 | 3 | no |  |  |
| MDMMigrationTrampoline | CoreServices | com.apple.MDMMigrationTrampoline | SwiftUI+AppKit | 387 | 0.9 | 4 | 4 | 0 | 3 | no |  |  |
| CoreServicesUIAgent | CoreServices | com.apple.coreservices.uiagent | AppKit | 406 | 4.4 | 9 | 0 | 3 | 3 | no |  |  |
| Apple Diagnostics | CoreServices | com.apple.DiagnosticsModeAssistant | SwiftUI+AppKit | 418 | 3.0 | 5 | 1 | 1 | 3 | no |  |  |
| PreviewShell | CoreServices | com.apple.PreviewShell | none/C | 472 | 1.1 | 11 | 0 | 0 | 3 | no |  |  |
| SystemUIServer | CoreServices | com.apple.systemuiserver | AppKit | 541 | 1.6 | 9 | 0 | 3 | 3 | no |  | exists: apps/topbar (GNUstep) |
| Chess | Applications | com.apple.Chess | AppKit | 584 | 14.0 | 0 | 0 | 3 | 3 | no |  |  |
| ControlStrip | CoreServices | com.apple.controlstrip | AppKit | 612 | 2.7 | 8 | 0 | 5 | 3 | no |  |  |
| Activity Monitor | Applications/Utilities | com.apple.ActivityMonitor | AppKit | 680 | 5.5 | 7 | 0 | 10 | 3 | no |  | written (apps/activitymonitor): CPU table and load panel, compared on the Mac VM |
| Console | Applications/Utilities | com.apple.Console | AppKit | 699 | 3.2 | 2 | 0 | 14 | 3 | no |  |  |
| Boot Camp Assistant | Applications/Utilities | com.apple.bootcampassistant | AppKit | 730 | 5.2 | 5 | 0 | 11 | 3 | yes | Boot Pamp Assistant |  |
| Photo Booth | Applications | com.apple.PhotoBooth | AppKit | 797 | 5.9 | 7 | 2 | 4 | 3 | yes | Photo Pooth |  |
| Medical Imaging Calibrator | CoreServices | com.apple.MedicalImagingCalibrator | none/C | 814 | 4.4 | 0 | 2 | 0 | 3 | no |  |  |
| Clock | Applications | com.apple.clock | AppKit | 897 | 8.3 | 15 | 7 | 0 | 3 | no |  |  |
| Audio MIDI Setup | Applications/Utilities | com.apple.audio.AudioMIDISetup | AppKit | 1182 | 13.2 | 2 | 0 | 14 | 3 | no |  |  |
| Terminal | Applications/Utilities | com.apple.Terminal | AppKit | 1194 | 7.7 | 2 | 0 | 12 | 3 | no |  | exists: apps/terminal (GNUstep) |
| Disk Utility | Applications/Utilities | com.apple.DiskUtility | AppKit | 1253 | 7.3 | 12 | 0 | 30 | 3 | no |  |  |
| Pro Display Calibrator | CoreServices | com.apple.displaycalibrator | AppKit | 1331 | 7.5 | 9 | 2 | 1 | 3 | yes | Pear Display Calibrator |  |
| ManagedClient | CoreServices | com.apple.ManagedClient | AppKit | 1635 | 16.9 | 16 | 0 | 0 | 3 | no |  |  |
| Grapher | Applications/Utilities | com.apple.grapher | AppKit | 1846 | 18.6 | 1 | 0 | 22 | 3 | no |  |  |
| Passwords | Applications | com.apple.Passwords | SwiftUI+AppKit | 111 | 4.4 | 2 | 19 | 0 | 4 | no |  |  |
| Erase Assistant | CoreServices | com.apple.EraseAssistant | AppKit | 156 | 2.2 | 18 | 1 | 7 | 4 | no |  |  |
| iPhone Mirroring | Applications | com.apple.ScreenContinuity | SwiftUI+AppKit | 170 | 51.2 | 2 | 12 | 0 | 4 | contains iPhone | Phone Mirroring |  |
| System Information | Applications/Utilities | com.apple.SystemProfiler | SwiftUI+AppKit | 290 | 2.2 | 15 | 6 | 2 | 4 | no |  |  |
| Phone | Applications | com.apple.mobilephone | none/C | 318 | 3.5 | 19 | 57 | 0 | 4 | no |  |  |
| Games | Applications | com.apple.games | SwiftUI+AppKit | 330 | 10.8 | 9 | 19 | 0 | 4 | yes | Pames |  |
| Messages | Applications | com.apple.MobileSMS | none/C | 356 | 7.6 | 9 | 92 | 0 | 4 | no |  |  |
| Siri | CoreServices | com.apple.Siri | AppKit | 406 | 8.6 | 15 | 50 | 0 | 4 | yes | Piri |  |
| Stocks | Applications | com.apple.stocks | none/C | 459 | 4.8 | 24 | 33 | 0 | 4 | no |  | written (apps/stocks, feature/stocks): welcome page, watchlist panel, news column, no data; original is Mac Catalyst |
| PIPAgent | CoreServices | com.apple.PIPAgent | SwiftUI+AppKit | 561 | 1.3 | 2 | 0 | 0 | 4 | no |  |  |
| Keychain Access | CoreServices/Applications | com.apple.keychainaccess | SwiftUI+AppKit | 648 | 3.8 | 1 | 0 | 17 | 4 | yes | Keyring Access |  |
| Print Center | Applications/Utilities | com.apple.printcenter | SwiftUI+AppKit | 691 | 4.3 | 5 | 1 | 0 | 4 | no |  |  |
| WidgetKit Simulator | CoreServices | com.apple.widgetkit.simulator | SwiftUI+AppKit | 726 | 4.1 | 5 | 4 | 2 | 4 | yes | Widget Simulator |  |
| screencaptureui | CoreServices | com.apple.screencaptureui | SwiftUI+AppKit | 982 | 3.1 | 6 | 1 | 5 | 4 | no |  |  |
| Home | Applications | com.apple.Home | none/C | 1038 | 21.1 | 24 | 63 | 0 | 4 | no |  | written (apps/home, feature/home): signed-out window and menus; HomeKit not available; original is Mac Catalyst |
| Screen Sharing | Applications/Utilities | com.apple.ScreenSharing | SwiftUI+AppKit | 1191 | 5.9 | 11 | 16 | 6 | 4 | no |  |  |
| Feedback Assistant | CoreServices/Applications | com.apple.appleseed.FeedbackAssistant | SwiftUI+AppKit | 1417 | 9.6 | 8 | 13 | 40 | 4 | no |  |  |
| Tips | Applications | com.apple.helpviewer | SwiftUI+AppKit | 1456 | 6.8 | 8 | 1 | 0 | 4 | no |  | written (apps/tips, feature/tips): window, home page and menus as the original (own texts); original is SwiftUI, id com.apple.helpviewer |
| Calculator | Applications | com.apple.calculator | SwiftUI+AppKit | 1575 | 6.0 | 6 | 3 | 0 | 4 | no |  | Basic mode done: apps/calculator |
| QuickTime Player | Applications | com.apple.QuickTimePlayerX | SwiftUI+AppKit | 1627 | 7.2 | 8 | 6 | 20 | 4 | yes | PickTime Player |  |
| AVB Configuration | CoreServices | com.apple.AVB-Audio-Configuration | AppKit | 2009 | 8.9 | 3 | 0 | 49 | 4 | no |  |  |
| WallpaperAgent | CoreServices | com.apple.wallpaper.agent | AppKit | 2098 | 5.2 | 13 | 3 | 0 | 4 | no |  |  |
| AirPort Utility | Applications/Utilities | com.apple.airport.airportutility | AppKit | 2355 | 42.5 | 3 | 0 | 36 | 4 | yes | PirPort Utility |  |
| VoiceMemos | Applications | com.apple.VoiceMemos | AppKit | 3104 | 9.3 | 21 | 12 | 0 | 4 | no |  | written (apps/voicememos, feature/voicememos): window and menus as the original; recording untested; original is Mac Catalyst |
| UniversalControl | CoreServices | com.apple.universalcontrol | none/C | 3203 | 7.8 | 15 | 4 | 0 | 4 | no |  |  |
| Calendar | Applications | com.apple.iCal | AppKit | 3687 | 13.6 | 30 | 32 | 35 | 4 | no |  |  |
| WindowManager | CoreServices | com.apple.WindowManager | AppKit | 4924 | 10.5 | 15 | 0 | 0 | 4 | no |  | exists: apps/windowmanager-cocoa |
| Dock | CoreServices | com.apple.dock | none/C | 5289 | 18.0 | 30 | 0 | 0 | 4 | no |  | exists: apps/dock-cocoa |
| Podcasts | Applications | com.apple.podcasts | AppKit | 6342 | 106.1 | 33 | 48 | 0 | 4 | no (Apple Podcasts is) |  | written (apps/podcasts, feature/podcasts): window, sidebar, player bar, first-run sheet, menus; directory online |
| FindMy | Applications | com.apple.findmy | AppKit | 6389 | 47.4 | 30 | 34 | 2 | 4 | yes | FindIt |  |
| Safari | Applications (cryptex) | com.apple.Safari | none/C | 67 | 36.3 | 1 | 88 | 28 | 5 | yes | Pafari |  |
| News | Applications | com.apple.news | AppKit | 1020 | 9.5 | 54 | 50 | 1 | 5 | no (Apple News is) |  | written (apps/news, feature/news): first-run page, window shell, menus; all content online |
| FaceTime | Applications | com.apple.FaceTime | AppKit | 1254 | 6.2 | 43 | 63 | 0 | 5 | yes | FakeTime |  |
| Contacts | Applications | com.apple.AddressBook | SwiftUI+AppKit | 1351 | 13.5 | 21 | 26 | 30 | 5 | no |  |  |
| GameOverlayUI | CoreServices | com.apple.GameOverlayUI | SwiftUI+AppKit | 1354 | 5.0 | 17 | 28 | 0 | 5 | no |  |  |
| Spotlight | CoreServices | com.apple.Spotlight | SwiftUI+AppKit | 1379 | 7.8 | 24 | 26 | 7 | 5 | yes | Potlight | exists: apps/spotlight-cocoa |
| Shortcuts | Applications | com.apple.shortcuts | SwiftUI+AppKit | 1416 | 10.6 | 17 | 51 | 0 | 5 | no |  |  |
| loginwindow | CoreServices | com.apple.loginwindow | AppKit | 1554 | 4.8 | 41 | 4 | 8 | 5 | no |  | exists: apps/loginwindow |
| System Settings | Applications | com.apple.systempreferences | SwiftUI+AppKit | 1631 | 9.1 | 17 | 0 | 1 | 5 | no |  |  |
| Preview | Applications | com.apple.Preview | SwiftUI+AppKit | 3295 | 12.8 | 10 | 3 | 65 | 5 | no |  | exists: apps/preview-cocoa |
| Setup Assistant | CoreServices | com.apple.SetupAssistant | SwiftUI+AppKit | 3544 | 36.4 | 85 | 18 | 73 | 5 | no |  |  |
| Font Book | Applications | com.apple.FontBook | SwiftUI+AppKit | 3617 | 10.0 | 4 | 2 | 0 | 5 | no |  | written (apps/fontbook, branch feature/fontbook): window, sidebar, grid/sample/list, compared with the original on the Mac VM |
| NotificationCenter | CoreServices | com.apple.notificationcenterui | SwiftUI+AppKit | 3709 | 10.7 | 34 | 23 | 1 | 5 | no |  | exists: apps/notificationcenter-cocoa |
| Reminders | Applications | com.apple.reminders | SwiftUI+AppKit | 6101 | 21.7 | 22 | 7 | 10 | 5 | no |  |  |
| App Store | Applications | com.apple.AppStore | SwiftUI+AppKit | 6479 | 17.8 | 25 | 21 | 7 | 5 | yes | Pear Store |  |
| Mail | Applications | com.apple.mail | SwiftUI+AppKit | 6505 | 29.9 | 50 | 43 | 62 | 5 | no |  |  |
| Notes | Applications | com.apple.Notes | SwiftUI+AppKit | 7119 | 30.8 | 31 | 29 | 88 | 5 | no |  |  |
| ControlCenter | CoreServices | com.apple.controlcenter | SwiftUI+AppKit | 8936 | 25.4 | 66 | 19 | 0 | 5 | no |  | exists: apps/controlcenter-cocoa |
| Photos | Applications | com.apple.Photos | SwiftUI+AppKit | 10121 | 43.0 | 53 | 47 | 76 | 5 | no |  |  |
| Journal | Applications | com.apple.journal | AppKit | 10825 | 47.0 | 27 | 13 | 0 | 5 | no |  |  |
| Books | Applications | com.apple.iBooksX | AppKit | 11582 | 119.4 | 29 | 36 | 7 | 5 | no (Apple Books is) |  | written (apps/books, feature/books): window, sidebar, first-run sheet, menus; local library list; Book Store online |
| Finder | CoreServices | com.apple.finder | SwiftUI+AppKit | 12528 | 49.5 | 41 | 8 | 78 | 5 | yes | Pinder | exists: apps/finder-cocoa |
| Weather | Applications | com.apple.weather | AppKit | 12778 | 37.4 | 25 | 13 | 1 | 5 | no |  | written (apps/weather, feature/weather): window and panels as the original, no data (WeatherKit); original is Mac Catalyst |
| TV | Applications | com.apple.TV | AppKit | 20265 | 79.7 | 36 | 23 | 28 | 5 | no (Apple TV is) |  | written (apps/tv, feature/tv): window, sidebar, first-run dialog, ~/Movies list, menus; service online |
| Maps | Applications | com.apple.Maps | AppKit | 24339 | 83.4 | 61 | 54 | 1 | 5 | no |  | written (apps/maps, feature/maps): window, sidebar, first-run page, menus; no map data (online) |
| Freeform | Applications | com.apple.freeform | SwiftUI+AppKit | 28865 | 126.6 | 27 | 12 | 15 | 5 | yes | Peeform |  |
| Music | Applications | com.apple.Music | SwiftUI+AppKit | 36544 | 118.7 | 47 | 11 | 37 | 5 | no (Apple Music is) |  | written (apps/music, feature/music): window, sidebar, player bar, first-run dialog, ~/Music songs list; service online |
| KeyboardAccessAgent | CoreServices | com.apple.KeyboardAccessAgent | none/C | 36 | 0.1 | 2 | 2 | 0 | 1 | no |  |  |
| VoiceOver | CoreServices | com.apple.VoiceOver | none/C | 44 | 1.0 | 2 | 4 | 0 | 2 | check | VoicePear |  |
| Magnifier | Applications/Utilities | com.apple.Magnifier | SwiftUI | 52 | 1.1 | 1 | 5 | 1 | 2 | no |  |  |
| UniversalAccessControl | CoreServices | com.apple.UniversalAccessControl | AppKit | 103 | 0.6 | 5 | 1 | 6 | 2 | no |  |  |
| Dwell Control | CoreServices | com.apple.DwellControl | AppKit | 112 | 0.3 | 4 | 0 | 0 | 2 | no |  |  |
| Accessibility Reader | CoreServices | com.apple.accessibility.AccessibilityReader | SwiftUI+AppKit | 264 | 1.0 | 6 | 1 | 0 | 3 | no |  |  |
| AccessibilityUIServer | CoreServices | com.apple.AccessibilityUIServer | SwiftUI+AppKit | 122 | 1.6 | 7 | 109 | 0 | 5 | no |  |  |
| VoiceOver Utility | Applications/Utilities | com.apple.VoiceOverUtility | SwiftUI+AppKit | 1532 | 12.8 | 22 | 1 | 37 | 5 | check | VoicePear Utility |  |
