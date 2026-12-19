# Our Mach-O applications on pearOS (state 2026-12-17)

Test bed: a private pearOS ISO VM (dv14.iso, MACCACHE disk cache4.img read-only, 8 GB, virgl GPU, ssh 2231, one VM, shut down afterwards).  The applications were built on the Mac VM from `apps` main (`sh build.sh OUT` of every folder, x86_64, one unattended job) and copied to `/Users/alex/Applications`.  Each one was started as the user `alex` (`su alex -c .../Contents/MacOS/X &`, the way NSWINDOW-HANG.md describes), the script waited until a new window of at least 60 x 60 showed (at most 70 s) plus 4 s, then `wswins` and `wsshot` ran and the program was killed.  Finder e2e on the unchanged dv14 (gate, once): s01 PASS, s19 PASS 28/28, s02 FAIL (Cmd-A selects every icon), s36 23/24 (a tiled window dragged away does not get its old size back): both failures are on the ISO without our changes, so they do not come from this fix.  The e2e VM needed a manual sshd start (slow boot under load).

Pictures: `~/.pear/pics/apps/<app>-pearos.png` (window + 40 px) and `<app>-pearos-full.png`; reference: the Mac pictures of the same folder.

Two things about the test, so the numbers are read right:
* The apps were NOT started through Launch Services (`launchservicesd`, Dock, Finder): the ISO has no `open` that does it from a shell (`/usr/local/bin/open` is the old GNUstep script).  Starting through the Finder or the Dock is not verified.
* A VM without a GPU falls back to the software compositor `wsd-fb` (rc.d/macdesktop); results there differ from the GPU stack (Activity Monitor drew in one and not in the other).  The table is from the virgl GPU stack (WindowServer `-r gl`, 1280 x 800).

## Table

