# Quick Look in the Cocoa Finder

Date: 2026-12-04.  Space (and Cmd-Y, File > Quick Look, Opt-Cmd-Y / File > Slideshow) opens Apple's own preview panel on the selected items of the Finder: the desktop and the four
views of a window.  The panel is `QLPreviewPanel` of `QuickLookUI.framework` (the real one, from the shared cache); the Finder is its data source and delegate, as the real Finder is.
Code: `apps/finder-cocoa/FCQuickLook.m` (and the small hooks in `main.m`, `FCDesktop.m`, `FCBrowser.m`, the four views).  The same source runs on the Mac and on pearOS.

## What Apple's Finder does (evidence)

Decompiled with rea (Ghidra) from `/System/Library/CoreServices/Finder.app` 26.7.2 (x86_64 slice, kept only in `~/.pear/tmp`), and observed on the Mac VM
(real Finder, `~/.pear/ql/real-*.png` on the laptop: Apple's UI stays out of the repositories).

| what | Apple's Finder | evidence |
|---|---|---|
| the panel | `+[QLPreviewPanel sharedPreviewPanel]`; the Finder never subclasses it | `TBaseBrowserViewController::togglePreviewPanelWithFullScreen:` |
| menu / Cmd-Y | `cmdQuickLook:` = `selectContextMenuTargetNodesForCommand:` + `togglePreviewPanelWithFullScreen:NO`: the panel closes when it shows, else it opens (`NSMenuItem` "cmdQuickLook:" validated first); Slideshow = the same with `YES` (`enterFullScreenMode:`) | `0x1006c5a15`, `0x1000a92f1` |
| responder chain | `FIFinderView` answers `acceptsPreviewPanelControl:` (YES unless its delegate says no: `finderView:acceptsPreviewPanelControl:`), and hands `beginPreviewPanelControl:` / `endPreviewPanelControl:` to ONE object, `+[TQLPreviewWindowController controller]` | `0x1002ac991`, `0x1002aca38`, `0x1002acac1` |
| data source | `numberOfPreviewItemsInPreviewPanel:` = number of nodes, `previewPanel:previewItemAtIndex:` = the node (an `FENode`, a `QLPreviewItem`) | `0x1000aa7c6`, `0x1000aa7e4` |
| items | `getQuickLookNodes:` = the selected nodes (`getSelectedNodesForQuickLook:includeTarget:`), filtered (`filterQuickLookNodes:...allowFolders:YES`: not trash roots, not iCloud roots ...) | `0x1000a9e5a`, `0x100098ede` |
| zoom | `previewPanel:sourceFrameOnScreenForPreviewItem:` = the active view controller's `globalZoomRectForNode:`; `previewPanel:transitionImageForPreviewItem:contentRect:` = its `zoomImageForNode:contentRect:`; both NSZeroRect / nil when the panel was not opened by this window | `0x1000aac2d`, `0x1000aad41` |
| keys | `previewPanel:handleEvent:`: a key down is first checked for the panel's own Command shortcuts, then the view controller's `quickLookHandleEvent:` sends it to the Finder window (`-[NSWindow sendEvent:]`): an arrow moves the Finder's selection, and `updatePreviewPanel` (called on every selection change) reloads the panel | `0x1000aae2a`, `0x1000aaf00`, `0x10003b88f` |
| the panel's own keys | Space, Esc and Cmd-Y close it (reverse zoom into the icon) while it is the key window; arrows with several items step through them | observed: real and ours behave the same |

### Observed on the real Finder (Mac VM, Beta document.txt, 920 x 520 window, icon view)
* File menu with one item selected: `Quick Look`, `Slideshow “Beta document.txt”` (Opt-Cmd-Y); while the panel shows: `Close Quick Look`, `Slideshow`.  With nothing selected both are disabled (`real-06-menus.txt`).  The View menu has no Quick Look item.
* One item: a panel without arrows; several items: the panel gets back/forward arrows and a grid button, and **opens on the item selected last** (click Beta, Cmd-click Alpha shows Alpha; click Alpha, Cmd-click Beta shows Beta; AppleScript `select {Alpha, Beta}` shows Beta).
* Right arrow with Beta shown and selected: the Finder selects Folder1 and the panel shows Folder1 (a folder preview: icon, name, "Folder", "2 bytes, 2 items", "Last modified ..."; identical in ours, down to the text).
* Text: the dark panel with the file's text and "Open with TextEdit"; image: the picture and "Open with Preview" (identical in ours: the panel is Apple's code).

## Our Finder against the real one (Mac VM, `test/ref/fcmac.sh` + `finder-switch.sh ours`)
Same scenes, same keys (`cgev`), screenshots compared by eye and by the Finder's log lines (`/tmp/finder-debug`):

| scene | result |
|---|---|
| icon view, Beta document.txt, Space | panel with the text, identical to the real one; source frame = the 64 x 64 icon in screen coordinates |
| Space / Esc / Cmd-Y with the panel key | the panel closes itself (`endPreviewPanelControl:` follows) |
| arrow with the panel open | `handleEvent:` -> window `sendEvent:` -> selection moves -> panel shows Folder1, as the real Finder |
| two selected items | panel with back/forward arrows, current item = the last selected |
| desktop: Beta.txt, Delta.png, Alpha Folder | panel; the desktop's arrow keys (new in `FCDesktop.m`) move the selection to the neighbouring icon and the panel follows |
| list, column, gallery view | source frame from the row's icon / the column row / the large preview (column view: only when the column is scrolled into view; otherwise NSZeroRect = fade) |
| menu titles | `Quick Look` / `Close Quick Look` / `Slideshow “name”` as above |

Not verified against the real Finder: the exact zoom rectangle (the real `globalZoomRectForNode:` could not be traced: attaching lldb to the Finder stalled its event loop; the decompilation of the three zoom functions timed out) and the transition image's `contentRect` (we pass the whole icon).  With several items selected the order of the panel's items is the view's order (the real order not checked).

## pearOS

Test machine: a private copy of the ISO VM (`~/.pear/qlvm`, ssh 2225, 8 GB, 8 CPUs; the shared GPU VM was locked by other runs for hours), Finder built on the build VM with `apps/finder-cocoa/build-bsd.sh`.

