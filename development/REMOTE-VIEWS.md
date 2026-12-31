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

pearOS: `wsd_remote_context_hosted` (WindowServer `src/wsd.c`) sends the three once when a context is painted through a
`CALayerHost` of another process and its owner listens for 1319.

**Difference from the Mac.** The Mac's window server sends these only while the view really is unobscured and drawn
trusted, and takes them back (1318, 1344) when something covers it. pearOS does not check coverage yet, so a program
could cover a panel and take a click meant for something else. This protection is still to be written; it belongs to the
window server's sandbox work.

The rest of the panel chain (job, bundle, directories, crashes fixed) is in [WEBKIT.md](WEBKIT.md), "Open and Save
panels".