| app | runs on pearOS | looks equal | behaves equal | what differs | root cause |
|---|---|---|---|---|---|
| Calculator | yes | yes | not tried | initial state only (the Mac picture has an expression typed) | - |
| Calendar | yes | yes (month view) | not tried | Mac picture was taken with other windows around | - |
| Grapher | yes | yes | not tried | Mac picture has Polar selected | - |
| Home | yes | yes | not tried | - | - |
| Tips | yes | yes | not tried | - | - |
| Weather | yes | yes | not tried | - | - |
| Ticket Viewer | yes | yes | not tried | - | - |
| Image Capture | yes | yes | not tried | - | - |
| Paired Devices | yes | yes | not tried | spinner not animated in the still picture | - |
| PearScript Utility | yes | yes | not tried | "Default Script Editor" shows "No Script Editor found" (Script Editor is not installed under that name) | expected, the editor is not found |
| Stickies | yes | yes | typing seen | - | - |
| System Information | yes | yes (layout) | not tried | the Hardware overview shows pearOS values, as it should | - |
| Disk Utility | yes | yes (layout) | not tried | the volume list shows the VM's own disks | different machine |
| Audio MIDI Setup | yes | yes | not tried | pearOS lists the VM's sound card ("Generic (0x1af40022) (Analog)", two devices), the Mac VM has no audio device (a probe on both: 0 bytes of device list on the Mac, 8 on pearOS) | not a bug: the list is the machine's; CoreAudio answers the same calls on both |
| Digital Color Meter | yes | yes | yes with the new window server and bridge (2026-12-17 fix pass) | "Unknown Display" instead of the product name; over its own window it reads 0 (the window is excluded from capture) | the ISO dv14 has a window server and a wsbridge from before the capture handlers (30258) were merged; with the current ones R, G, B read the pixel under the pointer (158, 153, 156 on the cloud); the display name needs CoreDisplay's info dictionary (IOKit display entry with an EDID) |
| Keychain Access | yes | partly | no | the item list is empty; the Mac VM has login (17 passwords, 4 keys), System (11, 3 certificates, 6 keys) and 158 root certificates | pearOS has no keychain files at all (`/Library/Keychains` missing, `/System/Library/Keychains` empty, no `~/Library/Keychains`): `SecKeychainOpen` returns -50.  The roots keychain is an Apple file (cannot be in a repository); building our own from the Mozilla CA bundle needs the keychain-db writer of the Security layer: not done |
| Notes | yes | yes with the glyphs of glyphs main | not tried | none left | the toolbar symbols (square.and.pencil, textformat, checklist, tablecells, photo.on.rectangle, sidebar.leading) were not in our symbol catalog; added to `glyphs` (own drawings), the ISO build generates the catalog from that repository |
| Books, Music, Podcasts, TV | yes | partly | not tried | no Welcome sheet (the Home page shows) | the sheet is a window opened with `beginSheet:` from `applicationDidFinishLaunching`; `WelcomeShown` is only written when it is dismissed and the preference file does not exist after a run, so the sheet is made and never shown: cause found 2026-12-17: `showFirstRun` makes an image view from `person.2.fill`, which the glyph catalogue did not have: nil raises before `beginSheet:`.  With the new catalogue (or `pearSymbol:`) Maps' sheet shows (482 x 600); see "Windows that never appear: root cause and fix" |
| Dictionary | yes | yes once Charter.ttc is on the cache disk | not tried | text was boxes: CoreText's catalog knows the Mac's 180 families by file path, the cache disk carries 17 files; `Charter` (the text face) resolved to a font with no file and drew LastResort boxes | `Fonts/Supplemental/Charter.ttc` must be at `/System/Library/Fonts/Supplemental/`; `macdeps/fonts.sh` and the rc script `wsbsd_macdeps` now bring it; the cache4.img of tonight (read-only) does not have it yet, tested by copying the file into the VM |
| Terminal | yes | yes | shell starts and the prompt shows (typing not tried) | none left | `/dev/ptmx` does not exist on FreeBSD: darwinator's `open` now opens a pty master with `posix_openpt` and answers TIOCPTYGRANT, TIOCPTYUNLK, TIOCPTYGNAME (`/dev/pts/N`), so Apple's `openpty` and `forkpty` work; branch `fix/pty-ptmx-iso34` of darwinator (on the ISO's darwinator), `fix/pty-ptmx` (on main) |
| Photos | yes | yes | reads its library | empty without a library: the Mac picture had 18 generated pictures | not a bug: no `~/Pictures/Photos Library.photoslibrary` on a fresh ISO, as on a fresh Mac; with `PHOTOS_IMPORT` of the Desktop pictures the grid shows them (file access and sqlite work on pearOS) |
| Activity Monitor | yes (window shows in 4 of 4 boots) | partly (empty process list: no process reader yet) | not tried | the earlier "window never drawn" was not reproduced; it raises no exception | see "Windows that never appear: root cause and fix" |
| Console, Script Editor, TextEdit (textedit-mac), Reminders, Stocks, Maps, News, Font Book, Photo Booth, Voice Memos | yes: the windows show (4 boots; merged: glyphs main f7d8b2b, apps main e0bea45) | yes for the layout; Font Book: the window is ordered in but its content is not drawn; Photo Booth: black preview (no camera) | not tried | TextEdit has no ruler | missing system symbols: nil image, swallowed exception before `makeKeyAndOrderFront:`; TextEdit also the ruler nib (see below) |
| Archive Utility | yes (no window of its own: it is an agent; its Settings window was not opened) | not compared | not tried | - | - |
| QuickTime Player | yes (no window within 70 s) | no | no | the Mac shows an Open panel; not shown on pearOS | needs the Open and Save panel service (not verified) |
| Automator Installer, DiskImageMounter | start and exit at once (no argument given) | not compared | not tried | - | probably the same on the Mac (they work on a file); not verified |
| Memory Slot Utility | exits at start | no | no | the Mac shows an alert | `[NSAlert runModal]` returns 0 after 0.00 s (a probe with the same code): no modal session starts and no window is ordered; same family as "Windows that never appear" (not touched here: window ordering is another agent's) |
| Chess | not tested: the build on the Mac VM did not finish in 300 s | - | - | - | build |
| Dictionary, Terminal, Photos, Activity Monitor and the rows after them are not on the site as "Runs on pearOS" | | | | | |

On the site (`ON_PEAROS` in `build_apps_table.py`): Activity Monitor, Console, Maps, News, Photo Booth, Reminders, Script Editor, Stocks, TextEdit, VoiceMemos (2026-12-17, the windows show; Font Book shows a blank window and is not listed), Audio MIDI Setup, Books, Calculator, Calendar, Digital Color Meter, Disk Utility, Grapher, Home, Image Capture, Keychain Access, Music, Notes, Paired Devices, PearScript Utility (inventory name AppleScript Utility), Podcasts, Stickies, System Information, TV, Ticket Viewer, Tips, Weather.

## Windows that never appear: root cause and fix (2026-12-17, solved for all eleven)
**Root cause: the window is made, the program raises an exception between the making and the `makeKeyAndOrderFront:`, AppKit swallows it, and the order-in is never sent.  The exception comes from a missing system symbol: pearOS ships its own glyph catalogue (`CoreGlyphs.car`, repository `glyphs`, 206 names on the ISO) and `+[NSImage imageWithSystemSymbolName:accessibilityDescription:]` returns nil for a name it does not hold.**  The programs put that nil into an array literal, a toolbar item group, a button or an image view; the exception is raised inside `applicationDidFinishLaunching:` (or, for the document based Script Editor, while the first document window is made).  AppKit catches it in the notification dispatch; it logs through the unified log, which is not on stderr and not read on pearOS, so nothing shows.  The rest of the method, with the `[window makeKeyAndOrderFront:]` that comes last, never runs: the process lives, the main thread sits in the run loop, the window server knows the windows (sized by `-[NSWindow setFrame:display:]`), and nobody orders them in.  Nothing in SkyLight, WindowServer, QuartzCore, HIToolbox, libsystem or Launch Services was at fault (the activation path and the front process were not involved: Console sends `SetFrontProcess` like Books does).

Evidence, in the order it was found (private ISO VM dv14, virgl GPU, ssh 2296; the VM was shut down after the runs):
* Message ids sent by the program, from dtrace `fbt::darwin_mach_msg2:entry` (the id is `a[4] >> 32`, send when `a[1] & 1`, `-b 64m` or records are dropped): after its fifth `CreateWindow` (30263) Books sends `WindowIsOrderedIn` (30311), `CopySpacesForWindows` (30325), `DisableUpdateForConnection` (30036) and `TransactionCommitSync` (30430, the order-in is an operation of the transaction), then a stream of `TransactionCommitAsync`; Console and Maps send none of them: no 30010, 30011, 30233, 30426, 30311, 30429, 30430 at all.  So the program never asked, the server did not drop a request.
* A test aid compiled into the programs (a constructor that wraps the delegate's `applicationDidFinishLaunching:` in `@try`, `exc spy`, kept in `~/.pear/tmp/rc17/job2/excspy.m`, not in a repository) printed the swallowed exception: Console `NSInvalidArgumentException: *** -[__NSPlaceholderArray initWithObjects:count:]: attempt to insert nil object from objects[0]` (the toolbar's `NSToolbarItemGroup` images: `arrow.up.left.circle.fill`, `xmark.circle` were not in the catalogue); Reminders, Maps, News, Photo Booth, Stocks and Voice Memos `NSInternalInconsistencyException: Invalid parameter not satisfying: image != nil` (an `NSButton buttonWithImage:` / `NSImageView imageViewWithImage:` with nil: `person.2.fill`, `pin`, `bookmark`, `newspaper`, `flag`, `person.crop.square`, `gobackward.15` ...).  Books raises the same after its order-in (in `showFirstRun`, `person.2.fill`), which is why its window shows and its Welcome sheet never did: that is the "no Welcome sheet" row of Books, Music, Podcasts and TV, same cause.  Script Editor (document based, no `applicationDidFinishLaunching:`): the toolbar group of `-toolbar:itemForItemIdentifier:` has `stop.fill`, `hammer`, `rectangle.bottomthird.inset.filled` (missing).
* The proof: the same binaries with a catalogue that has the names (nullfs over `/usr/share/pearos/glyphs`) show the windows; the same source with `pearSymbol:` (below) shows them with the old catalogue too (9 programs tried that way).  Cause of the difference between "Books works" and "Maps does not": the two are one template with other data; Books' only missing names are used after the order, Maps' `pin` is used in `buildWindow`.
* Not the cause (looked at and left): window size, toolbar, split view controllers (Tips has all of them and always worked), search fields, `map`/layer settings, bundle identifier (a Maps copy with another identifier behaved the same), the first-run sheet, window restoration, activation policy, `activateIgnoringOtherApps:`, the hid-stub, the GPU.
* Activity Monitor and Font Book raised no exception in this boot (their only missing name, `xmark.circle`, is used outside the throwing code) and showed their windows in all four boots; the earlier "never drawn" report for Activity Monitor was not reproduced.  Font Book's window is ordered in but its content is not drawn (the desktop shows through the window, no render window): a separate problem, not investigated.

Fix, two layers, both merged (glyphs main f7d8b2b; apps main e0bea45, after merging the sidebar rewrite of the Books family; those 7 apps were rebuilt on the Mac VM and compile):
1. `glyphs` branch `fix/app-symbols`: 61 own drawings (`glyphs/shapes_apps.py`, plain geometry on the 20 x 20 grid; the catalogue goes from 212 to 273 names): every name the applications of the `apps` repository ask for that was missing, listed in `apps-names.txt` (`xmark.circle`, `plus.circle`, `play.circle`, `pause.circle`, `person.2(.fill)`, `map.fill`, `book.fill`, `flag(.fill)`, `tray(.fill)`, `hammer`, `stop.fill`, `text.align*`, `highlighter`, `pin`, `bookmark`, `newspaper`, `headphones`, `tv`, ...).  `tests/test_catalog.py` fails when a name of `apps-names.txt` is not in the catalogue.  The ISO build runs `gen.py` on `glyphs` main, so the next ISO has them.  The drawings are ours and plain; compare with the Mac's symbols is not done (pictures of the pearOS windows are in `~/.pear/pics/apps`).
2. `apps` branch `fix/missing-symbols`: `common/SafeSymbol.h` (`+[NSImage pearSymbol:accessibilityDescription:]`: the symbol, or a blank 16 x 16 picture and one NSLog line when the catalogue has no such name) in the 15 programs that make symbol images from data (Console, Activity Monitor, Script Editor, TextEdit, Reminders, Stocks, Maps, News, Font Book, Photo Booth, Voice Memos, Books, Music, Podcasts, TV): a missing glyph costs one picture, never the window.  It is not Apple's behaviour for `imageWithSystemSymbolName:` (that returns nil on the Mac too), it is the program's own protection; the catalogue is the real fix.

TextEdit is a second, separate cause, found with the same test aids: the untitled document's `makeWindowControllers` finishes, then `-[NSWindow makeFirstResponder:]` with the text view of a window that has a ruler raises `NSGenericException: *** Could not load nib for text ruler accessory view.` and, when that is caught, the process dies with SIGBUS in `class_createInstance` (`darwinator: died of signal 10 at ... _class_createInstance+34`) as soon as the window is shown.  AppKit's `NSTextRulerAccessory.nib` is not on the image (macdeps `framework-resources.sh` brings only `*.car`, `Info.plist` and `Services.loctable` of AppKit; the files are `AppKit.framework/Versions/C/Resources/Base.lproj/NSTextRulerAccessory.nib` and `NSTextRulerOptions.nib`, `NSRulerViewAccessibilityPanel.nib`, plus their `.loctable`).  Putting those files into the VM did NOT help (dtrace on `kern_openat`, `kern_statat` and `darwin_getattrlist` shows no look-up of the nib at all, so the failure is before the file system: `+[NSBundle loadNibNamed:...]` for an AppKit class bundle), so the cause is not found.  Workaround in `apps` (`textedit-mac`, `kRulerWorks = NO`): no ruler, the view setup is wrapped so that an exception no longer skips the window controller.  The window shows (603 x 505, format bar, text).  "Show Ruler" does nothing.  Open: why the nib of AppKit's own bundle is not looked up (our `CFBundle`/`NSBundle` path for classes of the dyld cache), and the crash after it.

Results (programs started one by one as the user `alex`, `su alex -c`, not through Launch Services; the window counted when `WSWINS_ONSCREEN=1 wswins` lists an on-screen window wider than 300 px; ISO dv14 + cache4.img read only; new catalogue over `/usr/share/pearos/glyphs` with a nullfs mount, programs copied to a tmpfs `/Users/alex`):

| boot | result |
|---|---|
| 1 | 11 of 11 (Console 1000 x 500, Activity Monitor 960 x 640, Script Editor 700 x 682, TextEdit 603 x 505, Reminders 768 x 692, Stocks 1024 x 698, Maps 1024 x 698 + sheet 482 x 600, News 900 x 670, Font Book 1000 x 650, Photo Booth 720 x 572, Voice Memos 1024 x 698) |
| 2 | 8 of 11 within the 28 s that were waited: Console, Activity Monitor and Script Editor were started while the desktop was still starting (no menu bar yet) |
| 3 | 11 of 11, 6 to 16 s each (wait loop up to 90 s) |
| 4 | 11 of 11 with the first program started as early as possible after login: Console 68 s, Activity Monitor 34 s, the rest 8 to 16 s.  So boot 2 was slowness under the start-up load (the guest copies its reports every 5 s for ten minutes), not a miss |

Pictures: `~/.pear/pics/apps/<app>-pearos.png` (window + 40 px) and `-full.png`, `INDEX.md`; the site's `ON_PEAROS` has the eleven names.  Tools used and not kept in a repository: dtrace message-id script (above), the exception spy, `~/.pear/tmp/rc17` (boot cycle `cycle.sh`, `fin11.sh`, the Mac build jobs).

Leads for other programs that "start and show nothing" (Memory Slot Utility's `[NSAlert runModal]` returning at once, QuickTime Player's panel): run the same exception spy first and look for a nil symbol or another swallowed exception before looking at the window server.

## Build gap: the FreeBSD build of the applications (2026-12-19)
The applications are written for Apple's SDK (`build.sh`, Mac VM).  The image cannot depend on a Mac, so every application with a `build.sh` has a `bsd.manifest` (apps main, `common/`): `common/build-bsd-generic.sh APPDIR OUT` compiles it with clang for `x86_64-apple-macosx14.0` and links it with `ld64.lld` (frameworks are empty-symbol `.tbd` stubs, symbols bind at run time to the frameworks dyld finds, SDK version recorded 26.0 as for the Finder), with the same sources and flags as `build.sh`.  The format of the manifest is in the header of that script; `common/check-manifests.py` (workflow `bsd-manifests`) fails when a `build.sh` has no manifest or the two disagree.
* **Header trees, in the order of the search path**: (1) `SDK/include-macho`: our own hand-written declarations of the public API, written from the documentation and added when an application needs them (every file says so in its header): AppKit (the open tree had no AppKit header at all), the Foundation / CoreGraphics names the open headers lack, and for the frameworks that have no open header AVFoundation, AVKit, CoreMedia, CoreImage, CoreAudio, CoreMIDI, OpenDirectory, ImageCaptureCore, MapKit, CoreLocation, Automator, OSAKit, QuickLookUI (QLPreviewView), CoreWLAN (one method), TextInputSources, ColorSync, DictionaryServices; (2) the real open headers, unmodified: `SDK/upstream/webkit` (WebKit public Cocoa API, BSD-2, commit 8be3ce5), `upstream/cups` (Apache-2.0), `upstream/sqlite` (public domain), `upstream/libnotify` (APSL 2.0), and, laid out by `common/build-bsd-upstream.sh` from the repositories next to `apps/`, IOKit (xnu `iokit/IOKit` + IOKitUser: IOKitLib, ps, pwr_mgt, hid), DiskArbitration and Security (`header_symlinks`), plus `libproc.h` (xnu) and `ifaddrs.h` (Libinfo); (3) the open Foundation and CoreGraphics headers of `dyld/tools/sdk` (ravynOS, MIT), copied by `build-bsd-prep.sh` and retyped by `build-bsd-foundation.py` (`array.firstObject.title`, `NSDate.date.timeIntervalSince1970`); `pearos/CFCompat.h` is force-included first: the availability / nullability / Swift annotation macros of Apple's headers, which only describe.  Not published by Apple as far as checked: CoreAudio, CoreMIDI, OpenDirectory, DirectoryService (the apple-oss-distributions repositories are empty or absent).
* **The image**: `iso/apps-loop.sh TREE WORK ROOT` (called by `iso/build.sh` after the Dock) builds every `apps/<name>` with a `build-bsd.sh` or a manifest that its own section of `build.sh` does not build, puts the bundle at the Mac's path of the application (`MACPATH` of the manifest, from the inventory) under our name and removes the skeleton of the Mac name, puts helpers with a `launchd/*.plist` in `/usr/libexec/pearos` with the job in `jobs/`, and writes `/usr/share/pearos/apps-built.txt` (`built|failed|absent|skipped` lines with the first error).  A failing application is a line, never the end of the image.  `inputmethods/build-bsd.sh` makes the nine containers from one program.
* **Result** (FreeBSD build VM, 14.5, `apps-loop.sh` against a work directory, 2026-12-19): 113 yes, 1 no (the 2 GNUstep programs topbar and loginwindow (the GNUstep textedit was removed 2026-12-19: textedit-mac is the only TextEdit) that the host already has are not counted).  Built and linked as Mach-O x86_64, **not run**.  Chess is the only one that does not build: Swift (SharePlay), ibtool nibs and the Metal compiler.
* **How far the hand-written declarations can be trusted**: they are written from documentation, not machine-converted, so a wrong argument or return type is a wrong call that the build does not catch.  The check that exists: `common/tools/compare-macho.py MAC_BUILT FREEBSD_BUILT` compares the selectors, the type encodings of the program's own methods and the imported symbols of the same application built on a Mac with Apple's SDK and here.  It was NOT run against Mac builds (the Mac VM was not started for this); it ran only on a FreeBSD binary against itself.  It cannot see a wrong type in a call to a framework method; only a run, or `otool -tV` of the two call sites, shows that.

| app | builds on FreeBSD | where in the image / blocker |
|---|---|---|
| accessibilitytutorial | yes | /System/Library/PrivateFrameworks/UniversalAccess.framework/Versions/A/Resources/Accessibility Tutorial.app |
| activitymonitor | yes | /System/Applications/Utilities/Activity Monitor.app |
| addprinter | yes | /System/Library/CoreServices/AddPrinter.app |
| airportutility | yes | /System/Applications/Utilities/AirPort Utility.app |
| applediagnostics | yes | /System/Library/CoreServices/Apple Diagnostics.app |
| appstore | yes | /System/Applications/Pear Store.app |
| archiveutility | yes | /System/Library/CoreServices/Applications/Archive Utility.app |
| audiomidisetup | yes | /System/Applications/Utilities/Audio MIDI Setup.app |
| automator | yes | /System/Applications/Automator.app |
| automatorinstaller | yes | /System/Library/CoreServices/Automator Installer.app |
| automatorstub | yes | /System/Library/CoreServices/Automator Application Stub.app |
| batteries | yes | /System/Library/CoreServices/Batteries.app |
| bluetoothfileexchange | yes | /System/Applications/Utilities/Bluetooth File Exchange.app |
| bluetoothsetupassistant | yes | /System/Library/CoreServices/BluetoothSetupAssistant.app |
| bluetoothuiserver | yes | /System/Library/CoreServices/BluetoothUIServer.app |
| books | yes | /System/Applications/Books.app |
| bootcampassistant | yes | /System/Applications/Utilities/Boot Camp Assistant.app |
| calculator | yes | /System/Applications/Calculator.app |
| calendar | yes | /System/Applications/Calendar.app |
| calibrationassistant | yes | /System/Library/PrivateFrameworks/AmbientDisplay.framework/Versions/A/Resources/Calibration Assistant.app |
| captivenetworkassistant | yes | /System/Library/CoreServices/Captive Network Assistant.app |
| certificateassistant | yes | /System/Library/CoreServices/Certificate Assistant.app |
| characterpalette | yes | /System/Library/Input Methods/CharacterPalette.app |
| chess | no | Swift (SharePlay), ibtool nibs and the Metal compiler: a build with Apple's toolchain only, no FreeBSD build |
| cinematicframingonboarding | yes | /System/Library/Frameworks/CoreMediaIO.framework/Versions/A/Resources/CinematicFramingOnboardingUI.app |
| clock | yes | /System/Applications/Clock.app |
| colorsyncutility | yes | /System/Applications/Utilities/ColorPink Utility.app |
| console | yes | /System/Applications/Utilities/Console.app |
| contacts | yes | /System/Applications/Contacts.app |
| continuitycaptureonboarding | yes | /System/Library/Frameworks/CoreMediaIO.framework/Versions/A/Resources/ContinuityCaptureOnboardingUI.app |
| coreservicesuiagent | yes | /System/Library/CoreServices/CoreServicesUIAgent.app |
| deskview | yes | /System/Library/CoreServices/Applications/Desk View.app |
| dictionary | yes | /System/Applications/Dictionary.app |
| digitalcolormeter | yes | /System/Applications/Utilities/Digital Color Meter.app |
| directoryutility | yes | /System/Library/CoreServices/Applications/Directory Utility.app |
| diskimagemounter | yes | /System/Library/CoreServices/DiskImageMounter.app |
| diskutility | yes | /System/Applications/Utilities/Disk Utility.app |
| displaycalibrator | yes | /System/Library/ColorSync/Calibrators/Display Calibrator.app |
| dvdplayer | yes | /System/Library/CoreServices/Applications/DVD Player.app |
| enhancedlogging | yes | /System/Library/CoreServices/Enhanced Logging.app |
| eraseassistant | yes | /System/Library/CoreServices/Erase Assistant.app |
| expansionslotutility | yes | /System/Library/CoreServices/Applications/Expansion Slot Utility.app |
| faketime | yes | /System/Applications/FakeTime.app |
| feedbackassistant | yes | /System/Library/CoreServices/Applications/Feedback Assistant.app |
| findinputcode | yes | /System/Library/PrivateFrameworks/CoreChineseEngine.framework/Versions/A/SharedSupport/CIMFindInputCodeTool.app |
| findmy | yes | /System/Applications/FindIt.app |
| folderactionssetup | yes | /System/Library/CoreServices/Applications/Folder Actions Setup.app |
| fontbook | yes | /System/Applications/Font Book.app |
| freeform | yes | /System/Applications/Peeform.app |
| games | yes | /System/Applications/Pames.app |
| grapher | yes | /System/Applications/Utilities/Grapher.app |
| hanjatool | yes | /System/Library/Input Methods/KoreanIM.app/Contents/PlugIns/KIM_Extension.appex/Contents/Resources/HanjaTool.app |
| home | yes | /System/Applications/Home.app |
| imagecapture | yes | /System/Applications/Image Capture.app |
| inputmethods | yes | /System/Library/Input Methods/*.app |
| installer | yes | /System/Library/CoreServices/Installer.app |
| journal | yes | /System/Applications/Journal.app |
| kanapalette | yes | /System/Library/Input Methods/50onPaletteServer.app |
| kerberosmenuextra | yes | /System/Library/PrivateFrameworks/AppSSOKerberos.framework/Support/KerberosMenuExtra.app |
| keychainaccess | yes | /System/Library/CoreServices/Applications/Keychain Access.app |
| magnifier | yes | /System/Applications/Utilities/Magnifier.app |
| mail | yes | /System/Applications/Mail.app |
| maps | yes | /System/Applications/Maps.app |
| memoryslotutility | yes | /System/Library/CoreServices/Memory Slot Utility.app |
| messages | yes | /System/Applications/Messages.app |
| migrationassistant | yes | /System/Applications/Utilities/Migration Assistant.app |
| music | yes | /System/Applications/Music.app |
| netauthagent | yes | /System/Library/CoreServices/NetAuthAgent.app |
| news | yes | /System/Applications/News.app |
| notes | yes | /System/Applications/Notes.app |
| pafari | yes | /Applications/Pafari.app |
| paireddevices | yes | /System/Library/CoreServices/Paired Devices.app |
| paneleditor | yes | /System/Library/Input Methods/Assistive Control.app/Contents/Resources/Panel Editor.app |
| passwords | yes | /System/Applications/Passwords.app |
| pearscriptutility | yes | /System/Library/CoreServices/PearScript Utility.app |
| phone | yes | /System/Applications/Phone.app |
| phonemirroring | yes | /System/Applications/Phone Mirroring.app |
| photobooth | yes | /System/Applications/Photo Booth.app |
| photos | yes | /System/Applications/Photos.app |
| podcasts | yes | /System/Applications/Podcasts.app |
| powerchime | yes | /usr/libexec/pearos/PowerChime.app |
| previewshell | yes | /System/Library/CoreServices/PreviewShell.app |
| printcenter | yes | /System/Applications/Utilities/Print Center.app |
| problemreporter | yes | /System/Library/CoreServices/Problem Reporter.app |
| prodisplaycalibrator | yes | /System/Library/CoreServices/Pro Display Calibrator.app |
| quicklooksimulator | yes | /System/Library/Frameworks/QuickLookUI.framework/Versions/A/Resources/Quick Look Simulator.app |
| quicktimeplayer | yes | /System/Applications/QuickTime Player.app |
| reminders | yes | /System/Applications/Reminders.app |
| screencaptureui | yes | /System/Library/CoreServices/screencaptureui.app |
| screensharing | yes | /System/Applications/Utilities/Screen Sharing.app |
| screentime | yes | /System/Library/CoreServices/Screen Time.app |
| scripteditor | yes | /System/Applications/Utilities/Script Editor.app |
| setupassistant | yes | /System/Library/CoreServices/Setup Assistant.app |
| shortcuts | yes | /System/Applications/Shortcuts.app |
| stagemanageronboarding | yes | /System/Library/CoreServices/StageManagerOnboarding.app |
| stickies | yes | /System/Applications/Stickies.app |
| stocks | yes | /System/Applications/Stocks.app |
| summaryservice | yes | /System/Library/Services/Summary Service.app |
| systeminformation | yes | /System/Applications/Utilities/System Information.app |
| terminal | yes | /System/Applications/Utilities/Terminal.app |
| textedit-mac | yes | /System/Applications/TextEdit.app |
| textinputmenuagent | yes | /System/Library/CoreServices/TextInputMenuAgent.app |
| ticketviewer | yes | /System/Library/CoreServices/Applications/Ticket Viewer.app |
| tips | yes | /System/Applications/Tips.app |
| tv | yes | /System/Applications/TV.app |
| universalaccessauthwarn | yes | /System/Library/PrivateFrameworks/UniversalAccess.framework/Versions/A/Resources/universalAccessAuthWarn.app |
| unmountassistantagent | yes | /System/Library/CoreServices/UnmountAssistantAgent.app |
| usernotificationcenter | yes | /usr/libexec/pearos/UserNotificationCenter.app |
| voicememos | yes | /System/Applications/VoiceMemos.app |
| voiceoverquickstart | yes | /System/Library/PrivateFrameworks/ScreenReader.framework/Versions/A/Resources/VoiceOver Quickstart.app |
| weather | yes | /System/Applications/Weather.app |
| widgetkitsimulator | yes | /System/Library/CoreServices/WidgetKit Simulator.app |
| wifiagent | yes | /System/Library/CoreServices/WiFiAgent.app |
| workoutalert | yes | /System/Library/CoreServices/WorkoutAlert-Mac.app |

## First run of the applications built in the image (ISO 39, dv19.iso, 2026-12-19)
Own VM (dv19.iso + cache5.img read-only, snapshot, 8 GB, virgl GL, ssh 2226, vnc :26), every `built` line of `/usr/share/pearos/apps-built.txt` started FROM THE IMAGE at its installed path as `alex` (no copy from the Mac VM): `su alex -c 'exe &'`, up to 14 s for a new on-screen window of more than 60 px, 3 s more, `wswins`, `wsshot`, kill.  108 started (the 14 desktop parts that run anyway, Finder, Dock, ControlCenter, NotificationCenter, SystemUIServer, Spotlight, WindowManager, Preview, launchers, the GNUstep ones, screencapture and the nine input method containers, were not started a second time).  **91 show a real window (2 to 8 s), 1 shows a wrong alert (Grapher), 16 show none**; no program was killed by a signal except Automator.  Pictures: `~/.pear/pics/apps/<app>-pearos.png` (+ `-full.png`), rows in `INDEX.md`.  Test aids (not in a repository): `~/.pear/apps39` (`runimg.sh`, `run39.sh`, `crop39.py`, `symcheck`).

| cause | apps | fix | verified |
|---|---|---|---|
| **`/System/Applications` on a cache-disk VM hides the image's programs**: `wsbsd_macdeps` mounted the cache disk's directory (the Mac's skeleton: Info.plist, Resources, no `Contents/MacOS`) with nullfs over the image's, so 49 bundles (AirPort Utility, Pear Store, Audio MIDI Setup, Automator ...) had no program to start ("no executable") | all of `/System/Applications` | iso main a13e0dc: the image's bundles are copied into the tmpfs `/tmp/big/apps`, the disk adds only the files the image lacks (icons, asset catalogues), nullfs of that | yes, the rc fragment run on the VM, 49 bundles start |
| the first form of that fix let the disk's `Info.plist` win: the Mac's Info.plist names `NSDocumentClass`, so Automator, Grapher, QuickTime Player, Script Editor, Stickies, System Information and TextEdit ran the alert "No document could be created." (260 x 176) | those 7 | the image's file wins (same commit) | yes: 6 of 7 show their windows |
| `NSSwapHostIntToLittle` is not exported by Foundation (inline in Apple's header); ravynOS' open `NSByteOrder.h` declares the NSSwap* family as exports, so the program imports a symbol that does not exist and dyld aborts it at start (`symbol not found in flat namespace '_NSSwapHostIntToLittle'`) | Character Palette | SDK main d5be61e: `include-macho/Foundation/NSByteOrder.h`, inline functions of our own | build only (build VM was gone before a run): the binary no longer imports it |
| `<mach/mach_init.h>` is not in the ISO build's SDK tree (`IOKitLib.h` includes it); `mach_host_self` undeclared | the 4 that did not build: Activity Monitor, PowerChime, Pro Display Calibrator, UnmountAssistantAgent | apps main 6ebc096: `build-bsd-upstream.sh` copies it from xnu libsyscall, Activity Monitor includes it | the 4 build and link on the build VM; not run |
| the nine input method containers are merged over `KoreanIM.app` and `rm -rf` wiped `Contents/PlugIns/KIM_Extension.appex/.../HanjaTool.app` that `hanjatool` had put there (it is listed `built`, the bundle is not in the image) | HanjaTool | iso main a13e0dc: `apps-loop.sh` merges instead of replacing | rc/loop syntax only; needs an ISO build |
| glyph names missing: tortoise, hare, figure.walk, atom, leaf, briefcase, building.columns, theatermasks, inset.filled.bottomthird.rectangle, menubar.dock.rectangle.badge.record (the `pearSymbol:` log lines of News, VoiceOver Quickstart, screencaptureui) | those 3 draw blank pictures | glyphs main f83d773 (10 drawings of our own) | yes: catalogue generated and put under the VM, the log lines are gone |
| Grapher (FreeBSD build only): the Mac-built binary with the same Info.plist shows the New Graph chooser, the FreeBSD-built one shows "No document could be created." over it; removing `CFBundleDocumentTypes` from the plist also fixes it (cause of the binary difference not found; `compare-macho.py` shows only that the protocol list of `NSApplicationDelegate` in our header has 21 of Apple's 65 methods) | Grapher | apps branch `fix/apps39` ed85a74 (`applicationShouldOpenUntitledFile:` NO): NOT merged, build VM was gone, not run | no |
| Automator aborts (SIGILL) before its window: `-[AMWorkflowView drawRect:]`, Automator.framework resources missing on cache5 (same as the 12-18 table) | Automator | macdeps 28ecf85, needs a new cache disk | no |
| open panel through the ViewBridge service (`com.apple.view-bridge`: Connection invalid) | Installer, QuickTime Player, Quick Look Simulator | not done (open panel work is another agent's) | |
| need arguments or are agents: they exit with a usage line, as the originals do | CoreServicesUIAgent (`--app`), NetAuthAgent, WiFiAgent, Automator Installer, DiskImageMounter | none | |
| agents, alive, no normal window (menu bar item or overlay) | Archive Utility, Kerberos menu extra, screencaptureui, TextInputMenuAgent, UserNotificationCenter | none | |

Checks that were done for the whole image: `symcheck` (a Mach-O of ours: `dlsym` of every undefined symbol of all 114 built executables, 706 distinct names, after the Mac's frameworks are loaded in the VM) finds exactly one missing symbol, `_NSSwapHostIntToLittle`: every other imported function, constant and class exists in the Mac frameworks.  What this cannot see is a wrong argument type of a hand-written declaration (a wrong call to an existing method): none showed in 91 windows (no exception, no crash in the log), but only the first screen was looked at.  Seen in the pictures, not compared with the Mac pictures one by one (size against `<app>-window.png` was not measured for each): Font Book draws boxes for the typefaces the cache disk has no file for; Batteries is an empty window (the commit says the Mac's is empty too).

ISO rebuild needed for: iso (rc overlay, apps-loop), glyphs, apps (build only: 4 more apps), SDK.

## Second run: ISO 40 (dv20.iso, iso a13e0dc, apps 6ebc096, SDK d5be61e, glyphs f83d773; 2026-12-19)
Same own VM and method (dv20.iso + cache5.img, ssh 2226), now all 113 programs that can be started by name (126 built, the 9 input method containers and the nine desktop parts are checked separately).  **Window 96 (95 normal + Grapher's alert), no window 17, crashes 1 (Automator: its window 1000 x 699 shows, then SIGILL).**  Desktop: Finder, Dock, ControlCenter, NotificationCenter, Spotlight, SystemUIServer, WindowManager are up, menu bar, widgets, Dock and desktop icons look normal (picture `desk-end.png` in `~/.pear/apps39`); `loginwindow` is not running after the sign-in (expected); a Terminal window is open at the login in dv20 (it was not in dv19: not looked into, something starts it).

| question | result |
|---|---|
| the 49 bundles that had no program (AirPort Utility, Audio MIDI Setup, Automator, Pear Store ...) | all start; windows within 4 to 8 s |
| HanjaTool | starts, window 419 x 310 (the loop merge works) |
| Character Palette | starts, no abort (the NSSwap import is gone); it has no window at start, as the Mac's: the panel opens from Edit > Emoji & Symbols (or the fn key), measured 320 x 481 |
| Activity Monitor 960 x 640, Pro Display Calibrator 496 x 636 | start with a window |
| PowerChime | starts, agent, no window (plays the chime when a charger is connected: powerd's `com.apple.system.powersources.source` notify key) |
| UnmountAssistantAgent | starts, prints `usage: UnmountAssistantAgent --volume /Volumes/NAME`: needs launch arguments, by design (DiskArbitration raises it when an eject fails) |

New finding and fix of this run: **the Dock showed blank placeholders for Mail, Photos, Contacts and Settings.**  Cause: the image's Info.plist now wins in `/System/Applications`, and it names `AppIcon` where the Mac's names `ApplicationIcon` (Mail), `Contacts` ... or has no icon key at all (Photos); the icon files and Assets.car come from the disk.  Fix: iso main f259ce9 (`fix_app_icons` in `wsbsd_macdeps`: where the image's bundle has no file of the name its plist gives, the disk's `CFBundleIconFile` and `CFBundleIconName` are put into the image's plist).  Verified live on the VM with the same function; the IconServices store had cached the blank answers, so the check needed `iconservicesd` restarted and `/Library/Caches/com.apple.iconservices.store` emptied (a clean boot has no such cache).

**Grapher: root cause found and fixed in the build, not in the app.**  The alert did not come from the Info.plist substitutions (bsd.manifest `PLIST_SUBST=VERSION=2.8` is the same as build.sh's `sed`; document types, principal class and `NSDocumentClass` are the same in both).  It came from the **version numbers of the linked frameworks**: the Mac build records `AppKit 45.0.0 / 2685.60.104`, `Foundation 300.0.0 / 5026.5.4`, `CoreFoundation 150.0.0 / 5026.5.4`, `Cocoa 24.0.0` in its load commands; our `.tbd` stubs said `1.0.0 / 1.0.0`, and AppKit chose its old-program path (untitled NSDocument attempt).  A/B on the VM with the same FreeBSD-built program: the stub versions alone (the load commands rewritten to the Mac's numbers) make the New Graph chooser show and the alert disappear; the SDK version field (26.0 vs 26.5) was tried first and is not the cause.  Fix: apps main 4c8fa40, `build-bsd-generic.sh` writes `current-version` and `compatibility-version` in every stub from a table (`fwver`: the numbers the Mac-built programs of this repository record), `ld64.lld` accepts the stub keys (tested with llvm 18).  Not run through a build (the build VM is down); this changes the link of EVERY application, so the next ISO build is its test: look for a build error in `apps-loop` and for changes in windows.  The earlier workaround branch `fix/apps39` (a delegate method in Grapher) is not merged and is no longer needed.

The programs that show no window, with what raises their window (from each program's header and README, measured on the Mac VM where noted):

| program | state | what raises its UI |
|---|---|---|
| CoreServicesUIAgent | exits, usage `--app /path/App.app` | needs launch arguments, by design: the Gatekeeper "App Not Opened" alert (260 x 268); nothing in our LaunchServices or `open` calls it yet (no quarantine check) |
| NetAuthAgent | exits, usage `--error KEY ... --server NAME` | by design: started by NetFS / `open smb://...` (error alert 260 x 282 measured); needs the NetFS caller |
| WiFiAgent | exits, usage `--ssid NAME` | by design: joined from the Wi-Fi menu / CoreWLAN (no Wi-Fi hardware in the VM) |
| UnmountAssistantAgent | exits, usage `--volume /Volumes/NAME` | by design: DiskArbitration when an eject fails |
| Automator Installer, DiskImageMounter | exit silently without a file | by design (LSUIElement, they work on a `.workflow` / disk image handed by Launch Services or `open FILE`) |
| Installer, QuickTime Player, Preview | no window, panel | `NSOpenPanel runModal` at start: the open panel is the ViewBridge service (`com.apple.view-bridge`, "Connection invalid"); Preview shows a window when it gets a file argument |
| Quick Look Simulator | alive, menus only | no window at launch on the Mac either; File > Open (Cmd-O) shows a preview |
| Archive Utility | alive, no window | by design: expands the archive the Finder hands it (zip, tar ...); its Settings window opens from the menu |
| Character Palette | alive | Edit > Emoji & Symbols, fn key (input method palette 320 x 481) |
| KerberosMenuExtra | alive | status item in the menu bar (grey key, 38 x 30): appears with a Kerberos setup; no window |
| screencaptureui | alive | started by `screencapture -U` or Command-Shift-5: full screen overlay (level 24) |
| TextInputMenuAgent | alive | its item shows only while two or more input sources are enabled |
| UserNotificationCenter | alive | any `CFUserNotificationCreate` / `DisplayAlert` caller (disk, power, crash prompts) |
| PowerChime | alive | a charger being connected (sound only) |

Window sizes against the Mac pictures (script `~/.pear/apps39/cmp39.py`: the window server's frame of the window in the pearOS run against the Mac picture `<app>-window.png` cropped by CROP-RULE minus 80 px; the Mac crops are mostly 16 px larger than the rule, the shadow, so 0 and -16 count as equal; crops clipped by the screen edge compare the width only): **60 compared, 50 equal, 10 different:**

| app | Mac | pearOS | note |
|---|---|---|---|
| Folder Actions Setup | 440 x 340 | 480 x 378 | ours is larger by 40 x 38 |
| Keychain Access | 837 x 533 | 877 x 533 | +40 wide |
| Pafari | 1200 x 687 | 1240 x 697 | +40 x +10 |
| Panel Editor | 1050 x 650 | 1100 x 700 | +50 x +50 |
| Script Editor | 680 x 675 | 700 x 682 | +20 x +7 (document window, cascade position) |
| Kana Palette | 121 x 575 | 144 x 575 | +23 wide (Mac crop at the screen edge) |
| Add Printer | 553 x 528 | 547 x 512 | -6 x -16 (Mac crop at the edge) |
| Automator stub alert | 276 x 243 | 260 x 224 | -16 x -19 |
| Enhanced Logging | 816 x 647 | 800 x 632 | -16 x -15 (within the shadow difference) |
| Problem Reporter | (full-screen picture) | 520 x 195 | the Mac picture is not a window crop: not comparable |

Not verified in this run: the Grapher fix and the icon fix as a clean boot of an ISO; every application now links with new stub versions (a build effect, see above); clicks and typing; Launch Services starts; sizes of the 43 programs with no Mac picture of their window.

ISO rebuild needed for: **iso** (f259ce9: icons), **apps** (4c8fa40: stub versions, changes every app's link), **SDK, glyphs** unchanged since ISO 40 (no rebuild needed for them alone).

## Not verified
Launch through Launch Services, the Dock or the Finder; behaviour (clicks, typing, menus) of any app except Stickies (typing); any app after a second start; the e2e scenarios (no WindowServer, SkyLight, darwinator, d or iso code was changed tonight).

## Fix pass of 2026-12-17 (night): causes, branches, what was run

Same private ISO VM (dv14, cache4.img read-only, virgl GPU, ssh 2277), one VM at a time.  Kernel and window server changes were tried on copies of the image made on the laptop (the new `darwinator.ko`, `WindowServer` and the repointed directory records were written into a COPY of the ISO file; nothing was written to a medium) and booted clean; `wsbridge` was replaced in the running system with a nullfs overlay.

| app | root cause | fix (repository, branch) | verified |
|---|---|---|---|
| Terminal | FreeBSD has no `/dev/ptmx`; Apple's `openpty`/`forkpty` open it and use TIOCPTYGRANT / TIOCPTYUNLK / TIOCPTYGNAME | darwinator `fix/pty-ptmx-iso34` (on the ISO's a8a2f15) and `fix/pty-ptmx` (on main): `open("/dev/ptmx")` = `posix_openpt`, the three ioctls (`/dev/pts/N` name), test in `tests/c/syscalls.c` (all checks pass on the build VM) | clean boot with the module in the image: `-zsh` runs on `pts/0` under Terminal, prompt `alex@macbsd ~ %` (on a8a2f15 and on main) |
| Digital Color Meter | the ISO's WindowServer (SkyLight 691c921) and `wsbridge` are older than the capture handlers (30258/30259, merged 2026-12-16 21:13): the request was not answered | none needed in main; a rebuilt ISO carries them | current WindowServer + wsbridge: `CGDisplayCreateImage` 1280 x 800, DCM reads 158,153,156 / 162,156,158 under the pointer, 37,37,37 on the dark screen; over its own window it reads 0 (excluded from capture) |
| wsbridge vs darwinator main | darwinator main (83c80ac) converts sendmsg/recvmsg control messages to Darwin's layout, `wsbridge` still used FreeBSD's: every SCM_RIGHTS descriptor was read wrong, **every Mach app aborts** in `CGSEventSourceShmemCreateFromMemoryEntry` (`mach_vm_map` of the event source page).  This is not in any ISO yet (the ISOs pin a8a2f15); the next ISO built from main would have shown an empty desktop | d `fix/wsbridge-darwin-cmsg` (12 byte header both ways) | main darwinator + this wsbridge + current WindowServer: Calculator, Terminal and DCM run |
| Notes | toolbar symbols missing from our `CoreGlyphs.car` (sidebar.leading, square.and.pencil, textformat, checklist, tablecells, photo.on.rectangle) | glyphs main `8e8ed5d` (own drawings; 8 unit tests pass) | toolbar drawn on the ISO VM with the regenerated catalog |
| Dictionary | CoreText's catalog names `/System/Library/Fonts/Supplemental/Charter.ttc`; the cache disk has 17 fonts, so `NSFont fontWithName:@"Charter"` returns a font whose glyph for `a` is glyph 4 (LastResort, boxes) instead of 68.  The same holds for Times, Times New Roman, Georgia, Helvetica Neue ... (a probe on both systems) | macdeps `fix/charter-font` (fonts.sh brings Supplemental/Charter.ttc), iso `fix/fonts-supplemental` (`cp -R` of the cache disk's Fonts) | copying the file into the running VM: glyph 68, Dictionary shows "Type a word to look up in..."; the new cache image itself was not made (cache4.img is read-only tonight) |
| Photos | not a bug: no library on a fresh ISO | - | with `PHOTOS_IMPORT` of the Desktop pictures the grid shows 4 photos |
| Memory Slot Utility | `[NSAlert runModal]` returns 0 after 0.00 s (probe of the same call; the process then ends with 0) | not fixed: window ordering | - |
| Books/Music/Podcasts/TV | the Welcome sheet is `beginSheet:`, not shown | not fixed: window ordering | - |
| Audio MIDI Setup | machine difference (the Mac VM has no audio device) | - | probe on both |
| Keychain Access | pearOS has no keychain files; the Mac has 158 roots, login and System keychains | not done: needs our own keychain-db writer and a roots keychain from the Mozilla bundle | - |

Other facts: after `dv14` the display name stays "Unknown Display" (CoreDisplay's info dictionary needs an IOKit display entry with an EDID); the system fonts list of CoreText (180 families) is the Mac's, so any app naming a font without a file draws boxes (Times and Georgia are the next ones to add to `fonts.sh`); the in-place reload of `darwinator` on a running desktop leaves the session unusable (daemons keep stale Mach state): test kernel changes on a clean boot (an image copy with the module written in).

Not merged to main: darwinator, d and iso branches (the ISO build and the Finder scenarios s01 s02 s36 s19 were not run: no build VM time and no second VM).  Merged: glyphs.

## Night pass of 2026-12-18 on ISO 37 (dv17): AppKit nibs, NSAlert, TextEdit ruler, Font Book, the whole apps main

Private VM: dv17.iso copy, cache4.img read-only, 8 GB, ssh 2250, virgl GPU, one VM.  Apps built from apps main (519155b) on the Mac VM through `macvm-turn` + `macvm-gpu-boot` (two sessions), run one by one as `alex`.  A test aid that is not in a repository: an exception spy (`objc_setExceptionPreprocessor` in a constructor logs every thrown exception with a stack; it works on pearOS, `DYLD_INSERT_LIBRARIES` and `__DATA,__interpose` do not: a dylib insert fails with "slice is not valid mach-o file").

### One root cause for TextEdit's ruler and for NSAlert: AppKit's nibs are not on the cache disk
* AppKit loads some windows from nibs inside its own bundle (`AppKit.framework/Resources/*.nib` and `Base.lproj/*.nib`, 41 files, about 1 MB).  macdeps `framework-resources.sh` brought only `*.car`, `Info.plist` and `Services.loctable`, so the nibs do not exist on pearOS.  NSBundle resolves AppKit's resources at `AppKit.framework/Resources` (a real directory on the image, filled by iso's `wsbsd_macdeps` for every file under `Versions/<letter>/Resources`, subdirectories included), so the earlier test that put the ruler nibs only under `Versions/C/Resources` of a running VM did not change anything: the look-up goes to the other directory.  With the files in both (what the rc script does for files of the cache disk) `NSBundle pathForResource:@"NSTextRulerAccessory" ofType:@"nib"` answers and `NSNib initWithNibNamed:` works.
* **TextEdit ruler**: `-[NSRulerView ...]` raised "Could not load nib for text ruler accessory view" (the SIGBUS in `class_createInstance` after the caught exception was not looked at further: it does not happen once the nib is found).  With the nibs the text view's first responder change works, the ruler and its accessory draw (603 x 505, `textedit-ruler-pearos.png`).
* **NSAlert**: `+[NSAlert new]` RETURNS NIL because `NSAlertPanel.nib` (top-level Resources) is missing.  Every message to the nil alert returns 0, so `[alert runModal]` "returned 0 after 0.00 s", `[alert window]` is nil, `beginSheetModalForWindow:` shows nothing (`attachedSheet` nil): this was never a modal-session or window-ordering fault.  Probes (kept in `~/.pear/tmp/n37/probe`): a plain `NSPanel` with `runModalForWindow:` shows (level 8, 300 x 152) and `beginSheet:` of a plain window shows its sheet, `+[NSAlert new]` printed `class nil`.  With the nibs, Memory Slot Utility shows its alert (260 x 218, caution icon, bold title, text, "Quit" button).  Finder's own panels (`FCConfirmPanel`, Go to Folder, CCPassword) were written around this nil and can use NSAlert again once the cache disk has the nibs.
* Fix: macdeps branch `fix/appkit-ruler-nibs` (376d916): `framework-resources.sh` brings every AppKit nib, `en.lproj/UserInterfaceSizing.plist` and the ruler loctables.  It takes effect when the cache disk is made again (cache4.img is read-only): until then the ISO has neither the ruler nor NSAlert.  apps branch `fix/textedit-ruler-nib` (00e2402): TextEdit uses the ruler only when the nib is found (`RulerWorks()`), so it neither crashes without the nibs nor stays without a ruler with them.  Not verified: that "Quit" is drawn right in the alert's button (the picture shows the label garbled: the alert's loctable, `NSAlertPanel.loctable`, was not brought) and the alert's second line spacing against the Mac.

### The Welcome sheets of Books, Music, Podcasts, TV
They show (482 x 600 over the 1024 x 698 window) with the glyph catalogue of glyphs main: the cause was the nil `person.2.fill` image (see above), not `beginSheet:`.  `beginSheet:` of a plain window works (probe: sheet 300 x 120 attached to its host).

### Font Book: window ordered in, content never drawn (not solved)
Bisected with variants of the program on the ISO VM: the window is blank (no WindowServer render window is ever made for it: `wswins` lists only the client window, the log has no "render context" for the 1000 x 650 window) as soon as the NSCollectionView has more than about 10 items.  With 0 or 10 items it draws; with 40, with the full list, with the tile font off, with no layer on the tile box, with no vertical scroller, with 30 x 30 tiles, without the split view controller and without the toolbar of the original program it does not (so these are not the cause; with no collection view at all, or 10 items, it draws).  No exception is thrown (the spy logs none).  The client sends the same message ids in both cases (`40002` commits, `30429`), 40002 count 228 against 124.  Next step: compare the contents of the commits (CA render server messages) of the 10 and the 40 items case in WindowServer `ca_scene.c`, or find which CA layer type of NSCollectionView the scene decoder drops.

### Run of all apps of apps main on ISO 37
Window within 60 s (the screen, the menu bar and the widgets are not counted): Activity Monitor 960 x 640, AirPort Utility 696 x 532, Pear Store 1138 x 699, Audio MIDI Setup 800 x 699, Books 1024 x 698 + sheet 482 x 600, Boot Camp Assistant 783 x 558, Calculator, Calendar 935 x 598, Calibration Assistant 620 x 370, Clock 1024 x 698, ColorPink Utility 590 x 481, Console, Contacts 931 x 438, Dictionary (boxes: Charter is not on the cache disk), Digital Color Meter 409 x 217, Disk Utility 1107 x 600, Display Calibrator 620 x 455, Freeform (Peeform) 879 x 691, Grapher, Home, Image Capture 800 x 480, Keychain Access 877 x 533 (empty list), Maps + sheet, Messages 640 x 663, Migration Assistant 800 x 600, Music + sheet, News, Notes, Paired Devices, Passwords 900 x 530, PearScript Utility, Phone 640 x 647, Photo Booth, Photos 1200 x 699, Podcasts + sheet, Reminders, Script Editor, Stickies, Stocks, System Information, Terminal 867 x 452, TextEdit, Ticket Viewer, Tips, TV + sheet, Voice Memos, Weather.  No window within 60 to 150 s: Archive Utility (an agent), Automator Installer and Disk Image Mounter (exit without a file), FindIt, Pames (Games), Journal, Mail, QuickTime Player, Shortcuts (not looked at; Journal needed about a minute on the loaded VM in an earlier run).  Font Book: blank (above).  Chess: the build did not finish.  The site list (`ON_PEAROS`) got AirPort Utility, App Store, Boot Camp Assistant, Calibration Assistant, Clock, ColorSync Utility, Contacts, Display Calibrator, Freeform, Messages, Migration Assistant, Passwords, Phone and Photos (web f2ac809b: 55 apps "Runs on pearOS").  Not added: Memory Slot Utility and the TextEdit ruler picture (their fix is on the cache disk, not in ISO 37), Dictionary, Font Book.
Pictures: `~/.pear/pics/apps/<app>-pearos.png` and `-pearos-full.png`, rows in `INDEX.md`.

### Notes
* Keychain Access: the list stays empty because pearOS has no keychain files (as above).  Digital Color Meter: "Unknown Display" (no EDID in the IOKit display entry).
* A window of a program that is killed while its window has no render window (Font Book) stays in WindowServer as an empty outline until the next boot ("release" of a window without a render context is skipped): seen in the pictures taken after a Font Book run.

## Cache5 night of 2026-12-18: a new cache disk, the Font Book root cause, four more apps
Private ISO VM (dv17 = ISO 37, virgl GPU, ssh 2262, `cache5.img` read-only), one pearOS VM, shut down at the end.

### cache5.img
`~/.pear/isotest/cache5.img` (7038042112 bytes, read-only, sha256 `0cf665b068261f26cdd0e7af28330220ac6e3de69b0e37e36a3f54056ce1956f`) = a byte copy of cache4 plus: AppKit's nibs (`NSAlertPanel.nib`, `NSDocumentNonModalAlertView.nib`, `NSLocalWindowSharingWindowController.nib`, `_NSSuggestionsMenuViewController.nib` in `Resources`, 37 more in `Resources/Base.lproj` among them `NSTextRulerAccessory.nib`, the font, colour, find, save, progress panels), `en.lproj/UserInterfaceSizing.plist`, 37 loctables of those nibs (the ruler's too), and 43 more font files: 36 in Supplemental (Arial, Arial Black, Arial Narrow, Times New Roman, Georgia, Courier New, Verdana, Trebuchet MS, Tahoma, Baskerville, Didot, Hoefler Text; Charter was already there) and 7 in `Fonts`: Times, Courier, Helvetica Neue, New York, Palatino, Optima.  27.6 MB are free on it.  Made from the Mac VM (`macvm-turn` + `macvm-gpu-boot`, snapshot, ssh port of that VM in a copy of the scripts), with macdeps main 4484e47 (`framework-resources.sh` now also brings the loctable of every nib; `fonts.sh` the families above) and `mcopy -s -o`; recipe in the macdeps README.  There is no `NSAlertPanel.loctable` on the Mac either (the Mac's AppKit has loctables only for the panels that have more text), so "bring NSAlertPanel.loctable" has nothing to bring: the alert's own button label is drawn narrow (see not verified).
Checked on the VM with that disk: TextEdit draws the ruler (cmd-R), Memory Slot Utility shows its alert ("Memory Slot Utility is not intended to run on this system."), Dictionary shows "Type a word to look up in..." in Charter (no boxes), Books, Music, Podcasts and TV show their Welcome sheets.  Finder e2e on that disk and the unchanged ISO: s01, s02 pass; s36 passed (24/24) in one run and not in another, s19 failed in its first run (the Control Center's switch took three clicks and the dark mode came late) and s20 failed after it; after a rerun of s20 alone 23/23; s19 passed on the fixed stack below.  cache4 passed the same five (s20 22/23 "the panel draws the picture itself"), so the two disks do not differ except that s19 and s36 are sensitive to the timing of the Control Center and of the window manager after a start; no check differs because of the disk.

### Font Book blank: root cause (darwinator), fixed
The window was blank because **the commit that makes the window never reached the render server**: darwinator's `mach_msg` send refused a message with more than 64 port descriptors (`KMSG_MAXCARRY`, `MACH_SEND_INVALID_DATA`, dmesg: `Font Book[pid]: message id 0x9c45 to the name 0x5603: invalid data (64 port descriptors, 2 out-of-line, 1052 bytes), the message is dropped`).  A CoreAnimation commit carries one memory entry (a port descriptor) for each image of its layer tree; the grid of Font Book has about 4 images per tile plus 13 for the window: 10 tiles give 54 ports (sent), 12 or more give 65 or more (dropped).  That is exactly the "10 draws, 40 does not".  The commit that is dropped is the first one with the root layer (`set root`, op 7); the later commits of that context come (44 and 7842 byte streams) but the render server has no root for it, so WindowServer never makes the render window (`ca_show` is never called for the context: `WindowServer.log` has `render context N` for the four title bar windows and not for the 1000 x 650 one).  How it was found: `WSD_CA_*`/`CA_DEBUG` through `/var/run/wsbsd/wsd.env` showed that the context had commits and no `root layer`; the message numbers of the out-of-line data had a gap where the main commit should be; dtrace on `fbt::darwin_mach_msg2:return` (kr in `curthread->td_uretoff.tdu_retval[0]`) showed `id 9c45 size 1052 ... retval 1000000c` for it; the kernel log named the limit.  No exception, nothing in the stub's log.
Fix (merged): darwinator main `4c61cbc` (a message is allocated bigger when it has more port descriptors: `carry[]` is the last member and `maxcarry` its length; the bound is 8192 descriptors, as sanity), test `tests/c/portmany.c` (64, 65, 200, 1500 descriptors arrive complete, 8193 are refused; fails on the old module, passes on the new one on the build VM; run by `tests/run.sh` when `ld64.lld` is there) and d main `606134a` (carender-stub's receive buffer 16 kB -> 128 kB: a message with more than about 1300 port descriptors stays queued for ever with MACH_RCV_LARGE).  Not merged: WindowServer branch `fix/ca-many-ports` (`port_desc[]` of `ca_scene.c` held 256 descriptors; 8192 now, unit test passes, not run on the VM: the window server was not rebuilt for this test).  Verified on the VM with the new module and stub swapped in the running system (`kldunload`/`kldload` with the desktop stopped and started again; coreaudiod must be killed first, it holds the module): Font Book with 40 families and with all 528 typefaces draws (render window 1000 x 650, grid, sidebar, toolbar; the fonts that the cache disk does not hold are LastResort boxes, as it must be), `dmesg` has no new `invalid data`.  e2e on that stack: s01, s02, s19, s20 pass; s36 failed 3 checks in the run that came right after the restart of the desktop (Window > Fill, Left, Top did not resize) and passes 24/24 in a rerun.
Other apps are probably affected by the same limit when their window has more than about 60 images in one commit (Photos' grid, Notes with many rows): the next ISO has the fix.

### Apps with no window in 60 to 150 s
| app | what it does on pearOS | root cause | fix |
|---|---|---|---|
| FindIt (FindMy) | died with `NSInvalidArgumentException: Invalid parameter not satisfying: image != nil` (an uncaught exception in `applicationDidFinishLaunching:`; the abort is `-[NSException(HIServices) hashString]: callStackReturnAddresses` assertion) | `+[NSImage imageWithSystemSymbolName:]` returned nil for `view.3d` (and `map`) in the toolbar buttons | glyphs `fd7c69f` (own drawings `view.3d`, `map`), apps `15b6396` (`pearSymbol:`); window 1024 x 699 with the People tab and "Sign In" |
| Pames (Games) | same exception in `-[GMApp badge:frame:size:]` | `gamecontroller.fill`, `person.2.circle`, `star.square.on.square` | glyphs (drawn), apps; window 1200 x 699 with the Welcome sheet |
| Mail | `NSInvalidArgumentException: attempt to insert nil object` (array literal of toolbar images) | `arrowshape.turn.up.left`, `.left.2`, `.right`, `xmark.bin`, `archivebox`, `paperplane` | glyphs, apps; window 896 x 560 with the Add Account sheet 470 x 416 |
| Shortcuts | same `image != nil` | `gearshape.fill` (alias of `gearshape`), `square.stack.3d.up.fill` | glyphs, apps; window 1000 x 630, "No Shortcuts" |
| Archive Utility | alive, no window, no exception | none: the Mac's original behaves the same (Mac VM: `open -a` on `Archive Utility.app`, alive after 600 s, no window) | none |
| Automator Installer | exits at once | none: the Mac's original exits within 8 s with no document (Mac VM) | none |
| Disk Image Mounter | exits after 3 s | the Mac's original stays alive without a window (alive after 88 s, no window; a second run could not be launched) | not changed: no window either way |
| QuickTime Player | not looked at | needs AVFoundation (not on pearOS) | note only |
| Journal | skipped (another agent writes its window) | | |
The exception spy of the night before (`objc_setExceptionPreprocessor`, `probe/spy.m`) is compiled into the programs; the new `pearSymbol:` logs the missing names (`pearSymbol: the glyph catalog has no symbol named 'map'`), which is how the last three (`map`, `archivebox`, `paperplane`) were found.  The catalogue has 286 names now (glyphs main).  The glyph drawings are ours and plain; the new catalogue was put over `/usr/share/pearos/glyphs` with a nullfs mount for the pictures: the ISO has them after its next build.
Pictures: `~/.pear/pics/apps/{pames,findit,mail,shortcuts,fontbook,dictionary,textedit-ruler,memoryslotutility}-pearos(.png|-full.png)` and `{books,music,podcasts,tv}-sheet-pearos-full.png`; the site's `ON_PEAROS` has Dictionary, Font Book, FindMy, Games, Mail, Shortcuts.

### Not verified
Launch through the Dock or Launch Services; typing and clicks in the new windows; the WindowServer branch (see above); the new modules on an ISO (they were swapped into the running system: a clean boot of an ISO with them is the owner's build); the alert's button label ("Quit") is drawn narrow and unreadable on pearOS in Memory Slot Utility (not investigated); the fixed e2e is one run of s01 s02 s36 s19 s20 plus reruns of s36 and s19/s20 (the flakiness of s19 and s36 after a desktop start is older than tonight).

## Apps pass of 2026-12-18 (evening): the apps written since 2026-12-18 on ISO 38
Own VM: dv18.iso + cache5.img, snapshot, 8 GB, virgl GL without the GL lock of the other VM, ssh 2226, vnc :11.  Mach-O from apps main edb6ca1 built on the Mac VM (one `macvm-turn` job, 51 folders, all rc=0 in 9 min, Chess included), copied to `/Users/alex/Applications/new`, each started alone as `alex`, window within 70 s, `wswins` + `wsshot`.  Pictures `<app>-pearos(.png|-full.png)` in `~/.pear/pics/apps`.

| app | runs | cause / note | fix | needs |
|---|---|---|---|---|
| Accessibility Tutorial, AddPrinter, Apple Diagnostics, Batteries, Bluetooth File Exchange, Certificate Assistant, Cinematic Framing and Continuity Capture onboarding, Desk View, Directory Utility, DVD Player, Enhanced Logging, Expansion Slot Utility, Memory Slot Utility, FaceTime (FakeTime), Feedback Assistant, Find Input Code, Folder Actions Setup, HanjaTool, KoreanIM, Journal, Magnifier, Panel Editor, Phone Mirroring, Xcode Previews, Print Center, Pro Display Calibrator, Screen Sharing, Screen Time, Setup Assistant, Stage Manager onboarding, WidgetKit Simulator, Workout alert, Automator stub alert, FindIt, Pafari (shell) | yes | none | none | nothing |
| Erase Assistant | yes | `exclamationmark.triangle.fill` not in the glyph catalogue: nil image, window never ordered in (same cause as the first pass) | glyphs main efbcfb8 (44 drawings + 3 aliases: every name the apps ask for) | ISO (catalogue is generated at build) |
| Summary Service | yes | `NSUpdateDynamicServices` runs `/System/Library/CoreServices/pbs -update` (NSTask): file missing, exception in applicationDidFinishLaunching, process ends | iso main 5407336 (link to `/usr/libexec/pearos/pbs`) | ISO |
| Automator | window, dies after 6 s without the fix; with it stays | `-[AMWorkflowView drawRect:]` builds a dictionary from a resource of Automator.framework that is not on the cache disk (nil object, exception in the draw cycle, abort) | macdeps main 28ecf85 (brings the framework's Assets.car, nibs, images, loctables, 7 MB); tested by copying them into the running VM | new cache disk |
| Installer, QuickTime Player, Quick Look Simulator, Preview (mac build) | no window | `NSOpenPanel runModal` at start: the panel is the ViewBridge service `com.apple.view-bridge` (`Connection invalid`); same layer as DESKTOP-SERVICES.md row 3 | not done | Open/Save panel service |
| Chess | no | RSS grows 68 MB/s until the kernel kills it (`failed to reclaim memory`), no window; `IOSurfaceSharedEventAddEventListener failed`; cause not found | none | open |
| Automator Installer, DiskImageMounter, Archive Utility | no window | same as the original (exit / agent), see the 2026-12-18 table above | none | |
| Kerberos menu extra, screencapture UI | alive; menu bar item / toolbar overlay, not a normal window; not compared | | | |

Differences seen against the Mac pictures (not fixed): the default (blue) button title is drawn narrow and unreadable in alerts ("Quit" of Memory Slot / Expansion Slot Utility, "Add" of HanjaTool; the same known item as in the cache5 night); Kana Palette draws boxes (no Japanese font on the cache disk); Apple Diagnostics' Terms text is empty (the text is Apple's resource, `T()` reads it from the original's bundle); Find My has no map (MapKit tiles); Erase Assistant's window has square corners and no material (a layer mask on an NSVisualEffectView is not applied).  Test aids kept in `~/.pear/appsvm` and `~/.pear/tmp/ap19` (runner, exception/signal spy with dladdr stacks, which names the frames: `ipsw dyld a2s` against `~/.pear/dsc` does NOT match the cache on the VM, do not use it for pearOS addresses).  Not verified: Launch Services / Dock start, clicks and typing, apps after the first picture, visual comparison of Screen Sharing, Screen Time, Setup Assistant, Stage Manager, Widget Simulator, Workout alert, Magnifier, Panel Editor, Phone Mirroring, Xcode Previews, Print Center, Pro Display Calibrator (window opened and sized as the Mac).


## Terminal at login (ISO 40 / 42 regression) and a check of dv22 (2026-12-19)
**Cause:** `d/bsd/launchd/agents/com.wsbsd.Terminal.plist` (RunAtLoad, program `/System/Applications/Utilities/Terminal.app/Contents/MacOS/Terminal`) is installed into `/System/Library/LaunchAgents` of the image; the session launchd log says `launchd: started com.wsbsd.Terminal`.  Until ISO 39 that path held no runnable Mach-O program, since ISO 40 `apps-loop.sh` puts the Mach-O Terminal there, so the agent really starts it: a Terminal window at login, and (when it takes the front) the menu bar says Terminal instead of Finder.  Fix: d main 3b790fc removes the agent (a Mac opens no Terminal at login).  Checked on dv22: the launchd log of the session lists the three agents, Terminal's pid is the agent's child; in this boot the menu bar still said Finder with the Terminal open (the front app depends on timing: the e2e saw Terminal in front).  The fixed image was not booted.

**dv22 sanity (darwinator branch `fix/csops-entitlements-einval`: csops, tmpfs, nullfs):** desktop files listed with their names; a new Finder window (Recents, 19 items) and Documents list correctly; Cmd-Shift-N made `~/Documents/untitled folder` (checked in the guest with `ls`).  No `died of signal` and no panic in dmesg.  One visible problem: in the first screenshot after the boot the type icons were blank (folders, Archive.zip, Report.pdf, .md/.css/.html, the last Dock items and the trash); with the IconServices store emptied and `iconservicesd`/Finder restarted they were all there, so it is a stale negative cache (the same effect as in dv20), not the file system; whether the kernel branch makes the race likelier is not known (dv20 did not show it at first boot).

**Open panel on dv22:** `openpanel2` (tests/webkit/calayerhost) still gets `nil` from `+[NSOpenPanel openPanel]`.  The two csops lines ("Unable to obtain entitlements", "missing the User Selected File Read entitlement") are gone, the refusal is now `Unable to display open panel (NSXPCSharedListenerErrorDomain Code=2)` plus `failed to lookup endpoint for mach service com.apple.windowserver.remote-view-events` and `BKHIDEventDeliveryManager`: the jobs for `com.apple.appkit.xpc.openAndSavePanelService` and `hid-services` (`d` branches `feat/openpanel-service`, `feat/hid-services`) are not in the image (the jobs directory has only `com.apple.ViewBridgeAuxiliary`).  Installer, QuickTime Player, Preview: still no window (Installer exits, `com.apple.view-bridge` "Connection invalid").

## Dock tiles and launch paths on ISO 43 (dv23.iso + cache5.img, own VM ssh 2226, 2026-12-19)
Real clicks over VNC on every tile of the default Dock (pictures and logs in `~/.pear/apps39/dock43`, scripts `tile.sh`, `alltiles.sh`).  The Dock opens a tile with `LSOpenCFURLRef` (Apple's LaunchServices in the cache) -> the request goes to our `runningboardd`, which forks the program (`spawn_application`, parent pid = runningboardd); the Dock then posts `com.wsbsd.dock.reopen` for the Finder.  The old GNUstep `open` script is NOT on this path (it never refused a Dock click).

| tile | starts | window after | running dot | notes |
|---|---|---|---|---|
| Finder | running | - | yes | |
| Apps | no | - | no | `Apps.app` is the LSUIElement launcher: it exits at once (launchers README: not effective on pearOS) |
| Messages | yes | 8-15 s | yes | |
| Mail | yes | 3-8 s | yes | |
| Maps | yes | 3-8 s | yes | |
| Photos | yes | 3-8 s | yes | |
| FaceTime | NO | - | no | `/System/Applications/FaceTime.app` is the Mac's skeleton without a program (the app we ship is `FakeTime.app`, id com.apple.FaceTime); bounce 30 s.  Fix: apps feat/open-tool 16312e8 (tile path = FakeTime.app); launching FakeTime.app through Launch Services works |
| Phone | yes (second click; the first came while the Dock restarted) | < 3 s | yes | |
| Calendar | yes | < 3 s | yes | |
| Contacts | yes | < 3 s | yes | |
| Reminders | yes | < 3 s | yes | |
| Notes | yes | < 3 s | yes | |
| TV | yes | < 3 s | yes | |
| Music | yes | < 3 s | yes | |
| Games | NO | - | no | skeleton again; we ship `Pames.app` (com.apple.games): same fix |
| App Store | NO | - | no | skeleton; we ship `Pear Store.app` (com.apple.AppStore): same fix |
| System Settings | NO | - | no | the skeleton has an empty `Contents/MacOS`; `Settings.app` (`/usr/libexec/pearos/Settings.app`, its own section of iso/build.sh) is `absent` in apps-built.txt of this image: not built in ISO 43 |
| folder, Trash | tiles only (they open Finder windows) | | | not clicked |
| Safari | no tile | | | the default plist names `/System/Cryptexes/App/System/Applications/Safari.app`; that path does not exist, so the Dock draws no tile (19 tiles + the 2 stacks; the Dock log says 20).  Pafari (id com.apple.Safari) makes a tile with a BLANK icon while it runs |

**Second click** on a running tile starts nothing new (one process) but does NOT bring its window to the front (Messages under Music stayed behind; the Finder reopen notification only helps the Finder).  The menu bar kept saying Finder after Dock launches (it changes only for a program started with `open`).  **Dock restart:** after FaceTime's second click the Dock logged `no icon from IconServices for 20 s ... restarting (1 of 3)` and came back with blank tiles for Reminders..Settings (stale negative IconServices answers, as in dv20/22); iconservicesagent itself never died (pid unchanged).  `pkill -x APP` does not kill these programs (use kill -9).

### `open` and the launch paths
The image's `/usr/local/bin/open` is the old GNUstep script.  New: `LaunchServices/opentool/open.c` (LaunchServices main 9a93d26, README there), iso fix/dock-open-textedit 4a431fe installs it as `/usr/bin/open` (not merged: needs an ISO build).  Tested on the VM as `alex`:

| call | result |
|---|---|
| `open -b com.apple.calculator`, `open -a Calculator`, `open /System/Applications/X.app`, `open -a Pafari` (starts Pafari, window "Start Page", its tile appears), `open -a TextEdit` | the program starts (parent runningboardd) |
| `open -b com.apple.nonexistent`, `-a Nonexistent`, `/nonexistent.txt` | the Mac's messages, exit 1 |
| `open file.txt`, `open file.png`, `open https://pearos.xyz/bsd` | -10814: no application knows how to open it |
| `open -a TextEdit file.txt` | TextEdit starts untitled; the file is not delivered |
| every launch | the client prints -600 and exits 1 although the program started |

Causes (not fixed): (1) lsd writes Bundle records only: no Claim/Type bindings (`LaunchServices/lsd/apps.m`: "Claims, types and services are not written yet"), so there is no default application for a type or URL scheme; the claim layout is not decoded (research LAUNCHSERVICES-WIRE.md 5.14: fields w0..w9) and needs rea/Ghidra.  A handler preference (`LSHandlers` in com.apple.launchservices.secure.plist) did not change the answer.  (2) the client library returns -600 at once after the launch (0.6 s, the program has not checked in): launchservicesd has no record for a launched pid before its check-in (610/597 pending launch not implemented).  (3) no route for the 'odoc' Apple event (appleeventsd only answers the check-in), so a launch with a document delivers nothing.  Finder double-click on a .txt: Launch Services -10814 and -600, so the Finder's fallback starts the TextEdit executable with the path as argument: TextEdit opens (an untitled window, a 260 x 208 remote-panel placeholder, the file is NOT opened); the first attempt also left a second TextEdit started through runningboardd.  Preview (.png/.pdf) was not double-clicked.

### Opening files and URLs through Launch Services (2026-12-19, own VM ssh 2227: dv23.iso + cache5.img, lsd / launchservicesd / appleeventsd / open of the branches below on top)
Branches: LaunchServices `feature/claims` (lsd/claims.m, launchservicesd 600, open -a), d `feature/ae-launch` (appleeventsd 700), research `docs/claims-record` (record layout and evidence: LAUNCHSERVICES-WIRE.md 5.14b, 6.6b).  Needs an ISO rebuild of: LaunchServices (lsd, launchservicesd, open), d (appleeventsd).  The three causes found above are fixed:
1. **Claim records** (lsd): layout read from a macOS 26.7.2 store (`lsregister -dump` + the csstore file, 675 claims decoded) and three probe applications; ours equal field by field (`test/claims_check.py`, CI job `lsd-seeding`).  `LSCopyDefaultApplicationURLForURL`: `.txt` -> TextEdit, https -> the browser; `NSURLTypeIdentifierKey` public.plain-text.  `open file.txt` no longer answers -10814.
2. **-600 after a launch**: not a missing record of the caller (the Mac's daemon answers 360 for a never-checked-in pid ASN with `success false`, too, and our C `open` run on the Mac VM works) but the reply to command 600: the daemon read the launched pid as int64, the client sends a uint64, so it answered -600.  Now the record of the launched process is made from the client's info (probed on the Mac with a child process) and the application's check-in keeps the ASN.  `open` exits 0.
3. **'odoc'**: Apple's AE.framework in `open` (and in the Finder's NSWorkspace) announces the launched process to appleeventsd with command 700, looks it up with 300 and sends `odoc` to its port; our daemon answered 700 by cancelling the connection.  Now it records the process, holds the lookup until the process has checked in, and answers `supressOAPP` in its check-in reply.  (The Mac's daemon hands out "hinted ports" instead; not implemented, README of appleeventsd.)

| call (as alex) | result |
|---|---|
| `open o2.txt` | TextEdit starts and receives the open request (alert: see below) |
| `open -a TextEdit o2.txt`, `open -b com.apple.TextEdit o2.txt` | same, exit 0 |
| `open -b com.apple.calculator` | Calculator starts, exit 0 (was -600) |
| `open -a Preview Desktop/photo.png` | Preview opens a window "photo.png" with the picture (`~/.pear/pics/openfile-pearos-preview.png`) |
| `open https://pearos.xyz/bsd` | Pafari starts (default for https), exit 0 |
| `open p.png` | the browser (Pafari declares png by extension with rank Default; the Mac's Safari ranks it lower and Preview has `LSIsAppleDefaultForType`): the plists of Pafari / Preview in apps need Apple's ranks and keys |
| `open nonexistent.txt` | the Mac's message, exit 1 |
| Finder double-click Report.pdf | Preview shows Report.pdf (`openfile-pearos-finder-dclick-pdf.png`); Welcome.txt -> TextEdit; photo.png -> Pafari |

**TextEdit still shows "The document "o2.txt" could not be opened"** (`openfile-pearos-textedit-delivered-open-fails.png`: the open request arrives, the document does not open).  Not Launch Services: a test program (NSDocumentController `makeDocumentWithContentsOfURL:` ok, `openDocumentWithContentsOfURL:` NSCocoaErrorDomain 256) and a plain `NSFileCoordinator coordinateReadingItemAtURL:` both fail the same way: `com.apple.FileCoordination` (NSFileCoordinator) is not served (`d/darwin/filecoordinationd` has only `com.apple.ProgressReporting`).  The next piece of work for opening documents in NSDocument applications.

### TextEdit, Keyboard Setup Assistant, desktop
TextEdit (Mach-O, `/usr/local/bin/TextEdit-gnustep` STILL IN dv23: `iso/build.sh` copies the whole of the build machine's `/usr/local/bin`; stale file; iso 4a431fe/ba18fd6 removes it from the root): window, typing works ("Hello pearOS 123", title "Untitled - Edited"), Cmd-S shows no save panel (open panel agent's work).  Keyboard Setup Assistant: starts, window 800 x 632 at 240,99, but the program in the image is an ELF (the GNUstep build; the Mach-O of apps aa4496a is not in ISO 43); pictures `~/.pear/pics/apps/keyboardsetupassistant-pearos{,-full}.png`, row added to the site.  Boot: no Terminal window, menu bar Finder, Dock icons real; desktop type icons (folders, zip, pdf) were blank in the first screenshot and fine after a while.

ISO/rebuild needs: LaunchServices (open), iso (/usr/bin/open, stale TextEdit-gnustep), apps (dock-cocoa default plist), and Settings.app does not build in the ISO build (section absent).

### Follow-up (same day): System Settings, the three renamed tiles, fronting, Dock restart
- **System Settings was never in an ISO built from main.** `iso/apps-loop.sh` skipped `settings-cocoa` ("made by its own section of build.sh") but `build.sh` has no section for it (`git log -S` finds none), so apps-built.txt said `absent`.  Reproduced on the build VM (settings-cocoa alone, tree like the CCW of build.sh): (1) `build-bsd.sh` reads `$P/LaunchServices/settings/SPRegistry.m` and the CCW tree had no LaunchServices link; (2) `SDK/include/Cocoa/Cocoa.h` did `include_next` of a header only in `SDK/include-macho` (added first now); (3) the sidebar rewrite added SSUI.m and SSPanes.m but the script compiled only main.m: the link passed (`-undefined dynamic_lookup`) and the program died at start with `symbol not found in flat namespace '_SSAsset'`; (4) the open CoreAudio/IOKit headers lack `kAudioDevicePropertyScopeInput/Output` (= kAudioObjectPropertyScope..), `kAudioDevicePropertyStreams` ('stm#') and `kDisplayModeSafeFlag` (0x1).  Fixed in apps main 0f54ed1 (+ bsd.manifest: MACPATH /System/Applications) and iso main 4ab093b (apps-loop no longer skips it, CCW links LaunchServices).  Verified: built on the build VM, binary put into a dv23 VM bundle and started: window 723 x 625 (General pane) 30 s after the start.  NOT verified: the Dock click itself (the VM's lsd had registered the skeleton with an empty MacOS directory, so LS started the directory; a rebuilt ISO has the program at boot).
- **FaceTime / Games / App Store skeletons.** `apps-loop.sh` removes `/System/Applications/FaceTime.app` etc. from the image root, but at boot `wsbsd_macdeps` links every file of the cache disk's `/System/Applications` that the image lacks into `/tmp/big/apps`, which brings the Mac's skeleton back (Info.plist, resources, no program).  Now apps-loop writes `/usr/share/pearos/apps-replaced.txt` and macdeps skips those bundles (iso 4ab093b; dry run on the VM: 9 skeleton files of the three dropped, the other 220 kept).  The Dock default plist points at FakeTime / Pames / Pear Store anyway (apps 16312e8, merged).
- **`open` hook** builds on the build VM (LaunchServices build-bsd.sh: lsd, launchservicesd, settingspanes, opentool/open all link).  `/usr/local/bin/open` (old script) stays; the new tool is `/usr/bin/open`.  Merged (iso 4a431fe, LaunchServices 9a93d26).
- **Fronting on launch / menu bar.** The menu bar owner is the application launchservicesd has as front (set from the window server's front-socket and 910).  An app comes to the front only when it activates itself (`NSApp activateIgnoringOtherApps` -> SLSSetFrontProcessWithInfo, which the window server serves): TextEdit does (menu bar says TextEdit after `open -a TextEdit`), Messages, Calculator and the other apps do not, and on the Mac Launch Services sends them the bring-forward request after the launch.  That post-launch step never runs on pearOS because the client library fails first with -600.  Measured with `/var/run/pearos-lsd-log`: after 331 (running application of the path, answered with asn 57358) the client sends command 360 with `restrictto LSASN` for asn **4294977997 = 0x1_00000000 | pid of the caller (the open tool)**; launchservicesd answers `success false` (it has no record for the caller: a command line tool never checked in), and the call returns -600 even for an application that is already running.  This is the -600 item (LaunchServices agent); a second click on a running tile and fronting depend on it.  Not fixed here.
- **Dock restart.** `DockIconsFailed` restarted the Dock when failures lasted 20 s with no answer in between: one tile that never gets an icon is enough (nothing else asks, so no answer resets the timer).  Likely cause on ISO 43: the FaceTime tile (a bundle without a program).  Branch apps fix/dock-icon-restart: restart only when two or more different tiles failed.  Not verified (built on the build VM only; which tile failed was not logged: DOCK_LOG=1 would show it).

## File coordination, NSDocument opens, default-app ranks (2026-12-19, own VM ssh 2228: dv23.iso + cache5.img)

Goal: `open file.txt` and a Finder double-click open the document in TextEdit; `open photo.png` starts Preview, not Pafari.  Result on the VM: both work (pictures `~/.pear/pics/openfile-pearos-textedit.png`, `openfile-pearos-preview-png.png`).  Branches (all merged to main after the VM run): d `feat/filecoordination` (filecoordinationd), darwinator `fix/attr-objpermanentid`, apps `fix/default-app-ranks` (Info.plists), tests `feat/filecoordination-tests`.

### What Apple's filecoordinationd is (Ghidra, macOS 26.7.2, `/usr/sbin/filecoordinationd`, Foundation-5026.6.7.5)
- Job `/System/Library/LaunchDaemons/com.apple.FileCoordination.plist` (label `com.apple.FileCoordination`, root, on demand, `MachServices`: `com.apple.FileCoordination`, `com.apple.ProgressReporting`, `com.apple.FileCoordination.kernel.ipc` = `HostSpecialPort` 30; jetsam 30 MB).  The daemon is 160 KB of glue (`FCMain.o`).  Its entry point is, in order: `+[NSError _setFileNameLocalizationEnabled:NO]`; `NSXPCListener initWithMachServiceName:@"com.apple.FileCoordination"`, `_setQueue:` main queue; `mainArbiter = [[NSFileAccessArbiter alloc] initWithQueue:mainQueue isSubarbiter:NO listener:l]`; `l.delegate = mainArbiter`; `[l resume]`; a second `NSXPCListener` for `com.apple.ProgressReporting` whose delegate is `[[NSProgressRegistrar alloc] initWithQueue:mainQueue rootFileAccessNode:[mainArbiter rootNode]]`; then the MIG server of the kernel port (`vfs_nspace_server`: the dataless-file "nspace" resolver, "filecoordinationd is unable to mark itself as an nspace resolver" when it fails) and `dispatch_main()`.  All the arbitration (claims, conflicts, presenters) is in Foundation (`NSFileAccessArbiter`, `NSFileAccessClaim`, `NSFileAccessNode`, `NSFilePresenterProxy` ...), not in the daemon.
- The wire is NSXPC with Foundation's own protocols (dumped with the runtime on the Mac): `NSFileAccessArbiterXPCInterface <NSFileAccessArbiter>` (`startArbitratingWithReply:`, `prepareToArbitrateForURLs:`, `grantAccessClaim:withReply:`, `grantSubarbitrationClaim:withServer:reply:`, `revokeAccessClaimForID:`, `addPresenter:withID:fileURL:lastPresentedItemEventIdentifier:ubiquityAttributes:options:responses:`, `removePresenterWithID:`, `addProvider:...`, `writerWithPurposeID:didMoveItemAtURL:toURL:withFSID:andFileID:`, `_requestSandboxExtensionForPath:primaryPath:completionHandler:` ...), the presenter side `NSFilePresenterXPCInterface` (`relinquishToReadingClaimWithID:options:purposeID:completionHandler:`, `relinquishToWritingClaimWithID:...`, `reacquireFrom...`, `accommodateDeletionOfSubitemAtURL:...`, `observeChangeWithSubitemURL:`, `observeMoveToURL:...`), `NSFileProviderXPCInterface`.
- **Ours** (`d/darwin/filecoordinationd`): the same entry sequence with the Foundation of the cache disk (no protocol of our own, nothing to keep in step: Apple's client and Apple's arbiter are both Foundation).  `FC_LOG=1` logs the clients.  Our own progress registry stays as the fallback (and `filecoordinationd SERVICE` for the Dock tests).  Job plist now lists both names.  Left out: `com.apple.FileCoordination.kernel.ipc` and the nspace resolver (needs kernel support).

### Test (tests `filecoordination/fctest`: 21 checks, NSFileCoordinator read / write / read+write / move / delete / nested / concurrent readers / writer excludes reader / presenters (subitem change, relinquish to reader and writer, own presenter, a second process, accommodate deletion) / the async `NSFileAccessIntent` API / reading options / `prepareForReading`)
- Mac VM, Apple's daemon: 21 of 21.  Mac VM, Apple's Foundation client against OUR daemon (job `com.pearos.t.fcd` in the system domain, the Mac's job booted out): 21 of 21 (the 5 added checks were run against Apple's daemon only; ours ran the first 16, all ok).  When the daemon is not reachable the client falls back to an in-process arbiter: the cross-process checks fail, the rest passes (a first run of ours had no daemon up and showed exactly that).
- pearOS VM (ISO daemon, no `com.apple.FileCoordination`): 15 of 16 failed with NSCocoaErrorDomain 256 / 512 (the reported error).  With ours (job by hand: `/usr/libexec/pearos` replaced by a writable nullfs copy holding the new daemons, `service wsbsd_macstack onerestart`, the old orphans killed): 19 of 21 pass.  **Open: `presentedSubitemDidChangeAtURL:` / `presentedSubitemDidAppearAtURL:` never arrive on pearOS** (events empty; the relinquish / accommodate callbacks do), so a presenter does not hear of another process's write.  Not investigated further (suspect: the change detection after a writer's claim compares attributes that darwinator does not give, as the generation count `ATTR_CMN_GEN_COUNT`, or needs fseventsd, which pearOS has not).

### The real cause of "The document could not be opened" was not the daemon
TextEdit never connected to the arbiter (`FC_LOG`).  Bisected with a copy of TextEdit.app whose program is `tests/filecoordination/docapp` (Info.plist kept): `NSDocumentController` finds the document class, `readFromURL:` runs, then **`-[NSFileWrapper regularFileContents]` of a lazy wrapper (options 0, WithoutMapping: what NSDocument's default read makes) is empty on pearOS**; `NSFileWrapperReadingImmediate`, `NSData`, `read(2)` and `mmap` all give the bytes (`tests/filecoordination/wtest`).  A lazy wrapper keeps a file reference URL: `fileReferenceURL` on pearOS was `file:///.file/id=6571367.683` and `filePathURL` nil, on the Mac `.../id=6571367.2196641` and the path (`refurl`).  Foundation asks `getattrlist` for **`ATTR_CMN_OBJPERMANENTID` (0x40)**; darwinator answered EINVAL (`attrids` probe prints every id attribute, FILEID / OBJID / PARENTID were fine).  Fix: darwinator `getattrlist` answers 0x40 as OBJID (objno, generation), and records the path for `fsgetpath` as for OBJID (src/syscalls_event.c; check in tests/c/syscalls.c).  Not changed: `open("/.file/id=VOL.ID")` is ENOENT on pearOS and ENOTDIR (20) on the Mac too: Foundation goes through `fsgetpath`.
- Also seen, not fixed: the alert text shows `\U201C` / `\U201D` literally (a `.strings` escape CFString does not decode in that path), and `NSURLLocalizedTypeDescriptionKey` of a .txt is `NSStringPboardType` (the Mac: "Plain Text Document").

### Default applications (ranks)
Safari's own plist on the Mac (`/System/Cryptexes/App/System/Applications/Safari.app`, 26.6.2): its image and text types are `LSHandlerRank Alternate` (png, jpg, gif, tiff, svg, webp, heic, avif, jxl, ico, pdf, txt, css, js), its own types `Default`, and `LSIsAppleDefaultForType` / `...ForScheme` true for html, webarchive, url, http / https.  Preview's (`/System/Applications/Preview.app`): no `LSHandlerRank` (= default), Editor for png / jpeg / tiff / gif / bmp / icns / tga / sgi / jpeg-2000 / pdf, Viewer for the rest, `LSIsAppleDefaultForType` true for all of them, `Default` for the 3D types.  Our Pafari and Preview plists carried made-up types (Pafari claimed png / jpg / gif / txt / pdf as Viewer with the default rank, Preview one `public.image` + pdf entry): replaced by the Mac's entries (names, extensions, MIME types, roles, ranks, flags; no icon or document class keys).  apps `fix/default-app-ranks`: `pafari/Info.plist`, `preview-cocoa/Info.plist` and `preview-cocoa/mac/Info.plist`.
- Result on the VM (`lsq` = LSCopyDefaultApplicationURLForURL, the claim-aware lsd of LaunchServices main): png and pdf -> Preview, html and https -> Pafari, txt -> TextEdit; `open photo.png` and a Finder double-click start Preview with the picture; `open https://...` and `open p.html` start Pafari.  **Pafari then dies with SIGBUS** (`darwinator: Pafari died of signal 10 at 0x7ff82c2764b0`, the same address every time, also when started by hand and handed a URL): the image has no WebKit XPC bundles (known: dev VMs get them from the Mac).  `open -a Pafari` without a document answered -10827 (kLSNoExecutableErr) after the lsd restart: not investigated (the Mac's Safari skeleton / registration order, see LaunchServices README 2026-12-15).
- Dev traps met: killing launchservicesd by hand leaves launchd without it (every launch -10827; restart the stack), `pkill -x APP` of these programs does not kill them, the ISO's `ssh.img` (EFISYS) did not mount in this VM (sshd started by hand from the serial console, key in `/var/run/wsbsd_authorized_keys`), dtrace's syscall provider sees no Darwin syscall.

### Rebuild needs
- **iso**: `d` (filecoordinationd + its job plist with both Mach services), **darwinator** (OBJPERMANENTID), **apps** (pafari and preview-cocoa Info.plists).  LaunchServices (lsd / launchservicesd / open) and d appleeventsd are as in the section above (not new here).
- Not verified: a clean boot of an ISO with these; the Dock's Downloads stack (progress) against Foundation's NSProgressRegistrar instead of our registry (Apple's class, same Mach name; our registry code is unchanged and selected with `FC_OWN_PROGRESS_ONLY=1`); saving (the save panel is still missing); the 2 presenter checks; Pafari with the WebKit services.
