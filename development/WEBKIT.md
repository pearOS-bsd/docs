# WebKit on pearOS

pearOS runs Apple's WebKit (the Mac port) from the user's cache disk: JavaScriptCore, WebCore, WebKit and Apple's three
XPC services. No WebKit code of ours replaces Apple's. The fork [pearOS-bsd/WebKit](https://github.com/pearOS-bsd/WebKit)
is not built. Without the cache disk there is no WebKit.

Numbers below are for macOS 26.7.2 (WebKit 624.5.1.11.3).

## What works

| function | state |
|---|---|
| JavaScriptCore C API, all JIT tiers, WebAssembly with fast memory | works |
| `WKWebView` loading a string, a `data:` URL or a file, with JavaScript | works, the page is drawn in its window |
| `http://` by IP address, `localhost` or a name | works |
| `https://` | works for most sites tried; hangs on some (see Network loads) |
| Pafari | draws a local page and follows a link; the address field does not take text |
| Open and Save panels | a file is opened and saved through them in TextEdit; SwiftUI `fileExporter` writes its file (31 December 2026, see below) |
| `takeSnapshotWithConfiguration:`, `WKDownload`, cookies and cache across runs, scrolling, video, canvas, WebGL, WebGPU, WebRTC | not tested |

These results come from lab VMs with files copied in. They are not verified on a current ISO. The page animates at about
10 frames a second against 60 on a Mac (not investigated).

## What it needs

| need | where |
|---|---|
| the XPC bundles `com.apple.WebKit.{WebContent,Networking,GPU}` and the Resources of WebKit, WebCore and ShareKit (ShareKit's `SHKServicesOrder.plist` is read when a `WKWebView` is made) | `macdeps/framework-resources.sh`, from the user's Mac; never committed |
| real copies of `Resources` and `XPCServices` at the top of each framework (WebKit uses `CFBundleCreate` on those paths) | the same script |
| the XPC service jobs, with `_MultipleInstances` (one process for each `xpc_connection_create`; `xpc_connection_kill` is request 0x32c with `<bundle id>.<instance UUID>`) | `d` `darwin/webkit/launchd`, installed by `iso/build.sh` |
| `runningboardd` granting assertions of the domain `com.apple.webkit` (without them WebKit freezes its layer trees) | `d` `darwin/runningboardd` |
| entitlements from `csops` 7 and 16 (`kern.darwinator.entitlements`, default 1) | darwinator |
| `/usr/share/icu/icudt78l.dat` | cache disk |
| `com.apple.trustd` and the root certificates, for https | `Security`, installed by `iso/build.sh` |
| `com.apple.dnssd.service`, for host names | `d` `darwin/mdnsresponder` |

The sandbox accepts everything: WebKit's profiles and sandbox extensions are not enforced.

## Kernel facts WebKit depends on

* `mach_vm_map` (MIG 4811) with `VM_FLAGS_OVERWRITE` and no memory object replaces the mapping and honours `inherit`.
* The apple string `main_stack=` gives libpthread the main thread's stack.
* WTF registers Mach exception ports for every thread, with mask 0 allowed. A fault is sent as
  `mach_exception_raise_state` (2406/2402) with the 64-bit registers. `EXCEPTION_DEFAULT` and `_STATE_IDENTITY` are not
  supported.
* A forked child numbers its Mach port names above the parent's, so a stale name in its memory does not become a new
  port.
* Another thread's use of the port name `0x103` means the oldest thread of the process (libpas suspends the main thread
  by that name). `thread_suspend` of another thread does nothing.
* Darwin paths that start with `/.nofollow/` work (the "no symbolic link" check is not made).
* `pid_for_task`, `thread_switch`, `connectx`, `disconnectx`, `SCM_RIGHTS` alignment and the `IPPROTO_IP` option numbers
  are converted or implemented.
* NECP (`necp_open` 501, `necp_client_action` 502, `darwinator` `src/syscalls_necp.c`): Network.framework needs a path
  result before it makes a socket. `ADD_FLOW` must write `registration_id` and, for each statistics request,
  `stats_addr`, a block of the caller's memory that Network.framework writes counters into. If it is left unset the
  Networking process corrupts its own heap.
* `EVFILT_SOCK` delivers only `NOTE_CONNECTED`.

