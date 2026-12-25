# Quick Look

Space, Cmd-Y, File > Quick Look and Opt-Cmd-Y (Slideshow) open Apple's `QLPreviewPanel` (QuickLookUI from the
shared cache) on the selected items of the Finder, on the desktop and in the four views. The Finder is the data
source and delegate. Code: `apps/finder-cocoa/FCQuickLook.m`. Test: e2e s20.

## What Apple's Finder does

From the decompiled Finder of 26.7.2 and from observation.

| What | Behaviour |
|---|---|
| panel | `+[QLPreviewPanel sharedPreviewPanel]`, not subclassed |
| `cmdQuickLook:` | closes the panel if it shows, else opens it; Slideshow enters full screen |
| responder chain | `FIFinderView` accepts control and hands it to one `TQLPreviewWindowController` |
| items | the selected nodes, without trash roots and iCloud roots; folders allowed |
| zoom | `sourceFrameOnScreenForPreviewItem:` and `transitionImageForPreviewItem:contentRect:` from the active view; zero and nil if the panel was not opened by this window |
| keys | `previewPanel:handleEvent:` sends key downs to the Finder window; arrows move the selection and the panel follows |
| panel's keys | Space, Esc, Cmd-Y close it |
| menu | `Quick Look` or `Close Quick Look`, `Slideshow "name"`; both disabled with no selection; nothing in the View menu |
| several items | back, forward and grid buttons; opens on the item selected last |

Ours matches these on the Mac. Not compared: the exact zoom rectangle, the transition image's `contentRect`, the
order of items with several selected.

## What the panel needs on pearOS

| Need | Where |
|---|---|
| `QuickLookUI.framework` `PlugIns`, `XPCServices` and `Resources` (`Assets.car`, loctables) from the owner's Mac, in `Versions/A`, the top level and the copy under `Quartz.framework`. Display bundles are loaded from the fixed `Quartz.framework` path | `macdeps/framework-resources.sh`. Put files at the real `Versions/A` paths: replacing the `Frameworks` link breaks `dlopen` of ImageKit |
| `sandbox_query_approval_policy_for_path` returning length 0 (the Finder's client id is checked in process) | darwinator |
| `setiopolicy_np` that keeps its values (NSFileCoordinator asserts otherwise) | darwinator |
| `SetWindowListAlpha` with AppKit's 44 byte form (window at 0x20, alpha at 0x24) | `WindowServer/src/wsd.c` |
| transaction data passed out of line (length all ones: take the next descriptor), and operation 112 (`EnsureSpaceSwitchToActiveProcess`) consumed | `WindowServer/src/ca_scene.c`; otherwise a large transaction loses its order-front |
| pids in replies being the program's, not `wsbridge`'s (ViewBridge compares them) | `WindowServer` `wsd_conn_pid` |
| image format byte 2 (XRGB) | `ca_scene.c` |
| `fsgetpath` of id 2 of the root volume answering `/` | darwinator |
| `secinitd` (QuickLookUIService is sandboxed and libsecinit aborts without it) | `d/darwin/secinitd`, required by `iso/build.sh`; see `SECINITD.md` |

A plain read under NSFileCoordinator works without an access arbiter.

## The view service

The panel's UI for pictures, PDF and folders is `QuickLookUIService.xpc`, started by name by the Finder's
libxpc. It is one instance per host. It connects to `ViewBridgeAuxiliary`, which brokers the listener endpoints;
the panel shows the service's layer through a `CALayerHost`. Around it run `quicklookd`,
`QuickLookUIHelper` and `ThumbnailsAgent`.

On pearOS:

* launchd (`d/darwin/launchd`) starts a job named by the bundle id on an application look-up, and answers
  libxpc's requests 0x2c7 (bootstrap with the creator's audit token) and 0x2ce (the `XPCService` dictionary). A
  job whose program is missing is not loaded, so its names fail at once.
* darwinator answers `csops` for unsigned programs as XNU (PIDOFFSET is 8 bytes).
* The jobs are in `d/darwin/quicklook/launchd` and `d/darwin/viewbridge/launchd`; `iso/build.sh` installs them,
  `macdeps` brings Apple's programs.

## State

Works: text, folder and picture previews, Space, Esc, Cmd-Y, arrows, desktop and window views.

Open:

* After a picture is drawn, Down, Up and Cmd-Y often do nothing: the panel does not become the key window.
* The order-out of a closing panel is sometimes lost. The Finder orders the window out itself 1.2 s after
  `endPreviewPanelControl:` (it logs `window N is hidden for AppKit but ordered in at the window server`).
* The panel sometimes opens blank until it is closed and opened again.
* The close and full screen buttons of the panel draw nothing (layered symbols; `FINDER-PIXEL-DIFF.md`).
* "Open with" for every type, icon thumbnails.

Not verified: s20 on an image that has secinitd.

## Debugging

* `/tmp/finder-debug`: the Finder's `quicklook:` lines.
* `WSD_TRACE=1`, `WSD_WINLOG=1` in `/var/run/wsbsd/wsd.env`.
* `kern.darwinator.exit_dump=N` prints the stack of a program that exits with status N.
* The test VM's `/tmp` is a 20 MB tmpfs. A full `/tmp` leaves the screen grey: check `df /tmp` first.
* Kill `wsd-fb` and remove `/var/run/WindowServer.pid` before restarting the GPU window server (built with
  `gmake full`).
