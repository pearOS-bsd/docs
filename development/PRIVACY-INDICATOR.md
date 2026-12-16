# Camera access, the privacy indicator and the camera daemon (design)

Status 2026-12-15 (round 4): added to the daemon: the peer at the WindowServer socket must be the executable built in (`/usr/local/sbin/WindowServer`) running as the socket's owner, and session and TCC are asked again every 2 s while a client holds the camera (tccd killed or hung, permission revoked, session changed: the client is told `revoked`, the device closes, then the dot goes); 34 checks in `run_backends.sh`.  Still not done: the lock-screen row (our stack has no lock screen / loginwindow state to ask, Apple's mechanism is not observed), everything that needs the Mac VM (it was running for another agent again).  Round 3: **kernel rule, WindowServer indicator and the camera daemon exist; the Apple side is still not observed** (the Mac VM was in use by another agent, so none of the "open" rows below could be filled).  Fraction really implemented: about 3 of 5 parts: (1) kernel device rule, (2) camera daemon core, its three backends and every fail-closed row tested against fakes, (3) the indicator in WindowServer with its owner and entitlement check.  Not done: (4) TCC through Apple's XPC wire (the daemon runs `tccd -check`, the CLI of our tccd, and accepts only `auth_value 2`), (5) the client front (Apple's camera service name and messages), frames, `webcamd`.  There is no camera on pearOS yet.

What is where:

| part | where | test |
|---|---|---|
| device rule | `darwinator/rootless/mac_rootless.c` | `rootless/tests/run.sh` (root refused, entitled `cat` allowed, other entitlement refused) |
| indicator | `WindowServer/src/indicator.c`, `include/ws_indicator.h`, hooks in `src/wsd.c` (drawn after the scene on every frame, `ws_server_overdraw` for the damage path, gone with its connection) | `test/test_indicator.c` (entitlement, colours, owner, 2x), `test/test_props.c` (the request over the wire: refused without entitlement 1010, bad kind 1001, bad size -304), run against the real WindowServer on FreeBSD |
| camera daemon | `d/bsd/cameracaptured` (plain C, static) | `test_core` (one case per row of the table below), `test/run_backends.sh` (real parts, fake WindowServer / tccd / device, real processes: 25 checks), CI on Linux and FreeBSD (`d` workflow `cameracaptured`), and the real daemon with the real kernel rule in `rootless/tests/run.sh` (entitled: gets the device; the same binary without the entitlement: kernel refuses, client gets "device", the dot is withdrawn; window server killed: the client is told; the open and the close of the device are seen directly only in the unprotected runs, because a protected program cannot be inspected with `fstat`) |

The registration message is **not Apple's**: it is id 59001, size 0x28, kind u32@0x20 (1 camera, 2 microphone), on u32@0x24, reply code 0, 1010 (no entitlement), 1001 (bad kind).  Apple's own message (a SkyLight request that the camera daemon sends) is not observed; when it is, this message is replaced, the structure stays.  Who may send it: the peer of the socket (`LOCAL_PEERCRED`, not what the client says about itself) whose protected executable carries `com.apple.private.camera` (camera) or `com.apple.private.microphone` (microphone) in `com.apple.rootless.entitlements`; no attribute, no dot (fail closed, also on a system without the policy).  The dot: a disc of 5 points at the top right (green for the camera, orange for the microphone, green wins), the place and colours are the ones of a Mac but not measured against it.

## Goal

What macOS promises: no program sees the camera (or the microphone) without the user's permission, and whenever a
camera is in use a dot is on the screen that the program cannot hide.  On pearOS the same promise has to hold even
against root, because a camera that root can open is a camera that any privilege escalation can open.

## What is known about Apple's side

| fact | source | status |
|---|---|---|
| WindowServer owns the indicator geometry: `MenuBarPrivacyIndicatorInset` (30644, reply = inset of the menu bar on a display), `SetSuppressPrivacyIndicatorOnExternalDisplays` (30594), `GetSuppress...` (30596), `AllowPrivacyIndicatorSuppression` (30595) | `SkyLight/include/sls_msgids.h`, decompiled SkyLight of macOS 26 (`SkyLight/server/sls_sessctl.c` answers 30644) | known, answered by our WindowServer |
| suppression is gated: a program must be allowed first (30595) | same | known |
| the TCC services are `kTCCServiceCamera` ("Camera") and `kTCCServiceMicrophone`; `ExternalCameraMedia` exists | `research/docs/TCC-WIRE.md` (tccd database of the Mac) | known |
| which process draws the dot, its window level, and what message tells WindowServer to show it | not observed | **open**: the Mac VM was locked by another agent in this round; find it with the layer dump (`Solarium/tools/layer-dump`) and the SkyLight message trace while the Mac's FaceTime uses the camera; record it in `APPLE-DECISIONS.md` |
| the name and entitlements of Apple's camera daemon (`cameracaptured`, `appleh13camerad`, `VDCAssistant` on Intel) | not observed | **open**: `otool`, `codesign -d --entitlements` on the Mac; the names below are provisional |

Owner decision (2026-12-15): the green dot is drawn by WindowServer, and the camera daemon fails closed.  The open
items above can change names and message ids, not the structure below.

## Structure

