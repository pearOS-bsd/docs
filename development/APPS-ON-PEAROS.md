# Our Mach-O applications on pearOS (state 2026-12-17)

Test bed: a private pearOS ISO VM (dv14.iso, MACCACHE disk cache4.img read-only, 8 GB, virgl GPU, ssh 2231, one VM, shut down afterwards).  The applications were built on the Mac VM from `apps` main (`sh build.sh OUT` of every folder, x86_64, one unattended job) and copied to `/Users/alex/Applications`.  Each one was started as the user `alex` (`su alex -c .../Contents/MacOS/X &`, the way NSWINDOW-HANG.md describes), the script waited until a new window of at least 60 x 60 showed (at most 70 s) plus 4 s, then `wswins` and `wsshot` ran and the program was killed.  Pictures: `~/.pear/pics/apps/<app>-pearos.png` (window + 40 px) and `<app>-pearos-full.png`; reference: the Mac pictures of the same folder.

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
| Audio MIDI Setup | yes | partly | not tried | the Mac picture shows an empty device list, pearOS lists the VM's sound card | different machine |
| Digital Color Meter | yes | yes | no | R, G, B read 0 and "Unknown Display": it does not read the screen | screen capture of the window server is not used by the app on pearOS (not investigated) |
| Keychain Access | yes | partly | no | the item list is empty (the Mac shows keychain items) | no keychain reader behind it yet |
| Notes | yes | partly | not tried | toolbar items (new note, format, table) are not drawn | not investigated |
| Books, Music, Podcasts, TV | yes | partly | not tried | the Mac picture is the first-run "Welcome" sheet, pearOS shows the Home page behind it with no sheet | the sheet is not presented (not investigated) |
| Dictionary | yes | no | no | text shows as boxes (missing glyphs), the Mac shows "Type a word to look up" | font fallback for the dictionary's text font on pearOS (not investigated) |
| Terminal | yes | partly | no | the window opens, the shell does not start: "cannot start a shell" | no pty / shell path for the app on pearOS (not investigated) |
| Photos | yes | no | no | empty ("Drag photos here"), the Mac picture has sample photos | no photo library on pearOS |
| Activity Monitor | process starts, window not shown on the GPU stack | no | no | window exists but is never drawn (it was drawn once on the software compositor) | see "Windows that never appear" |
| Console, Script Editor, TextEdit (textedit-mac), Reminders, Stocks, Maps, News, Font Book, Photo Booth, Voice Memos | process starts, window never shown | no | no | see below | see below |
| Archive Utility | yes (no window of its own: it is an agent; its Settings window was not opened) | not compared | not tried | - | - |
| QuickTime Player | yes (no window within 70 s) | no | no | the Mac shows an Open panel; not shown on pearOS | needs the Open and Save panel service (not verified) |
| Automator Installer, DiskImageMounter | start and exit at once (no argument given) | not compared | not tried | - | probably the same on the Mac (they work on a file); not verified |
| Memory Slot Utility | exits at start | no | no | the Mac shows an alert | not investigated |
| Chess | not tested: the build on the Mac VM did not finish in 300 s | - | - | - | build |
| Dictionary, Terminal, Photos, Activity Monitor and the rows after them are not on the site as "Runs on pearOS" | | | | | |

On the site (`ON_PEAROS` in `build_apps_table.py`): Audio MIDI Setup, Books, Calculator, Calendar, Digital Color Meter, Disk Utility, Grapher, Home, Image Capture, Keychain Access, Music, Notes, Paired Devices, PearScript Utility (inventory name AppleScript Utility), Podcasts, Stickies, System Information, TV, Ticket Viewer, Tips, Weather.

## Windows that never appear (the open problem of this night)
The apps listed above start, stay alive, their main thread is in the normal run loop (`_AcquireNextEventInMode`, found with dtrace `fbt::darwin_mach_msg2:entry` and `darwinator/tools/a2s.py`), the window server knows their windows (`wswins` lists them with the right frame, `WindowServer.log`: "window N (level 0, off screen) takes the size of its root layer"), and the CoreAnimation commits arrive.  What never arrives is the order-in: dtrace on the window server (`pid<ws>::wsd_window_visible:entry`) shows the call for a working app (Books: `order wid .. mode 1`, then `visible`) and none for the main window of Console.  So the program does not send `OrderWindow` for its window, or sends it in a way the server does not decode (not decided).  Facts that do NOT explain it: size of the window (Activity Monitor 960 x 640 and Books 1024 x 698 draw; Console 1000 x 500 does not), toolbar, full-size content view, NSSplitViewController (both groups have all of them), the hid-stub server (alive), the GPU (the same set fails with and without GL), a full `/tmp` (the lab VM's `/tmp` is 20 MB: it filled up once, which stopped everything for a while; keep screenshots under `/Users/alex`).  The earlier note "textedit-mac windows are not ordered in" is the same problem: it is not specific to documents.  Next step: start the window server with `WSD_TRACE=1` (needs a restart of the session) and compare the transaction stream of Console with Books; then find in Apple's AppKit why the order is not sent (a delayed `orderFront` waiting for an event or a notification is the first suspect: the working apps all order in from `applicationDidFinishLaunching` themselves).

## Build gap (not solved tonight, recorded)
These applications are Mach-O programs built with Apple's clang and Apple's SDK (`clang -arch x86_64 -framework Cocoa ...` on the Mac VM).  The product must not depend on Apple files, so a Mac cannot stay in the build.  What is needed, in the order the layers allow: (1) our own `SDK` repo with open headers and `.tbd` stubs for the frameworks we implement (it exists for the lower layers; AppKit, Foundation and CoreGraphics headers are the missing part), (2) a cross toolchain on FreeBSD or Linux that makes Mach-O: LLVM `clang` with `-target x86_64-apple-macos14` and `lld -flavor darwin` (both BSD / Apache licence), `llvm-lipo`, our own `codesign` replacement (ad hoc signature, LLVM `llvm-objcopy`/`ld64.lld` can add `LC_CODE_SIGNATURE` padding), (3) build the apps against the SDK stubs on the build host and link at run time to our own frameworks (the "AppKit" and "open" layers, `dyld` of pearOS), (4) the icons and assets come from our own repositories (`glyphs`, the generated icon sets), not from the Mac, (5) the ISO build (`iso/build.sh`) copies the built bundles into `/System/Applications`.  Today `iso` takes Apple frameworks from the cache disk (`macdeps`) for AppKit, which is dev only; replacing it is the same work as "rewrite components one by one".  Nothing of this was started.

## Not verified
Launch through Launch Services, the Dock or the Finder; behaviour (clicks, typing, menus) of any app except Stickies (typing); any app after a second start; the e2e scenarios (no WindowServer, SkyLight, darwinator, d or iso code was changed tonight).