What `QLPreviewPanel` needs there, found step by step (each step was a visible symptom on the screen):

1. **It runs in the Finder's process** (no `QuickLookUIService`, no ViewBridge): with no service the panel builds its UI itself.  The Finder side (data source, delegate, zoom, keys) works on the first try: `beginPreviewPanelControl:` arrives, the panel asks for the source frame of the icon.
2. **"Can't load Display Bundles"**: QuickLookUI loads its `*.qldisplay` bundles from the hard-coded path `/System/Library/Frameworks/Quartz.framework/Frameworks/QuickLookUI.framework/PlugIns` (string in the framework), and their executables are real files, not in the dyld cache.  `macdeps/framework-resources.sh` now brings `XPCServices` and `PlugIns` (1.8 MB) from the Mac and copies them to the three places (Versions/A, the top level, the Quartz path; the cache disk has no links).
3. **"Preview not permitted."** (Generic display bundle with the file's name, kind, size and date): `-[QLPreview retrieveDisplayBundleIDForAdvancedUsage:completionHander:]` of QuickLook.framework answers that when `-[QLPreview permission]` is 1.  The permission is `+[QLURLCheck quickLookPermissionForFileAtURL:clientApplicationIdentifier:]` of QuickLookSupport: for a client that is `com.apple.finder` it asks `sandbox_query_approval_policy_for_path("file-read-data", path, &policy)` (libsystem_sandbox: `___sandbox_ms("Sandbox", 2, args)`, the kernel writes the name of the TCC policy that guards the path and its length into a 128 byte buffer; length 0 = none -> `policy` NULL -> allowed; any policy string that is not on the allowed lists -> denied).  darwinator's `__mac_syscall` succeeded without writing the length, which stayed at its initial 0x80: the caller `strdup`ed the empty buffer and the file was denied.  Fixed in `darwinator/src/syscalls_compat.c` (length 0).  On the Mac the UI runs in QuickLookUIService (client id `com.apple.quicklook.QuickLookUIService`: not asked), that is why the real Finder never meets this check.
4. **The Finder died with SIGILL in `-[NSFileCoordinator(NSPrivate) _withAccessArbiter:invokeAccessor:orDont:andRelinquishAccessClaim:]`** (err() -> abort) as soon as the panel read the item: QuickLook reads the file under NSFileCoordinator, whose access arbiter is the XPC service `com.apple.FileCoordination` of `filecoordinationd`; `d/darwin/filecoordinationd` only served `com.apple.ProgressReporting` (NSProgress).  See "File coordination" below.

Also seen on the way: the panel's open and close animations are slow on the software compositor (the panel appears after ~10 s on a 4-CPU VM); a closed panel stayed on the screen as "No items selected" because the close animation's completion never came: `FCQuickLook.m` orders it out 1.2 s after `endPreviewPanelControl:` when it is still visible (never happens on the Mac).

5. **Second abort, same function: `materializationOffState == IOPOL_MATERIALIZE_DATALESS_FILES_OFF`** (NSFileCoordinator.m:1002, found by decompiling `-[NSFileCoordinator(NSPrivate) _withAccessArbiter:...]`, not a missing arbiter): Foundation sets `setiopolicy_np(IOPOL_TYPE_VFS_MATERIALIZE_DATALESS_FILES = 3, thread, OFF)` around every coordinated access and reads it back.  darwinator's `__iopolicysys` (322) was a no-op, a get returned the caller's uninitialised struct.  Now it keeps the values (cmd 2 = set, 1 = get; per thread / per process): `darwinator/src/syscalls_compat.c`.  Without a served `com.apple.FileCoordination` the claim runs through Foundation's crash handler and the access still goes ahead, so no arbiter daemon was needed for a plain read (a grant-all arbiter for `NSFileAccessArbiterXPCInterface` would be: `reply(@[], @[], @[], NO, nil)` for `grantAccessClaim:withReply:`, connection options 0x1000, `+[NSFileCoordinator _fileAccessArbiterInterface]` as exported interface).

**Result on the VM (private copy of ISO 16 with the Finder of this work, darwinator main hot-loaded, the window server of this work):** Space on a text file opens Apple's panel with the title and the file's real text; Space/Esc/Cmd-Y close it; the arrow keys change the item through `handleEvent:` (desktop and list view window); a folder, a picture or a csv show the panel's generic page (icon, name, kind, size, date: what QuickLookUI draws when it cannot generate a preview).  s20 (`apps/finder-cocoa/test/e2e/scenarios.sh`, run with `E2E_SSHPORT=2225 E2E_VNC=5910 E2E_VMDIR=~/.pear/qlvm ./run-all.sh -n 20`, a private VM so that the shared GPU VM's lock is not needed).

