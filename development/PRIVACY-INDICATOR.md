# Camera access, the privacy indicator and the camera daemon (design)

Status 2026-12-15: **design only, plus the kernel part** (the device rule of `mac_rootless`, tested).  The camera
daemon, the indicator in WindowServer and the TCC check are not written.  Fraction really implemented: about 1 of 5
parts (kernel rule).  There is no camera on pearOS yet (`webcamd` is not in the image).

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

1. Record on the Mac VM: process, window, level and SkyLight messages of the dot, Apple's daemon name and entitlements
   (needs the Mac VM lock; `APPLE-DECISIONS.md`).
2. WindowServer: the indicator window and its registration message (the one Apple uses), tests in
   `WindowServer/test`, pixel comparison with the Mac's dot.
3. Camera daemon with a fake device (a file that produces frames) so that all fail-closed rows can be tested
   without hardware; test: kill WindowServer, kill the daemon, kill `tccd`.
4. `webcamd` in the image, protected, started only by the daemon; the `devices` list in the image's loader
   configuration, only when protection is on.
5. A real camera on the laptop: compare with the Mac's FaceTime camera behaviour.
