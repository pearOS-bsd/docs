# Our applications on pearOS

How our Mach-O applications are built into the image, which run, and what stops the others. Each application has its own page in [apps/](apps/). The list of all macOS applications is in [DEFAULT-APPS.md](DEFAULT-APPS.md).

## Build for the image

The applications are written for Apple's SDK (`build.sh`, on a Mac). The image build does not need a Mac.

- Every application with a `build.sh` also has a `bsd.manifest` or `build-bsd.sh` in the `apps` repository.
- `common/build-bsd-generic.sh APPDIR OUT` compiles with clang for `x86_64-apple-macosx14.0` and links with `ld64.lld`. Frameworks are `.tbd` stubs without symbols; symbols bind at run time.
- The stubs carry the Mac's framework version numbers. With version 1.0.0 AppKit takes its old-program path and, for example, Grapher shows "No document could be created."
- Headers come from `SDK/include-macho` first. These are our own declarations of the public API, written from the documentation, so a wrong argument type is not caught by the build. `common/tools/compare-macho.py MAC_BUILT FREEBSD_BUILT` compares selectors, type encodings and imports with a Mac build.
- `iso/apps-loop.sh TREE WORK ROOT` builds each application, puts the bundle at the Mac's path under our name, removes the skeleton with Apple's name, puts helpers with a `launchd` plist in `/usr/libexec/pearos`, and writes `/usr/share/pearos/apps-built.txt` with one `built`, `failed`, `absent` or `skipped` line each. A failed application does not stop the build.

Chess does not build on FreeBSD (Swift, `ibtool` nibs, the Metal compiler). See [Chess](apps/chess.md).

### Cache disk VMs

On a VM with a cache disk, `wsbsd_macdeps` copies the image's `/System/Applications` into a tmpfs and adds only the files the image lacks (icons, asset catalogues). The image's `Info.plist` wins, with the icon keys taken from the disk when the image has no such file. Bundles listed in `/usr/share/pearos/apps-replaced.txt` (FaceTime, Games, App Store) are not added back.

## Test on a VM

Start an application as the user, then list and capture windows.

```sh
su alex -c '/System/Applications/Calculator.app/Contents/MacOS/Calculator &'
WSWINS_ONSCREEN=1 wswins
wsshot
```

- Use the GPU stack (virgl, `WindowServer -r gl`). The software compositor `wsd-fb` gives different results.
- `pkill -x APP` does not stop these programs. Use `kill -9`.
- The image's `/etc/ssh` is read-only, so `sshd` does not start by itself. The e2e library's `ensure_ssh` starts it.
- At the login window, type the password without clicking the field first.
- To find why a window never appears, wrap `applicationDidFinishLaunching:` in `@try`, or use `objc_setExceptionPreprocessor`. AppKit swallows the exception, and `DYLD_INSERT_LIBRARIES` does not work on pearOS.

## Status

The last full run of the applications from the image was on ISO 46. Later changes have not had a full run.

