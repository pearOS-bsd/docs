# Camera access, the privacy indicator and the camera daemon

The promise is the one of macOS: no program uses the camera or microphone without permission, and while a camera
is in use a dot is on screen that the program cannot hide. On pearOS it must also hold against root. There is no
camera on pearOS yet.

## State

| Part | Where | State |
|---|---|---|
| device rule | `darwinator/rootless/mac_rootless.c` | done, tested (`rootless/tests/run.sh`) |
| indicator | `WindowServer/src/indicator.c`, `include/ws_indicator.h`, hooks in `src/wsd.c` | done, tested (`test/test_indicator.c`, `test/test_props.c`); drawn over every frame, not yet a hidden window of its own |
| camera daemon | `d/bsd/cameracaptured` (C, static) | core and three backends tested against fakes (`test_core`, `test/run_backends.sh`, CI `cameracaptured`) and with the real kernel rule |
| TCC | the daemon runs `tccd -check` and accepts only `auth_value 2` | Apple's XPC wire not used |
| client front | Apple's camera service name and messages, frames, `webcamd` | not written |

## What is known about Apple's side

| Fact | Source |
|---|---|
| WindowServer owns the indicator geometry: `MenuBarPrivacyIndicatorInset` (30644), `SetSuppressPrivacyIndicatorOnExternalDisplays` (30594), `GetSuppress...` (30596), `AllowPrivacyIndicatorSuppression` (30595, required before suppression) | `SkyLight/include/sls_msgids.h`, decompiled SkyLight |
| TCC services `kTCCServiceCamera`, `kTCCServiceMicrophone`, `ExternalCameraMedia` | `research/docs/TCC-WIRE.md` |
| which process draws the dot, its level and message; the name and entitlements of Apple's camera daemon | not known |

## Design

    app --(XPC, the Mac's camera service name)--> cameracaptured --(TCC check on the audit token)--> tccd
                                                   | 1. asks WindowServer for the indicator, keeps the connection
                                                   | 2. only then opens the device
                                                   v
                        webcamd / USB camera node  <-- only the entitled daemon may open it (mac_rootless)

    WindowServer draws the dot above everything and removes it when the daemon's connection dies

**Kernel.** `security.mac.rootless.devices="video*:com.apple.private.camera;usb/*:com.apple.private.camera"` in
the loader configuration refuses any open of a matching node by a program without the entitlement, root
included. The entitlement is an attribute of a protected executable, and such a program runs like a set-uid one.
Protection must be on (`csrutil enable`). For a real camera list `video*`, `usb/*`, `ugen*` and cuse nodes.

**Indicator request.** A message of our own, not Apple's: id 59001, size 0x28, kind u32 at 0x20 (1 camera, 2
microphone), on u32 at 0x24; reply 0, 1010 (no entitlement), 1001 (bad kind). The sender is identified by
`LOCAL_PEERCRED`, and its protected executable must carry `com.apple.private.camera` or
`com.apple.private.microphone` in `com.apple.rootless.entitlements`. The dot is a 5 point disc at the top right,
green for camera, orange for microphone, green wins. Position and colours are not measured against a Mac.

**Daemon.** For each request it takes the audit token of the peer, checks TCC, asks WindowServer for the
indicator and waits for the answer, opens the device, and withdraws the indicator after closing it. The peer at
the WindowServer socket must be `/usr/local/sbin/WindowServer` running as the socket's owner. Session and TCC are
checked again every 2 s; on a change the client gets `revoked` and the device closes, then the dot goes.

## Fails closed

| Failure | Result |
|---|---|
| WindowServer refuses or does not answer | device not opened |
| `tccd` down or "unknown" | denied |
| daemon crashes with the device open | descriptors close, the dot is removed |
| WindowServer crashes while a camera is open | the daemon closes the device first and registers again before reopening |
| daemon changed on disk | protected file (not with protection off) |
| something else opens the node | refused and counted in `security.mac.rootless.denials` |
| session is not the console one | denied |

Not handled: a locked screen (there is no state to ask).

## Limits

* Without verified boot, someone at the loader prompt can boot with protection off (`SIP.md`).
* The microphone needs the same design, but the `pcm`/`dsp` nodes are used by every sound program, so its device
  rule waits until the audio daemon is their only client.

## To do

1. Record on a Mac which process draws the dot, its window and messages, and Apple's daemon.
2. Replace message 59001 with Apple's and compare the dot pixel by pixel.
3. `webcamd` in the image, protected, started only by the daemon, with the device list when protection is on.
4. Test with a real camera.
