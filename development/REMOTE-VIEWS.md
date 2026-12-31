# Remote views (ViewBridge): the Open and Save panels

A view service (here `com.apple.appkit.xpc.openAndSavePanelService`) builds the content of a panel in a window of its
own that is never on the screen. The program shows it through a `CALayerHost` in its panel window. Besides drawing, the
window server has three jobs.

## 1. Events go to the service's off-screen window

Traced with dtrace on macOS 26.7.2: the mouse events of a remote view reach the service itself
(`-[NSViewServiceApplication sendEvent:]`), in its own off-screen window, which has the frame of the panel; keys reach
the service first and what it does not handle goes back to the program through ViewBridge.

pearOS: the painter records where each `CALayerHost` was drawn (`ca_painted_hosts`), and `WindowServer` retargets
pointer events inside such a rectangle to the window of the hosted context. Keys go there when the remote view covers at
least half of the key window. The Mac decides keys through `BKSHIDEventDeliveryManager`; the half-window rule is a
stand-in, not Apple's behaviour.

## 2. The service is told that its view can be trusted

The content view of the panel is an `NSOpenAndSavePanelContentView`, a subclass of `NSOcclusionDetectionView`. While its
`occlusionReason` is not 0, OK, Save and New Document are disabled. Read from AppKit of macOS (x86_64 shared cache):

| `occlusionReason` | means |
|---|---|
| 1 | its layer contexts are not set up |
| 3 | `-[NSWindow _isEventShapeValid]` is NO |
| 4 | `-[NSWindow _isDrawnTrusted]` is NO and the event shape is not enough |
| 2 | no unobscured notification yet |
| 0 | usable |

Each of the three states comes from a window server notification to the process that owns the context:

| number | data | handled by |
|---|---|---|
| 818 | `{u32 context, u32 status}`; status 1 switch to a remote context, 2 event shape not valid, 3 event shape valid | the block that AppKit installs with `SLSInstallRemoteContextNotificationHandlerV2("NSWindow", ...)` |
| 1343 (1344: not trusted) | `{u32 context}` | `_windowDrawnTrustedChangedNotification` |
| 1319 (1318: obscured) | 16 bytes: `{u32 context, u32 0, u64 token}` | `_occlusionDetectionViewBecameUnoccluded` |

## 3. A covered view is not trusted

### What the Mac measures

Read from SkyLight, QuartzCore and AppKit of macOS 26.7.2 (x86_64 shared cache) with Zword.

| where | what it does |
|---|---|
| `create_frame_shape_above_for_window(window, trusted)` (SkyLight) | display region minus the **frame shape** of every window above the window in the order list; transparent pixels count. The trusted variant skips windows that an entitled process marked with `_CGXWindowSetTrustedForObscuring` |
| `ca_context_region::recalculate_unobscured_state` | unobscured = the region of interest (`-[CAContext setUnobscuredRegionOfInterest:]`) is contained in the unobscured region. Only on a change: the time is `mach_absolute_time` (0 when obscured), and 1319 (unobscured) or 1318 (obscured) goes to the owner with `{u32 context, u32 0, u64 time}` |
| `remote_region::recalculate_unobscured_state` | 1343 (drawn trusted) or 1344 (not) with `{u32 context}`, on a change |
| the CA render server | layers of the same tree above the host obscure too |
| MIG 30479 `ValidateUnobscuredRemoteRegionSecurityToken` (request `{context @0x20, u64 token @0x24}`, reply Boolean @0x24) | true only if unobscured now and since no later than the token. AppKit calls it from `-[NSOcclusionDetectionView validateNoOcclusionSinceToken:]`, and only when the view does not ignore window occlusion (see below) |

### The Open and Save panels ignore window occlusion

In the view service, `-[NSRemoteSavePanel(NSSavePanelLayout) _initContentView]` (AppKit `0x7ff8078accef`..`0x7ff8078acd47`) calls `setIgnoresWindowOcclusion:YES` on the panel's content view when `currentAppIsViewService`. So for these panels:

- `-[NSOcclusionDetectionView occlusionReason]` never returns 2: a window over the panel (1318) does **not** disable Open or Save. The button still acts, on the Mac's code as here.
- `validateNoOcclusionSinceToken:` answers YES without asking the window server (30479 is not called).
- Reasons 1, 3 and 4 still disable the buttons: a panel drawn translucent, transformed or dimmed (1344) cannot be used.

Seen live on pearOS (dv26 VM, probe in the panel service): the view holds `_roiIsUnoccluded = 0` (1318 arrived) and `_ignoresWindowOcclusion = 1`.

Observed on macOS 26.7.2 (VM, 2026-12-31; a host program with `NSOpenPanel` / `NSSavePanel`, clicks by the hypervisor, the service read with lldb):

| case | result |
|---|---|
| opaque or half-transparent window of another program over part of the panel | Open and Save act |
| host's panel window at alpha 0.6 (Open clicked) or 0.1 (state read) | `_isDrawnTrusted` 1, reason 0; Open acts at 0.6 |
| host's content view at alpha 0.6 (Save panel) | `_isDrawnTrusted` 1, reason 0; Save acts |

In the service `_ignoresWindowOcclusion` was 1 for both panels.

### What pearOS does

`sls_remote_views_check` (SkyLight `server/sls_carender.c`) looks at every hosted context before each mouse or key
press is delivered, on each pass of the main loop, and on 30479. `wsd.c` keeps the state per (owner, context) and
sends 818 once, then 1343/1344 and 1319/1318 on changes. A view is covered when:

- a window above the picture's window has its frame (or event shape) over the host rectangle; a render window (pearOS
  only, no counterpart on the Mac) counts where it has pixels or a blur;
- a layer of the hosting program's tree drew over the hosted picture, or clipped it (`ca_scene.c`, `host_compare`);
- the host rectangle is partly off the screen, or the view is in no window that is on the screen.

A window of the host that is not on the screen does not count, neither for nor against: before this, a second, unordered window that held the same context kept the view obscured for ever.

It is not drawn trusted when the window is transformed, warped, filtered, clipped or dimmed (not observed on a Mac). The alpha of the window does not count (observed, below).

Differences from the Mac: the region of interest is the whole host rectangle (stricter); the trusted-for-obscuring mark
(MIG 30480, `SLSWindowSetTrustedForObscuring`, which `-[DockBar activate]` of the Dock calls for its full screen window)
is accepted only from the Dock under `/System` (entitlements are not enforced yet); the cursor and screen zoom are not considered. `WSD_REMOTE_DEBUG=1` logs the changes.

Tests: `test/test_remote_cover.c` (windows), `test/test_remote_host.c` (layers).

Live tests on pearOS (dv26 VM, 2026-12-31): a window over the panel gets 1318 and the buttons stay enabled, as on the Mac; Open opens the file and Save writes it. With `_ignoresWindowOcclusion` forced to NO by a probe (a client that does not ignore occlusion), the covered view is disabled and `validateNoOcclusionSinceToken:` answers NO; uncovered, 30479 answers 1. 1344 also reaches AppKit and disables the buttons (seen when pearOS still sent it for window alpha).

The rest of the panel chain (job, bundle, directories, crashes fixed) is in [WEBKIT.md](WEBKIT.md), "Open and Save
panels".