6. **The zoom animations were not slow, the machine was.**  The window server's log (WSD_WINLOG with a time stamp, `WSD_TRACE`) shows QLPreviewPanel's fade and zoom as 20 to 32 `SetWindowListAlpha` + `SetWindowWarp` + `SetWindowOriginRelativeToWindow` steps within 1 to 1.5 s (Apple's panel animates by stepping the window server, not through Core Animation).  The 8 to 15 s seen on a 4-CPU 6 GB VM were input latency and the software compositor (the VNC client's keys arrived seconds late); on 8 CPUs / 8 GB the panel is up in about 1.5 s.
7. **`SetWindowListAlpha` was refused.**  AppKit's request has 44 bytes (`wid@0x20, alpha float@0x24, a word @0x28 = 0`, captured with `WSD_HEX_ID=30041`); `wsd.c` accepted only the 40 byte form of this repository's own client shim, so every fade step got MIG_BAD_ARGUMENTS and the panel's alpha never changed.  Fixed in `WindowServer/src/wsd.c` (+ `test/test_wire.c`): the alpha now follows the steps (panel 1 -> 0 at the end of the close, back to 1 right after, as QuickLookUI does: `-[QLFadeWindowEffect done]` restores the alpha after the completion block).
8. **The ghost after the first close (still on the screen as "No items selected").**  QuickLookUI's close (decompiled: `-[QLPreviewPanel closeWithEffect:...]` -> fade -> `closingCompletionBlock`: `willClose` (= `endPreviewPanelControl:`), `-[QLPreviewPanel closePanel]` = `[super close]` = `orderOut:` (`-orderOut:` is overridden: with its `closing` flag set it calls `[super orderOut:]`), transition window closed; alpha restored last) reaches `endPreviewPanelControl:`, and AppKit then reports `isVisible` NO, but the window server was never sent an order-out for the panel: the winlog of the close has the alpha steps, the transition windows' `order out` and the alpha restore, and no `order mode 0` for the panel; `SLSWindowIsOrderedIn(panel)` stays 1 and `occlusionState` stays 8194 (visible).  The same panel closes correctly from the second open on (AppKit's order-in has then been sent by AppKit itself: the first open's order-in comes from the window server's own deferred ordering, `sls_carender.c pend_order` / the OrderWindowGroupFrontConditionally op of `sls_transaction.c`, so AppKit's idea of the window and the window server's differ from then on).  The cause on the window server side (what AppKit expects from the first order-in of a window that has no size yet) is not found.  The Finder repairs it: 1.2 s after `endPreviewPanelControl:` a window that AppKit hides but the window server still has ordered in is ordered out with `SLSOrderWindow` (`FCQuickLook.m`; it logs `quicklook: window N is hidden for AppKit but ordered in at the window server`).  With that the Finder windows stay (the "everything vanishes, boot splash" seen before came from clicking the wallpaper with "reveal desktop" on: the splash is drawn by `server.c` while no desktop-level window is on the screen).
9. **Toolbar glyphs.**  The "Button Button" words were the fallback of buttons whose images are in `QuickLookUI.framework/Resources/Assets.car`, which no macdeps script copied.  `framework-resources.sh` now brings it (and the loctables) to the three framework copies; the words are gone.  The two left buttons (close, full screen) still draw nothing: every system symbol the panel names resolves (`xmark.circle(.fill)`, `arrow.up.left.and.arrow.down.right(.circle)`, `square.and.arrow.up` ... all non-nil in the Finder), the share glyph draws, the layered circle glyphs do not: a CoreUI rendering matter of the other glyph work, not a lookup.  **Cause found (glass/tail, FINDER-PIXEL-DIFF.md 'Tail wave' 6):** the layers' contents are `CA::Render::Subtexture` objects (type 0x38) of a Surface that is an IOSurface port; the window server now reads the type, and `carender-stub` still has to hand over the IOSurface behind the port.
10. **Not done: the remote UI.**  `failed to warm up class QLUIServiceViewController in service com.apple.quicklook.QuickLookUIService` (NSXPCSharedListenerErrorDomain 2): the real panel's UI lives in the view service `QuickLookUIService.xpc` (an `NSViewServiceApplication`, ViewBridge + remote layer hosting); launchd of `d` has no XPC bundle services, so the panel falls back to the local display bundles.  What needs it: previews that are generated by the preview extension (pictures, PDF, folders' big icon: the folder shows a dashed placeholder, a picture the generic image glyph and "PNG image, 204 bytes"), the "Open with ..." button (also needs a Launch Services default-application answer), and `com.apple.quicklook.ThumbnailsAgent` (Apple's agent, `QuickLookThumbnailing.framework/Support`, MachServices `com.apple.quicklook.ThumbnailsAgent`, looked up 7 times and not found) for the icon thumbnails.  Both are launchd jobs / XPC services to add in `d` plus their binaries in macdeps.

Files: `apps/finder-cocoa/FCQuickLook.m`, `macdeps/framework-resources.sh`, `darwinator/src/syscalls_compat.c`, `WindowServer/src/wsd.c`, e2e `s20`, CI `apps/.github/workflows/finder-cocoa.yml`.

## Test status (2026-12-05, private VM: ISO 16 + darwinator main hot-loaded + the window server and Finder of this work, 8 CPUs / 8 GB)
* s20 PASS 23/23 (text, folder, picture, desktop arrows, Esc, Cmd-Y, list view window).  s11 5/5, s12 6/6, s03 6/6 on the same VM (regression after the window server's alpha change).
* Two flakes handled in the scenario, not understood: (a) a panel that opens but stays blank (the white body of the previous smaller page with an oversized glass; seen after earlier panel sessions of the same Finder; closing and opening again always shows the text; a fresh Finder never showed it) and (b) a Cmd-Y right after the panel closed that does not reach the Finder's menu until a click (the Finder logs no `validate Quick Look:` line for it).
* The private VM (`~/.pear/qlvm`: `boot.sh`, `bringup.sh`, `deploy*.sh`, not in a repository) needs: `darwinator` hot-loaded (`dbg/deploy-ko.sh` for port 2225), the window server (`dbg/deploy-ws.sh`), the Finder; for ISO 17 the commits darwinator 77d9b69 / 9cd7498, WindowServer bf04348 + SkyLight cf9b351, macdeps eecdd20 / 8396b90 and the Finder of apps main are enough.

## The view service (2026-12-05): what the Mac does, what pearOS has now

**On the Mac (observed on the Mac VM, Finder with the real panel; `log stream`, `launchctl print gui/501`, `ps`):**
* `QLPreviewPanel`'s UI is `QuickLookUIService.xpc` of `QuickLookUI.framework` (bundle id `com.apple.quicklook.QuickLookUIService`, `NSPrincipalClass NSViewServiceApplication`, `XPCService {JoinExistingSession, RunLoopType _NSApplicationMain}`).  It is not a launchd job: the Finder's libxpc does `xpc_connection_create("com.apple.quicklook.QuickLookUIService")` twice (a connection by service name, `mach=false`), launchd starts the bundle's program as the user (`ps`: parent 1, name `QuickLookUIService (Finder)` in Launch Services: one instance per host, `xpcservice<com.apple.quicklook.QuickLookUIService([osservice<com.apple.Finder(501)>:430])>` in runningboard), in its app sandbox container.
* The service makes an anonymous listener (`Connection returned listener port`), connects to `com.apple.ViewBridgeAuxiliary` (an XPC service of `ViewBridge.framework`, `ServiceType User`, links libSystem only, entitlement `kTCCServiceAccessibility`: the broker through which host and view service exchange the endpoints `HostCallsAuxiliary` / `ClientCallsAuxiliary`), checks in with Launch Services / coreservicesd as a background application, and the Finder then connects to it by endpoint (`...QuickLookUIService.peer[430]`, `com.apple.xpc.anonymous...peer[430]`: three peers).  The window of the panel is in the Finder; the service's window is a transparent helper and the panel shows its layer through a `CALayerHost` (remote context).
* The launchd jobs around it (`/System/Library/LaunchAgents`): `com.apple.quicklook` (quicklookd.app; services `com.apple.quicklook`, `com.apple.quicklookd.xpc`), `com.apple.quicklook.ui.helper` (QuickLookUIHelper.app; `.ui.helper`, `.ui.helper.active` hidden until check-in), `com.apple.quicklook.ThumbnailsAgent` (QuickLookThumbnailing.framework/Support; `.ThumbnailsAgent`, `.CacheDelete`; LaunchEvents EmptyTrash / DeleteImmediately / xpc.activity cleanup).
* What the service asks of launchd (decompiled libxpc + ViewBridge, `ipsw` for symbols): `0x2c7` = `xpc_copy_bootstrap` {type 5, handle pid, self} -> `{bootstrap, creator: 32 bytes}` (`+[NSViewServiceApplication learnHostPID]`: the creator's audit token gives the host pid); `0x2ce` {type 6, self} -> `{identifier, xpcservice-dict}` (`_xpc_copy_xpcservice_dictionary`).  Without them libxpc traps.  Then `_NSViewServiceMain` asks Security for the host's code: `SecCodeCopyGuestWithAttributes(audit token)`, `SecCodeCheckValidityWithErrors` (only logged), `SecCodeCopyPath` (fatal: exit status 69, EX_UNAVAILABLE), to do its "bundle / preference masquerade" as the host.

**What pearOS has now (all committed; ISO 17 has none of it, the next ISO needs the commits below):**
| piece | where | commit |
|---|---|---|
| launchd: type 5 look-up starts a job named by the bundle id; 0x2c7 and 0x2ce answers; the job's `XPCService` dictionary; exit status in the log; 64 jobs / 99 arguments (the 33rd to 40th job were silently dropped: usernoted, uninstalld) | `d/darwin/launchd` | c943b7c |
| jobs: QuickLookUIService, quicklookd, ui.helper, ThumbnailsAgent, ViewBridgeAuxiliary (Apple's own programs, same labels / services as the Mac's plists) | `d/darwin/quicklook/launchd`, `d/darwin/viewbridge/launchd`, installed by `iso/build.sh` | c943b7c, iso aaaff07 |
| the programs from the Mac onto the cache disk: ViewBridgeAuxiliary.xpc, quicklookd.app, QuickLookUIHelper.app, the ThumbnailsAgent | `macdeps/framework-resources.sh` | 2e43287 |
| `csops` / `csops_audittoken` like the kernel of a Mac for a program without a signature: PIDPATH, PIDOFFSET (**off_t, 8 bytes**: the 4 byte answer left half of Security's variable alone, its `pread` of the host failed with EINVAL, the service exited with 69), STATUS 0, EBADEXEC for CDHASH, ENOENT for the blobs | `darwinator/src/syscalls_posix.c` | 00b95cc |
| debug aids: `kern.darwinator.exit_dump=N` (stack of a program that exits with status N), failed calls and the receiver of every message at `kern.darwinator.debug` 2 / 3, `ipsw dyld a2s` + slide 0x1940c000 to name a frame | `darwinator` | 00b95cc, ac28abc |
| s20 `s20_remote` (E2E_QL_REMOTE=1): picture pixels, Open with button, folder page, PDF first page by OCR | `apps/finder-cocoa/test/e2e` | 253f01b |

**Result on the private VM (ISO 16 + these pieces, 8 CPUs / 8 GB):** the Finder's look-up starts Apple's `QuickLookUIService`; it bootstraps (creator, XPCService dictionary, VBA, coreservicesd, Launch Services check-in, Metal driver, CA contexts: fence messages), runs its AppKit loop (stack: `-[NSViewServiceApplication nextEventMatchingMask:...]` idle) and stays alive; Apple's `ViewBridgeAuxiliary` runs as a job and answers (the old "HostCallsAuxiliary / ClientCallsAuxiliary: Connection invalid" lines of the Finder are gone).  The panel still shows the empty glass for a picture: the host never builds the `CALayerHost` of the service's window (no `LayerHost` of the Finder's in WindowServer's `CA_HOST_DEBUG` log, only ControlCenter's), the service's three windows (300 x 300, alpha 0) exist at the window server.  A plain XPC client of the service gets "Connection interrupted" (the shared listener refuses non-NSXPC traffic, as expected).

**Where it stops (found by tracing every mach_msg at debug 2):** the Finder connects to the service (two `w00t` handshakes + one `0x10000000` arrive there) and to ViewBridgeAuxiliary (one XPC request, one answer) but sends no real XPC message (`0x40000000`) to the service; VBA's answers to the Finder and to the service carry no port right (an endpoint reply must).  So the broker refuses to hand out the endpoints or fails before.  Suspects, in order: (1) VBA / ViewBridge check the code identity of the registering processes with Security (`hasSecCodeSigningIdentifier`, `copyValueForEntitlement`: SecCodeCopySigningInformation needs the kernel's CDHASH / BLOB / IDENTITY / TEAMID answers of `csops`, which do not exist for any process now; Apple's service and VBA carry their signature in the Mach-O, the Finder of pearOS is unsigned: serve the blob of `LC_CODE_SIGNATURE` from darwinator's `csops` (CS_OPS_BLOB 10, CDHASH 5 = first 20 bytes of the SHA-256 of the CodeDirectory, IDENTITY 11, TEAMID 14, STATUS flags CS_VALID|CS_SIGNED|CS_PLATFORM_BINARY for /System) and ad-hoc sign the Finder (`ld64.lld --adhoc-codesign`)); (2) `os_log` has no destination (`com.apple.logd` is not served; `OS_ACTIVITY_DT_MODE=YES` printed nothing for ViewBridge, `-NSViewBridgeBoolShouldLog YES` was given): a small logd stand-in (or Apple's `logd` as a job) would show ViewBridge's own reason in one run; (3) the endpoint exchange itself (a send right inside an XPC dictionary through VBA).
* Method that worked: `sectest` (a Mach-O that makes the SecCode calls of ViewBridge with dlopen and prints the OSStatus), `exit_dump`, `ipsw dyld a2s`, the message trace; build on the build VM with `ld64.lld` and a tbd with the symbols needed (see `d/darwin/lsd-stub/libSystem.tbd`).
* Not started (they need the service's UI first): the folder / PDF pages, "Open with <app>" (also a Launch Services default-application answer), `ThumbnailsAgent` use (the Finder looks it up 7 times; the job exists now).
* Gotcha: `tar` of Apple's files into `/System/Library/Frameworks/Quartz.framework/Frameworks` replaces the link that `wsbsd_macdeps` makes (`Frameworks -> Versions/A/Frameworks`): `dlopen` of `Quartz.framework/Frameworks/ImageKit.framework/ImageKit` then fails ("not in dyld cache") and `+[QLiPhotoExport iPhotoBundleIdentifier]` returns nil: the Finder crashed in `CFPreferencesCopyAppValue(key, NULL)` when the panel opened.  Put files at the real `Versions/A` paths (macdeps does).

## ISO 18: the Finder hung without the Quick Look programs (2026-12-05)
**Symptom:** ISO 18 (iso aaaff07 installs the job plists of ViewBridgeAuxiliary and the Quick Look services) booted with no menu bar and no desktop; darwinator logged `ulock ... lost wakeup`.  **Root cause:** the test cache disk (`cache.img`, made 2020-11-30) had none of the programs the jobs name (not even `QuickLookUI.framework`: `framework-resources.sh` had gained them after the disk was made).  The Mach launchd of `d` loaded the jobs anyway and made their Mach services at once, so the Finder's synchronous ViewBridge XPC got a port that no program would ever read.  ISO 17 (no plists) looked the name up and got `ESRCH`.

**Fix 1, launchd (`d` 476edde, `darwin/launchd/README.md`):** a job whose program is not there is not loaded (`launchd: job LABEL not loaded: no program PATH`), so its names do not exist and a look-up fails at once, as on a system without the service.  A failed spawn, or a job that exits with a failure before any check-in, destroys the ports of its names (the waiting requests die, so their clients get an error) and the next look-up starts the job again.  (The Mac's launchd registers the service and fails the spawn; the visible result for the client is the same, an error instead of a wait, and with the services unregistered a stand-in named on the command line keeps its name.)

**Fix 2, cache disk (`macdeps` cf2e38f):** `framework-resources.sh` looked for the ThumbnailsAgent in `QuickLookThumbnailing.framework/Versions/A/Support`, but macOS 26.7 has it as a real directory `Support` (the agent was never copied), and `quicklookd.app` landed only under `QuickLook.framework/Versions/A/Resources` while the job runs it from `QuickLook.framework/Resources` (the cache disk has no links).  Both fixed; the script now prints a WARNING when any program of a Quick Look job is missing from DEST.

**Verified (GPU VM, ISO 18 with the new launchd patched into a copy, `~/.pear/isotest/drp.iso`):** (a) with the old `cache.img` (no QL programs): clean boot, Finder, menu bar and desktop; launchd log shows 6 jobs not loaded (the 5 QL/ViewBridge ones and coreservicesd, which the rc script gives to `svc-stub` anyway); (b) with `cache2.img` (cache.img + the output of `framework-resources.sh`): the 5 jobs load, ViewBridgeAuxiliary starts, Finder fine; `E2E_QL_REMOTE=1 run-all.sh 20`: 27/31, text, folder, arrows, Esc, Cmd-Y, window all pass; the picture panel is the known empty glass (the service draws nothing; `Open with` button missing, PDF page text missing): the open issue above, not a hang.  A running stack cannot take the new launchd by hot swap reliably (one try left the Finder without a window): reboot instead.

**Making the cache disk with the Quick Look files (needs the Mac VM: `reims-ctl start mac`, ssh 2229):**
`sh macdeps/framework-resources.sh DEST [cache.img]` (DEST outside every repository, e.g. `~/.pear/macdeps-fw`; with the second argument it copies `DEST/System` and `DEST/usr` into the FAT32 image with mtools, VM stopped).  The disk needs about 25 MB more than before: the old test disk has 125 MB free after it.

## Glass Finder: "Can't load Display Bundles" (2026-12-07, glass/ql)

**Symptom (e2e s20 of glass/all):** the panel opens (title bar, share button) but the body shows the red text "Can't load Display Bundles" for text, folder and picture; the toolbar shows the words "Button Button".
**It is not the glass path.** The same Finder at SDK 26 and the classic one behave alike; what differs is the cache disk of the VM.  `QLDisplayBundleLoader _lookForDisplayBundles` (QuickLookUI, string "Can't load Display Bundles") scans the hard-coded path `/System/Library/Frameworks/Quartz.framework/Frameworks/QuickLookUI.framework/PlugIns`.  On the GPU VM (`~/.pear/isotest/cache.img`, booted by `apps/finder-cocoa/test/e2e/vmboot.sh`) that directory did not exist: the image holds only skeletons and the `*.qldisplay` executables come from `macdeps/framework-resources.sh` through the cache disk; `cache.img` never got them (only `cache2.img`, made for ISO 18, has them; `mdir -i cache.img ::System/Library/Frameworks/QuickLookUI.framework` is empty).
**Evidence:** `ls` on the VM: `QuickLookUI.framework/PlugIns/Text.qldisplay/Contents` empty, no `MacOS/Text`; after copying `~/.pear/macdeps-fw/System/Library/Frameworks/QuickLookUI.framework/PlugIns` into the four places (top level and `Versions/A` of the framework and of its Quartz.framework copy) the panel shows the real file text (`~/.pear/glass/ql/out/run-1324/s20-text.png`, Hardware report.txt as text).  The toolbar words "Button Button" are the missing `Resources/Assets.car` of QuickLookUI (macdeps brings it; not copied in this hot test).
**Fix:** `vmboot.sh` now copies `~/.pear/macdeps-fw` (`MACFW=dir`, `MACFW=none` skips) into a cache disk that lacks `Text.qldisplay/Contents/MacOS/Text` before the VM starts; a running VM can take the files with `tar -C $MACFW/System/Library/Frameworks/QuickLookUI.framework -cf - PlugIns | ssh ... 'tar -C <target> -xf -'` for the four targets (stream it: **`/tmp` of the VM is a 20 MB tmpfs**).
**Open:** pictures and folders still show the generic page (remote UI service, see above); the s20 slots of the fixture assume only five files on the Desktop, the VM's report files shift them.

## /tmp full wedges the whole glass session (2026-12-07)
The GPU VM's `/tmp` is a 20 MB tmpfs.  `SystemUIServer.log` alone reached 7.4 MB, with layer dumps and test binaries it was full: `WindowServer` could not bind `/tmp/WindowServer-ca.sock` after a restart, the glass Finder drew no desktop and the screen stayed grey (SystemUIServer at 40 % CPU).  Cure: free `/tmp` (truncate `SystemUIServer.log`, remove `layerdump-*.txt`), then restart the window server (`dbg/deploy-ws.sh`).  Check `ls /tmp/WindowServer-ca.sock` and `df /tmp` first when a session is grey.

## `exit(69)` of the view service: not the fence, not seen on ISO 28 (2026-12-13)

FINDER-PIXEL-DIFF.md (tail wave, 2026-12-09): the picture panel stays in `QLLoadingView` and `QuickLookUIService` exits with status `0x4500` once per opening.
The suspect was `createFencePort` returning no port (request `0x9d10`, answered by `carender-stub`).

**Where ViewBridge 26.7.2 calls `exit(69)`** (`llvm-objdump`, `movl $0x45, %edi`): `-[NSViewServiceApplication finishLaunching]` (`_CPSModifyConnectionNotifications` failed),
`_getWindowID` (window number < 1), `+[NSVB_AnimationFencingSupport _fenceContext]` (`contextWithCGSConnection:options:` gave nil),
`+_synchronizeDrawingAcrossProcessesOverPort:andPreCommitHandler:` (`createFencePort` gave 0 or -1), and two places in `allowSettingMousePointerImageInBackground`.

**What the client expects of `0x9d10`** (QuartzCore `__CASCreateFencePort`): id `0x9d74`, complex, size `0x38`, one port descriptor with received disposition `0x11`,
the `u64` fence name at `0x30`; or an error reply of size `0x24`.  `carender-stub` sends exactly that.  `-[CAContext createFencePort]` also returns 0 when the send
fails (`0x10000003` marks the context dead for good), when `mach_port_insert_right(COPY_SEND)` on the received name fails, or when `CA::Transaction::add_fence` refuses.

**Result on ISO 28** (private VM, 4 CPUs / 4 GB, launchd md5 `b8aacd72`, `kern.darwinator.exit_dump=69`): the panel of a PNG still stays in `QLLoadingView`
(`viewtree QLPreview`), but the service **stays alive** across more than ten openings and two fresh starts, with no exit status 69; 165 fence ports made, none failed.
The fence is not the cause of the blank panel, so nothing was changed in `carender-stub`.

**Not verified:** why the exit was seen on the 2026-12-09 stack.  That stack had the launchd from before `d` 26d136b / b608237 (one instance per job label), which could
start a second instance of the service for one look-up; this is an explanation to test, not a finding.

**Open:** why the panel stays in `QLLoadingView` although the service runs (the host builds no remote view of the service's window, see "The view service" above);
on the same run the text preview of `Beta.txt` was a blank white page.

## s20 at 20/23 (2026-12-14, ISO 28, Finder 6f30016, WindowServer main): two different faults

Measured on the shared GPU VM with the window server log switched on live (`/var/run/wsbsd/wsd.env`: `WSD_TRACE=1`, `WSD_WINLOG=1`, `WSD_TRACE_RAW=1`) and the Finder's `quicklook: watch` lines.

**1. The panel is sometimes never ordered in (text and folder checks).**
The panel is open for AppKit (`visible 1`), the window server has `ordered in 0`, and the screen shows no panel.  It does not happen on every opening.
Seen with: `Beta.txt` open and close, then `Alpha Folder` open (the panel window already exists and changes size).  Seen once in that sequence with the trace on.

* A good opening: the open effect runs (transition window, alpha steps), then AppKit sends transaction op `0x5b` (`OrderWindowGroupFrontConditionally`) for the panel.
* The bad opening: the same effect runs to its end and the transition window is ordered out, but **no order operation for the panel arrives**, neither inline nor in a CA-fenced transaction.  So the window server does not drop it: AppKit does not send it.
* Statically (QuickLookUI 26.7.2): the block of `-[QLPreviewPanel openingCompletionBlock]` calls `_openingAnimationOperationEnded`, `didFinishOpeningTransition`, then `_superMakeKeyAndOrderFront:` (which sends `makeKeyAndOrderFront:` to super).
* Possibly the same family as item 8 above (AppKit sends no order-out on the first close, the Finder repairs it with `SLSOrderWindow`), so AppKit's idea of the panel's ordering differs from the window server's.  **Not proven**: it is not known whether the completion block ran, or whether `NSWindow` believed the panel was already ordered in.  Next step: find which of the two (a Finder aid that logs the panel's state after the effect, or a decompile of the `NSWindow` ordering path for the condition that skips the SkyLight call, and what the server must answer or notify on order-out).
* Also seen: the first opening of a fresh Finder takes 2 to 12 s until the order operation; in one run the main thread logged nothing for 10 s after `beginPreviewPanelControl`.  s20 takes its picture 6 s after that line.

**2. The picture's preview stays in `QLLoadingView` (picture check).**
`-[QLPreviewDocument _loadWithDisplayBundleID:hints:remoteMode:]` asks `-[QLPreviewView shouldRemoteDisplayBundleID:]`; a remoted bundle becomes a `QLRemoteDisplayBundle`, which leads to `+[NSRemoteViewController requestViewController:fromServiceWithBundleIdentifier:connectionHandler:]` (the call was found in `_setupToolbarRemoteView:` and in `QLRemoteViewController`; the path from `loadWithHints:` to it was not traced).  `QuickLookUIService` starts, makes its windows (300 x 300) and stays alive and idle; no remote view appears in the Finder.  Text and folder panels are drawn inside the Finder, which is why they can work.  This is the open ViewBridge work of "The view service" above; which message of that exchange gets no answer is **not found**.  One Finder log of a long session also has `+[NSXPCSharedListener endpointForReply:...]: ... listener 'com.apple.view-bridge': Connection invalid` (not seen on a fresh Finder).

**Tried, not a fix:** the image without the `QuickLookUIService` job (job plist with a missing program, so the look-up fails at once).  The picture check still failed, and in that run the folder and picture panels hit fault 1, so it says nothing about the local fallback.

**Also:** with the session left in Dark, the folder's panel does show "6 bytes, 1 item", in grey too faint for the OCR of s20.  `OS_ACTIVITY_DT_MODE=enable` gives no `os_log` output here and hides the Finder's `NSLog` lines.

No code was changed.

## The remote view works (2026-12-14, second pass): fault 2 above is fixed

**Found by tracing the Mach messages** of the Finder, `QuickLookUIService` and `ViewBridgeAuxiliary` (DTrace in the guest: `fbt:darwinator:darwin_mach_msg:entry` for sends, `recv_msg_sz` for receives, the XPC dictionaries decoded on the host).  The broker answered the service's `joinPair:window:reply:` with `NSViewBridgeErrorIncorrectOwner`.

* `-[ViewService joinPair:window:reply:]` (ViewBridge 26.7.2) calls `owningProcess:forWindow:` and compares the pid with `[[self connection] processIdentifier]`.  The pid comes from `GetWindowRightHolder` (30016), then `ConnectionGetPIDAndVersion` (32001).
* The window server answered 32001 with the peer of the socket, which for a program of the Mac is `wsbridge`.  **Every pid the server tells a client is now the program's** (`wsd_conn_pid`: the pid of wsbridge's hello): 32001, the typing-focus process, the pid-style PSN and the connections of a pid.  Still with the peer's pid: the owner pid in the window list and in the event-tap list (SkyLight `server/sls_session.c`, `sls_tap.c`).
* The picture then drew with red and green exchanged over blue: the layer's image has format byte 2 (XRGB) and was read as BGRA.  Fixed in `ca_scene.c` (`to_bgra` order 3).
* WindowServer branch `fix/quicklook-owner-pid`; tests in `test_wire.c` and `test_surface_layer.c`.
* s20 now expects the panel to draw the picture, as a Mac does; "PNG image" is the text of the generic page (apps branch `fix/quicklook-remote-picture`).

**Verified** on a private VM (ISO 28 with apps 6f30016+window-leak fix, carender-stub of d `fix/carender-luma-port`, WindowServer 730fb29 + the fix): s20 22 of 23, the picture check passes and the colours are right.  The one failure was fault 1.  A full e2e run was not done.

**Fault 1 is still open**, now with more facts (Finder diagnostics, not committed).  Reproduced by opening the panel on `Beta.txt`, closing, opening on `Alpha Folder`, and repeating.  In a failed opening: `isVisible` 1, `isOpening` 0 (the completion block ran), `isOnActiveSpace` 1, no running window transform animation, `_reallyIsVisible` 0 (AppKit's window object does not say it is ordered in), and no order operation is sent.  Calling `orderWindow:relativeTo:`, or `orderOut:` then `orderFront:`, on the panel at that point does not order it in either (`QLPreviewPanel` overrides `orderOut:` and `orderFront:`).  The skip is in AppKit (`-[NSWindow _doOrderWindow:]` / `_reallyDoOrderWindowAboveOrBelow:`, 26.7.2); which branch takes it is **not found**.

**Test machine trap:** a restart of the desktop stack can leave `wsd-fb` (the framebuffer server) running, after which the GPU server cannot start ("daemon: process already running") and the screen stays on the boot logo.  Kill `wsd-fb` and remove `/var/run/WindowServer.pid` first.  Build the server for the GPU VM with `gmake full`; a plain `gmake` has no GL or KMS.

## The panel that never came to the screen: fault 1 is fixed (2026-12-14, third pass)

**Root cause: the window server threw away large CA-fenced transactions.**  SkyLight's transaction of a window that is ordered in with a CoreAnimation commit travels as
the payload of the context (command 8, key `SLSTxn`).  Above the inline limit CA does not put the bytes in the command stream: the data length is all ones and the bytes
are the next out-of-line descriptor of the message (`CA::Render::Decoder::decode_data`, QuartzCore 26.7.2: `n == 0xffffffff` / `-1` takes the next entry of the
decoder's out-of-line list).  `payload_cf` of `WindowServer/src/ca_scene.c` read that as "no data", so every operation of the transaction was lost, the order-front
too.  Whether a transaction is large depends on what else is in it, hence the intermittence.

This corrects the statement above that AppKit sends no order operation.  It does:

* A diagnostic build of the Finder swizzling `-[NSWindow _reallyDoOrderWindowAboveOrBelow:]`, `-[NSCGSWindow orderGroupFrontConditionally:]` and
  `-[_NSCGSWindowServerOrderingState conditionallyOrderGroupFront:withTimestamp:]` showed, in a failed opening: `_performSpecialWindowOrdering...` NO, app active, no
  batch ordering, the order-front queued and flushed into the SLS transaction (twice).
* The window server never decoded an operation for the panel; in a 200-byte commit the `SLSTxn` entry had the length `ff ff ff ff ff ff ff ff` and the message an
  out-of-line descriptor of 10039 bytes.
* So the static suspicion of an AppKit branch was wrong, and the Finder's repair of the first close (order out through SkyLight, apps 393b6fb) may have the same cause
  (an order-out lost in a large transaction); **that was not re-tested** and the repair stays.

The path in AppKit, for the next time: `_doOrderWindow:` -> `_reallyDoOrderWindow:` -> `_reallyDoOrderWindowAboveOrBelow:` -> `__NSSafeOrderFront` ->
`-[NSCGSWindow orderGroupFrontConditionally:]` -> `_NSCGSWindowOrdering` queue -> flushed at the CA pre-commit into an `SLSTransaction` -> (context entangled) payload
of that context's commit.

Fix: WindowServer branch `fix/quicklook-ool-txn` (on top of `fix/quicklook-owner-pid`), test in `test/test_surface_layer.c` (fails without the fix).

**Verified** (private VM: ISO 28, the window server of `fix/quicklook-ool-txn`, the Finder of apps main): the repro (desktop, `Beta.txt` and `Alpha Folder` in turn,
Space / Space) had the panel ordered in on 23 of 24 rounds; in the 24th the Space key never reached the Finder (no `beginPreviewPanelControl`), a separate matter.  Before
the fix a failure came within the first openings of s20.  **Not verified:** the shared GPU VM; a full e2e run; a lost Space key.

**Seen on the way, not fixed:** the window server does not decode transaction operation 112 of macOS 26.7.2 (`transaction op 0x458 not decoded`) and drops the rest of
that transaction, which in the log was an `OrderWindowGroupFrontConditionally` for another window.

s20 with the fix (same VM, one clean run): text, folder (`1 item`), Esc and the picture panel's opening pass; "the panel draws the picture itself" fails (the generic
page; this image has the stock `carender-stub`, not the one of d `fix/carender-luma-port` the earlier picture check used).  The arrow and Cmd-Y steps did not finish in
that run (the harness hung after the picture check, cause not looked at).

**Still open: the order-out of a closing panel.**  With the fix the Finder still logs `window N is hidden for AppKit but ordered in at the window server` after some
closes (its `SLSOrderWindow` repair covers it): the order-out of the panel did not reach the server.  It is not the out-of-line payload fixed here, or not only; the cause
is **not found**.

**Transaction operation 112 (follow-up, branch `fix/transaction-op112` of SkyLight and WindowServer).**  It is `EnsureSpaceSwitchToActiveProcess` and has no arguments
(`PKGTransactionOpcodeInfos` and `PKGTransactionEnsureSpaceSwitchToActiveProcess`, SkyLight 26.7.2).  The server now consumes it, so the order-front after it is applied
(`test_opset26`, fails without it; `gmake check` passes on FreeBSD).  It is not the cause of the lost order-out: a later capture lost the panel's order-out with no
undecoded operation in the log, and no order operation for the panel was found in the dumped commits.  That cause is still not found.

## The picture panel stays at the spinner: `fsgetpath` of the volume root (2026-12-15, ISO 29)

**Symptom** (full e2e of ISO 29, s20): a picture's panel drew only a tiny spinner and then ignored the arrows and Cmd-Y.

**Cause, in darwinator.**  `QuickLookUIService` was looping: its stack was `__CFURLCopyFileReferenceURLPath` calling itself, its memory grew by about 20 MB/s, and
DTrace showed `fsgetpath(fsid, 2)` failing with `ENOENT` hundreds of thousands of times.  darwinator answers `fsgetpath` from the paths of the ids that `getattrlist`
handed out, several file systems number their root 2, and only the newest entry of an id was checked.  The e2e test s33 mounts an image at `~/Documents/aclfs`; after
its unmount that stale entry hid `/` until the next reboot.  This also explains why the same preview worked on a fresh private VM.

**Fix** (darwinator `fix/fsgetpath-stale-id`): id 2 of the root volume is `/`, an entry of the volume of the fsid wins, and every entry of an id is tried
(`tests/c/syscalls.c`).

**Verified** on the GPU VM (ISO 29 with the new module loaded): after s33, s20 reaches "the panel draws the picture itself", and Down moves the selection and the panel
to the next file (checked by hand).

**Still open: the keys after the picture is drawn.**  With the fix the picture is drawn, but Down, Up and Cmd-Y then often do nothing (Down does work while the panel
still shows the spinner).  Traced with DTrace in `WindowServer`: a key reaches `ws_server_key`, no event tap holds it, and no window gets it (`push_event` is not
called).  In one opening a level 0 window of another program took the keyboard by appearing, the panel (level 3) never got a `set_key_window`, and when that window
went away the keyboard was nobody's.  WindowServer `fix/key-window-borrowed` gives a borrowed keyboard back to its lender (unit test), but **the panel still ignored
Down with it on the GPU VM**.  Next: find why the panel's own request to become key is not applied (suspect: `ws_set_key_window` refuses a window that is not on the
screen yet, and AppKit orders it in later in a transaction) and compare with the Mac.

## ISO 36: the picture preview aborts in libsecinit (2026-12-17, e2e s20 22/23)

Symptom: on ISO 36 (`dv16.iso`) the scenario s20 fails "the panel draws the picture itself" (and once also "the panel shows Beta.txt again"); the panel shows a small blurred page where the picture should be.  ISO 34 passes.
It is **not a flake**: 3 of 3 runs of s20 alone on a fresh ISO 36 boot (a private VM, the harness's own boot) fail the same check, and `/var/log/messages` has `QuickLookUIService ... died of signal 6 at 0x7ff81c261112` once per opening of the picture.

Cause (DTrace on `fbt:darwinator:darwin_abort_with_payload:entry`, the reason string read from the arguments, the stack symbolized with `darwinator/tools/a2s.py`): the abort is
`__libsecinit_initializer` -> `__libsecinit_appsandbox.cold` -> `abort_with_reason` with the text **"Failed to look up com.apple.secinitd. Session shutting down?"**.  QuickLookUIService is an
App Sandbox program; libsecinit reads its entitlements with `csops(CS_OPS_ENTITLEMENTS_BLOB)` and, when `com.apple.security.app-sandbox` is there, asks the Mach service `com.apple.secinitd`
for the sandbox.  pearOS has no secinitd.  Until 2026-12-15 the call answered ENOENT (the program looked unsandboxed, `__mac_syscall("Sandbox", ...)` accepts everything); darwinator
`c038fa0` (merge `feature/webkit-kernel`, in ISO 36, not in ISO 34: `git merge-base --is-ancestor c038fa0 a8a2f15` is false) made it answer with the real entitlements of the executable, as XNU.

Fix (darwinator main `b19e10a`): `kern.darwinator.entitlements` (default 0, loader tunable): 0 = ENOENT as before, 1 = the entitlements as XNU (for the WebKit work, which reads them).  Apple's behaviour
is the entitlement blob plus a running secinitd; the proper end state is a secinitd of our own in `d` (the wire of `com.apple.secinitd`, to be measured on the Mac VM), then the sysctl can default to 1.
Other App Sandbox programs of the Mac would have died the same way on ISO 36 (any Mach-O program whose signature carries the app-sandbox entitlement).