## Drawing

macOS 26 WebKit draws the page through the RemoteLayerTree: the UI process builds `WKCompositingLayer`s whose contents
are IOSurfaces from the GPU process. No remote `CAContext` is used for a plain page. An IOSurface arrives as a `Surface`
(type 0x39) of mode 1 that wraps another Surface.

Remote contexts (used by status items and hosted media): `+[CAContext remoteContextWithOptions:]` sends
`CASRegisterClient` (0x9d0a), the render server answers 0x9d6e with a random 32-bit context id, commits (0x9c42) start
`u32 seed, u32 context id, u64 time`. A `CALayerHost` is a layer object of class 0x1f in the other process's commit. A
context named by a `CALayerHost` is shown only inside it.

## Network loads

Some https pages never send their request: `https://pearos.xyz/bsd`, `https://example.com/`, and in a shorter test
`www.microsoft.com` and `www.cloudflare.com`. TLS 1.3 and the HTTP/2 preface of the first connection complete, the second
connection (which carries the request) does not appear, and after about 28 s the load fails with `-1005`. Excluded: QUIC,
the trust evaluation, the DNS answer (identical to a Mac's, including the 71-byte `ech`), removing `ech`, `alpn` and the
hints, a crash. Cause unknown.

Not done in NECP and not tested: UDP paths, listeners, Bonjour browsing, proxies.

## Host names

WebKit resolves names through Network.framework, which asks the Mach service `com.apple.dnssd.service` (job
`com.apple.mDNSResponder.reloaded`). The daemon is Apple's mDNSResponder-2600.140.3 built as a Mach-O program
(`d` `darwin/mdnsresponder`, `/usr/sbin/mDNSResponder`); it also serves `/var/run/mDNSResponder`. Our code is the XPC
entry `dnssd_front.c`. Missing: encrypted DNS, DNSSEC, scoped resolvers from configd, the control and log services.

The wire format is that of Apple's open source (`dnssd_xpc.[ch]`, `dnssd.c`, `dnssd_server.c`), a plain XPC connection:

| message | keys |
|---|---|
| client `getaddrinfo` | `command`, `id` (uint64), `params` {`hostname`, `flags`, `interface_index`, `protocols` (these three required, else -65540), `service_scheme`, `delegate_id`, `use_failover`, `log_privacy_level`, `need_encryption`} |
| reply | `error` (int64, 0 = started) |
| server, later | `id`, `error`, `results`: array of {`error` (0 or -65554), `flags` (2 = add), `interface_index`, `rname` (after CNAMEs, with trailing dot), `rtype` (1, 28, 64, 65), `rclass`, `rprotocol` (1 = unicast DNS), `rdata`, `cname_update`, `negative_reason`} |
| client `stop` | `command`, `id`; reply `error` |
| server `keepalive` | `command`; the client replies |

`localhost` answers with interface index 4294967295 and protocol 0.

## Pafari

Pafari uses public API only: `WKWebView`, `WKWebViewConfiguration`, `WKWebsiteDataStore`, `WKNavigationDelegate`,
`WKUIDelegate`, `WKDownload`, `takeSnapshotWithConfiguration:`, `pageZoom`, back, forward, reload and KVO of `title`,
`URL`, `loading`, `estimatedProgress`, `canGoBack`, `canGoForward`. See [apps/pafari.md](apps/pafari.md).

* `SafariPlatformSupport.framework` looks up `com.apple.SafariPlatformSupport.Helper` in a tight loop if nothing serves
  it. `d` `darwin/xpcstub` serves the name and answers with empty dictionaries.
* The address field takes no characters. It also asks the remote view services (see the panel below);
  `BKHIDEventDeliveryManager` and the input services are missing.
* A cross-origin click was seen to leave two new WebContent processes idle (not investigated).

## Open and Save panels

Open and Save work: a file is chosen and opened, and a new document is saved (31 December 2026, private VM; state at the end
of this section and [REMOTE-VIEWS.md](REMOTE-VIEWS.md)).

The chain: the program connects to `com.apple.appkit.xpc.openAndSavePanelService` (Apple's bundle from the cache disk;
job in `d` `darwin/appkit-xpc`, bundle copied to `/tmp/big/appkit-xpc` because `launchd` does not start it from the
framework path) through ViewBridge. The service builds the panel.

| fact | value |
|---|---|
| Mac's node of `/` | `FIDSNode 'Untitled'`, `file:///.file/id=<vol>.2/`; the root directory has object id 2 (darwinator does the same, including `ATTR_CMNEXT_LINKID`) |
| Mac's node of `/dev` | nil (`MakeChild` returns an empty node; devfs is `nobrowse`, `UF_HIDDEN`); pearOS accepts it without volume information and crashes on it |
| `csops` for an unsigned program | -1 / `EINVAL`; `ENOENT` makes AppKit refuse the panel |
| mounts | tmpfs and nullfs report the data volume's device and are hidden from `getfsstat`; their file ids carry the mount number |
| directories the service needs | `/Library/Containers`, `~/Library/Containers`, `~/Library/Group Containers` |
| server of `com.apple.windowserver.remote-view-events` | the Mac's WindowServer, through `BSServiceDomains` in its Info.plist (`BKSHIDServices`, Mach name `com.apple.backboard.hid-services.xpc`, services `BKHIDEventDeliveryObserver`, `BKHIDEventDeliveryManager`, `com.apple.windowserver.remote-view-events`) |

`d` branch `feat/hid-services` serves that name (not merged; an Objective-C program that must be built on a Mac, so the
image build cannot make it). The service still starts without it.

**The crashes, found and fixed (29 December 2026).** On a Mac `stat("/dev").st_dev` equals `statfs("/dev").f_fsid.val[0]`; darwinator ran the devfs
device through its major/minor translation in `stat` only (`ff000000` against `7100ff00`), so `kCFURLVolumeURLKey` failed for `/dev` (CFError 4), DesktopServices made a
node without volume information and the service died in `TNode::GetPermissions`. Fixed in darwinator (`darwin_from_dev`, test `tests/c/mounts.c`). Two other faults seen on
the image of 19 December: `~/Library/Containers` missing (the service died in `TNode::GetPath`; `iso` makes it at every session start, `launchd/libexec/common.sh` `home_library`, also in a home kept from an older image), and the login window
taking no keys (WindowServer). Seen again on 1 January 2027 on the same image: without the folder the service dies in
`TNode::GetFullPOSIXPathDetails`; with the folder but the image's old module it dies in `TNode::RemoveExtendedProperties`
(no volume info). A module put in the ESP is not loaded there: check `kldstat -v` first. **The blank panel, found and fixed (30 December 2026, WindowServer `78fea3b`).** The service's content is shown in the
program's panel window through a `CALayerHost`. The painter follows the host and, at the first glass backdrop (the
sidebar's), moves what is painted so far to the window's "under" surface. The glass walk did not follow hosts, so the
window had no glass shape, and the compositor drew "under" only for windows that had one. The walk now follows hosts, and
"under" is drawn with or without a shape (tests `test_glass_host`, `test_under`).

The same image also needs `/System/Library/LaunchAgents/com.apple.imklaunchagent.plist` (current `iso`,
`wsbsd_macdeps`, writes it) and the job of `d` `darwin/inputmethodkit`. HIToolbox's `isLaunchdOptionInv` is true only when
that file and `imklaunchagent` exist. Without them the program does not use XPC for input methods,
`-[NSViewServiceMarshal semaphoreForViewBridgePrivateMode]` returns nil, and the service aborts on the first event it gets
(`unable to create semaphore (hostWindowModalSessionStatus:)`, signal 4).

Verified on a VM of the 19 December image with these files and jobs added by hand: File > Open in TextEdit shows the
panel (columns, path pop-up, search, Cancel, Open), with and without `hid-services`.

**Clicks, the Save sheet, the disabled buttons and saving, fixed (31 December 2026).** Four faults, one after the other:
events went to the program's window and not to the service's (WindowServer, SkyLight); the Save sheet was ordered under
its parent's render window (WindowServer); OK, Save and New Document were disabled because the service was never told that
its view can be trusted (WindowServer); and saving failed with `NSPOSIXErrorDomain` 2 because darwinator refused a
sandbox extension for a file that does not exist yet (darwinator, test `tests/c/sbxext.c`; a Mac issues it with the
directory's device and file id). Verified on the 19 December image with current WindowServer and darwinator and the jobs
added by hand: TextEdit opens a file from the Desktop and saves a new one to Documents; a SwiftUI program with
`fileExporter` shows the sheet and writes the file under a name typed into it. The report that
`com.apple.appkit.xpc` crashes with `fileExporter` did not reproduce here.

Still open: keys reach the panel only after a click in it (a Mac focuses the name field at once); the sidebar is empty;
TextEdit's formats show as `NSRTFPboardType` and `NSStringPboardType`.

**Events of a remote view, traced on macOS 26.7.2 (30 December 2026, dtrace on `openpanel` and on the service while an `NSOpenPanel` was up):**

| fact | observed |
|---|---|
| windows | the host has the panel window on the screen; the service has a window with the same frame (888x448 at 196,93) that is not on the screen |
| mouse | the window server gives the events to the service itself: `-[NSViewServiceApplication sendEvent:]`, event window = the service's window, location relative to that window |
| the host's part | it gets `mouseMoved:`, then `serviceViewReceivedLeftMouseDown:` over ViewBridge and makes its own click (`-[NSRemoteView _sendWindowFakeClick:why:]`) |
| keys | the service gets them first; what it does not handle goes back to the host (`+[NSRemoteViewMarshal handleEventAsHost:fullDispatch:reply:]`, then `forwardKeyboardEvent:withSemaphore:`) |
| who asks for the keys | the host, when the panel opens: `-[BKSHIDEventDeliveryManager deferEventsMatchingPredicate:restrictedToEventDescriptors:toTarget:withReason:]`; neither program called a `SLS*KeyFocus*` function |
| remote view events | the host activates `SLSRemoteViewEventClient` (service `com.apple.windowserver.remote-view-events`) |

pearOS's window server routes pointer events this way; its rule for keys is simpler than the Mac's (REMOTE-VIEWS.md).

## Test and debug

`tests` repository, `webkit/`: `run.sh`, `kern` (kernel checks), `jsc`, `wk.sh` (a `WKWebView` load; `WKURL=` for a URL),
`calayerhost/` (`wkwin`, `httpd.c`, `openpanel.m`, `fidsprobe.m`, `volprobe.m`, `symaddr.c`).

* `openpanel` environment: `PANEL_OSLOG=1` prints its os_log lines, `PANEL_STACK=1` the stack of each refusal,
  `PANEL_DIR=` the start directory.
* A test web server must serve connections in parallel: WebKit opens an idle second connection.
* `sysctl kern.darwinator.necp_trace=1` logs NECP calls.
* `DYLD_INSERT_LIBRARIES` does not work on programs that load frameworks from the cache. To hook the panel service, add
  an `LC_LOAD_DYLIB` to a copy of it (`calayerhost/addlib.py`).
* When `dmesg` loses the death report, use
  `dtrace -n 'proc:::signal-send /args[2]==11/ { ustack(); }'` and resolve with `symaddr`.
* Extract a framework from the cache on Linux with DyldExtractor (`dyldex -e PATH -o OUT cache`; wrap
  `objc_fixer.fixObjC` in `try`). Local symbols are lost. Subtract the slide (`procstat -v`) from runtime addresses.

## Source build of the fork

* The fork has a CMake build of the Cocoa port (`CMakePresets.json`: `mac`, `mac-release`). It needs Xcode, its Metal
  toolchain and Swift, so it cannot be built on pearOS. The public SDK is completed by
  `WebKitLibraries/SDKs/macosx26.0-additions.sdk`.
* The tag that matches the cache is `WebKit-7624.5.1.11.3`.
* Sources of `main`: JavaScriptCore with WTF and bmalloc 105 MB, WebKit 59 MB, WebCore 133 MB, ThirdParty 839 MB.
* WebCore and JavaScriptCore contain LGPL 2.0/2.1 files; a shipped build of the fork must follow that licence. Running
  Apple's binaries from the user's disk is not affected.
* Without the cache disk, JavaScriptCore needs only libSystem, libobjc, libc++, ICU, CoreFoundation and Foundation
  (`Source/cmake/OptionsJSCOnly.cmake` is the port to use). WebKit needs far more: its four frameworks have 3,711 imports
  from the system, including private CoreAnimation and CoreGraphics calls.