Most applications open a window. Behaviour (clicks, typing, menus) is mostly not tested. The site [pearos.xyz/bsd](https://pearos.xyz/bsd) lists each application.

| application | state | reason |
|---|---|---|
| Apps, Pear Control, Piri, Pime Machine, About This Mac launchers | exit, nothing happens | the Dock has no launchpad or expose handler; no `com.apple.systemprofiler` service; no Siri or Time Machine target |
| Installer, QuickTime Player, Quick Look Simulator, Preview without a file | no window | the Open panel service does not work; QuickTime Player also needs AVFoundation |
| Chess | not in the image | does not build on FreeBSD |
| KoreanIM | blank 480 x 392 window | a Mac input method container shows none |
| Archive Utility, TextInputMenuAgent, CharacterPalette, screencaptureui, PowerChime | no window | as on the Mac: agents and overlays |
| CoreServicesUIAgent, NetAuthAgent, WiFiAgent, UnmountAssistantAgent, FileSystemUIAgent, Automator Installer, DiskImageMounter | exit | as on the Mac: they need arguments from their caller |
| BackgroundTaskManagementAgent, DiskImages UI Agent | not in the image | no program |

Differences seen in running applications:

| application | difference |
|---|---|
| Keychain Access | the list is empty: there are no keychain files |
| Activity Monitor | the process list is empty |
| Digital Color Meter | "Unknown Display": the IOKit display entry has no EDID |
| Calculator, Clock | the image uses our Swift runtime, see [Build the image](../build-the-image.md); Calculator runs with it, Clock ends with signal 10 with either runtime |
| Photo Booth | black preview without a camera |
| Alerts | the default button title can be drawn narrow and unreadable |
| Fonts | a face CoreText knows but has no file for draws boxes; no Japanese font for the Kana Palette |

## Causes to check first

| symptom | cause |
|---|---|
| program runs, window never shows | an exception between window creation and `makeKeyAndOrderFront:`, often a nil system symbol image. Add the glyph to `glyphs`; programs use `+[NSImage pearSymbol:accessibilityDescription:]` (`common/SafeSymbol.h`), which logs the missing name |
| `+[NSAlert new]` returns nil, text ruler raises | AppKit's nibs are missing from the framework resources |
| window stays blank with many images | a CoreAnimation commit with many port descriptors was refused; darwinator now accepts up to 8192 |
| Summary Service ends at start | `/System/Library/CoreServices/pbs` must exist (link to `/usr/libexec/pearos/pbs`) |
| Automator aborts in `-[AMWorkflowView drawRect:]` | `Automator.framework` resources are missing |
| Terminal cannot open a shell | `/dev/ptmx`, which darwinator maps to `posix_openpt` |

## Launch and open

The Dock and Finder open programs through Apple's LaunchServices. `runningboardd` starts the process. `/usr/bin/open` is ours (`LaunchServices/opentool`).

- `lsd` writes claim records in the Mac's layout, so default applications work: `.txt` opens TextEdit, PNG and PDF open Preview, `http`, `https` and HTML open Pafari.
- A document reaches the program as an `odoc` Apple event: `open` announces the launched process to `appleeventsd` (command 700), looks it up (300) and sends the event. The Mac's daemon hands out hinted ports instead, which ours does not.
- Ranks follow the Mac's plists: Safari is `LSHandlerRank Alternate` for images and text; Preview has `LSIsAppleDefaultForType`.
- An application comes to the front only when it activates itself. A second click on a running Dock tile raises its windows (WindowServer `ws_activate_owners`).
- Pafari needs the WebKit XPC services, which the image does not have.

Services: TextEdit, Terminal, Mail and Dictionary declare the Mac's `NSServices`. Preview, Script Editor and Automator do not yet.

## File coordination

`NSDocument` programs need `com.apple.FileCoordination`.

On macOS 26.7.2, `/usr/sbin/filecoordinationd` is a small wrapper (Ghidra). It creates an `NSXPCListener` for `com.apple.FileCoordination` with a `NSFileAccessArbiter` as delegate, a second one for `com.apple.ProgressReporting` with `NSProgressRegistrar`, and a MIG server `vfs_nspace_server`. The arbitration code is in Foundation. The wire is NSXPC with Foundation's protocols (`NSFileAccessArbiter`, `NSFilePresenterXPCInterface`, `NSFileProviderXPCInterface`).

`d/darwin/filecoordinationd` does the same with the Foundation in use. `FC_LOG=1` logs clients.

The dataless-file part: the job's `com.apple.FileCoordination.kernel.ipc` is host special port 30; the daemon registers with the `vfs.nspace.resolver` sysctl and serves MIG subsystem 867800 (xnu `osfmk/mach/vfs_nspace.defs`). Ours is in darwinator `src/nspace.c`. Differences from XNU: the upcall has no reply port, a look-up asks only for the immediate parent, and the list of triggering system calls is ours. Nothing on pearOS creates dataless files.

Related requirements:

- `/etc`, `/var` and `/tmp` are links into `/private`, as on a Mac (`iso/tools/macfs.py private`). Otherwise presenters under `/tmp` and `/var/folders` miss changes.
- `getattrlist` must answer `ATTR_CMN_OBJPERMANENTID`, or a lazy `NSFileWrapper` reads an empty file.
- `fseventsd` resolves links in watched paths.

Tests: `tests/filecoordination/fctest` and `tests/c/nspace.c`.

## Character Palette

On macOS 26.7.2, Edit > Emoji & Symbols calls `TSMLaunchCharacterPalette`, which starts the agent `com.apple.imklaunchagent` and `com.apple.TextInputSwitcher`. The agent launches `/System/Library/Input Methods/CharacterPalette.app` through Launch Services. TextEdit waits for the palette to register its endpoint (`setxpcendpoint`).

On pearOS the palette does not open. It needs the `imklaunchagent` program, the `TextInputSwitcher` program, `IntlDataCache.le`, and HIToolbox reading that cache. See [Input methods](INPUT-METHODS.md).

## Sidebars

macOS 26 draws a sidebar as a floating glass panel. AppKit does this itself when the program uses:

- `NSWindowStyleMaskFullSizeContentView` with a toolbar or transparent title bar;
- an `NSSplitViewController` whose first item is `+sidebarWithViewController:`;
- a source-list table or outline view, or a plain view, as the item's view.

A program with its own `NSVisualEffectView`, drawn panel or plain `NSSplitView` gets a flat bar. Reminders, Weather, Stocks, FindIt, Peeform and Pear Store draw their own rows inside the panel, where the originals use SwiftUI lists.

## Screen capture tools on the test Mac VM

`screencapture` and System Events stop working when the system `tccd` fails to open `TCC.db` after the file changed. `killall tccd` does not help. Add the grants as root, then restart both daemons.

```sh
sudo launchctl kickstart -k system/com.apple.tccd.system
launchctl kickstart -k gui/501/com.apple.tccd
```

## Contacts, Mail and Games (2026-12-31)

None of the three stopped because of SwiftUI (tested with Apple's). Causes and fixes:

| app | cause | fix |
|---|---|---|
| Contacts | `contactsd` and `AddressBookManager` absent: Core Data's XPC store fails, `+[ABPerson builtInLabels]` is nil | macdeps brings them, d `darwin/contacts` has their jobs |
| Contacts | PersonaUI's `Assets.car` absent: "New Contact" raises on a nil image | macdeps |
| Mail | bucket symbols missing from the own glyph catalogue: `MUIBucket` unwraps a nil image | glyphs |
| Mail | no `AccountsUISupportService`, `accountsd`, `maild` | macdeps, d `darwin/mail` |
| Mail | `accountsd` aborted: `proc_track_dirty` failed; libxpc's event publisher got an error from launchd | darwinator, d launchd |
| Games | GameStoreKit's Resources absent: `VFXWorld` load is force-unwrapped (SIGILL) | macdeps |

State on a private VM (test image dv26 with patched kernel module and launchd; files copied by hand):
Contacts creates and keeps contacts (the card pane shows only "Notes", not looked into); Mail shows its window and the
"Add Account" sheet (with "There was an issue communicating with the server", not looked into); Games shows its window with
a generic load error (no `gamed`, no store content; not compared with a Mac). Not tried: an account in Mail, a newly built
cache disk, a new image, our own SwiftUI (Games still lacks GameStoreKit's SwiftUI names there).

The sandbox profiles (`/System/Library/Sandbox/Profiles`) and `/private/var/db/mds` are needed by Mail's daemons; current
images and macdeps provide them.
