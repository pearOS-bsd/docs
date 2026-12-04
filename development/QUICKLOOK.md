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

**Result on the VM (private copy of the ISO with the Finder of this work and the two darwinator fixes hot-loaded):** Space on `Beta.txt` opens Apple's panel with the title `Beta.txt` and the file's real text (`b`) in the Text display bundle; folder and picture not yet looked at; the arrows work through `handleEvent:` as on the Mac (not yet seen on pearOS).

**Open on pearOS (not Quick Look code):**
* Closing: the panel stays on the screen as "No items selected" (the window server keeps its render window: AppKit counts the window as hidden after ~8 s, `isVisible` NO, while `wswins` still lists it) and the final order-out of the panel is followed, in the two runs where it happened, by the Finder's windows disappearing from the window server (the boot splash shows: it is drawn while no desktop-level window exists, `server.c` `g_splash`); a Finder restarted after that never gets windows again (the known wedge of FINDER-E2E.md).  The panel's own open/close animations (zoom from the icon) run very slowly (8 to 15 s) on the VM; the transition window is created at (0,734).  Needs a look at the window server's order-out and transition handling (`SkyLight/server/sls_transition.c`, `sls_carender.c` render-window follow rule), not at the Finder.
* The panel's toolbar shows "Button Button" instead of the glyphs and "Open with TextEdit" (SwiftUI toolbar items without their resources), and the body is white in the light appearance.
* QuickLookUIService (the remote UI of the real Mac) is not used: the panel builds its UI in the Finder's process.

Files: `apps/finder-cocoa/FCQuickLook.m`, `macdeps/framework-resources.sh` (QuickLookUI service and display bundles), `darwinator/src/syscalls_compat.c`, e2e scenario `s20` (`apps/finder-cocoa/test/e2e/scenarios.sh`; not yet run: the GPU VM was locked), CI `apps/.github/workflows/finder-cocoa.yml`.