```
app --(XPC, the Mac's camera service name)--> cameracaptured --(TCC check on the audit token)--> tccd
                                                     |  (1) asks WindowServer for the indicator, keeps the connection open
                                                     |  (2) only then opens the device
                                                     v
        webcamd / the USB camera node  <--  only the daemon (entitled) may open it  [mac_rootless]
                                                     |
WindowServer: draws the dot above everything (own level), removes it when the daemon's connection dies
```

1. **Kernel (done).**  `security.mac.rootless.devices="video*:com.apple.private.camera;usb/*:com.apple.private.camera"`
   in the loader configuration: any open (read or write) of a matching device node by a program without that
   entitlement is refused, also for root, and counted.  The entitlement is an attribute of a protected executable
   (nobody can add one while protection is on) and the program runs like a set-uid one (no `LD_PRELOAD`).  Tested
   (`darwinator/rootless/tests/run.sh`: root refused, entitled program allowed, a program with another entitlement
   refused).  The rule is by device name, so `devfs` rules and links do not get around it.  To be listed for a real
   camera: `video*`, the raw USB nodes `usb/*` and `ugen*` that `webcamd` uses, and `/dev/cuse*`-style nodes if
   `webcamd` exports through cuse.  Protection must be on (`csrutil enable`): with it off, root may open everything,
   as on a Mac with SIP off.
2. **Camera daemon (not written).**  The only program with `com.apple.private.camera`.  Static or fully protected
   (it and `webcamd` live in protected directories).  For every client request it
   1. takes the audit token of the XPC peer (not a pid), asks `tccd` for `kTCCServiceCamera` for that client's
      code identity (prompting is `tccd`'s job, as on a Mac);
   2. asks WindowServer to show the indicator and **waits for the answer**;
   3. only then opens the device and hands frames to the client (IOSurface / shared memory as AVFoundation expects);
   4. closes the device when the last client goes, then withdraws the indicator.
3. **Indicator (not written).**  A window owned by WindowServer itself (no client can create, move, hide or cover
   it: a level above every client level, excluded from capture and from `NSWindow` enumeration, drawn on every
   display, not inside the menu bar area that a full-screen app can hide).  Its life is tied to a Mach connection of
   the daemon: when the daemon exits or crashes the port dies and the dot goes with it, but then the kernel has
   closed the device too (the daemon's descriptors).  Suppression on external displays only for a connection that
   30595 allowed, as on the Mac.
4. **TCC (exists as a service plan, `research/docs/TCC-WIRE.md`).**  The decision store is Apple's `TCC.db`.
5. **Client side.**  AVFoundation / CoreMediaIO talk to the daemon through Apple's own frameworks (the Mac's
   `CoreMediaIO` loads a DAL plug-in, `AVCaptureDevice` asks `tccd`); our part is the service and the camera
   plug-in, not new client API.

## Fails closed

| what goes wrong | result |
|---|---|
| WindowServer does not answer or refuses the indicator | the device is not opened; the client gets the error a Mac gives when the camera is unavailable |
| `tccd` is down or answers "unknown" | denied, no prompt shown by the daemon |
| the daemon crashes with the device open | descriptors close, WindowServer sees the port die, removes the dot |
| WindowServer crashes or restarts while a camera is open | the daemon sees its connection die and closes the device **first**; it opens again only after a fresh indicator registration |
| the daemon is replaced or changed on disk | it is a protected file: root cannot write it; with protection off the policy does not hold (documented limit) |
| something else opens the node | refused by `mac_rootless`, counted in `security.mac.rootless.denials`, logged |
| a client asks for the camera while the screen is locked or the session is not the console one | denied (same as on a Mac: the camera belongs to the active session) |

Nothing in this list has a "fail open" path: a missing piece means no camera.

## What stays outside

- Without verified boot a person with the loader prompt can boot with protection off (see `SIP.md`, limits).
- The microphone is the same pattern (`coreaudiod` already exists as a branch, `feature/coreaudiod`): the orange dot
  uses the same WindowServer window with another colour; the device rule needs the `pcm`/`dsp` nodes, which are also
  used by every sound program, so the microphone rule is **not** added until the audio daemon is the only client.
- A hardware LED, if the camera has one, is the camera's own business.

## Plan (in order)

1. Record on the Mac VM: process, window, level and SkyLight messages of the dot, Apple's daemon name and entitlements (needs the Mac VM lock; `APPLE-DECISIONS.md`).  **Still open.**
2. WindowServer: replace message 59001 with Apple's registration; pixel comparison with the Mac's dot.  The window itself exists as a frame overlay, not yet as a window that `CGWindowListCopyWindowInfo` hides (it must not be enumerable); to do.
3. Done: the camera daemon with a fake device and a test per row (kill the window server, kill the daemon; tccd missing, hung, "unknown").  Done in round 4: kill `tccd` while a session is open (rechecked every 2 s, the client is dropped), the check that the peer at the WindowServer socket is the real WindowServer (executable and owner; a different peer is never sent a request).  Not done: the lock screen row.
4. `webcamd` in the image, protected, started only by the daemon; the `devices` list in the image's loader configuration, only when protection is on.
5. A real camera on the laptop: compare with the Mac's FaceTime camera behaviour.
