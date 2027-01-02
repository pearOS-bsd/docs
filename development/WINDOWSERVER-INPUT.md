# Hardware input of the Mach-O WindowServer (IOKit HID)

The Mach-O WindowServer ([WINDOWSERVER-MACHO.md](WINDOWSERVER-MACHO.md)) takes the keyboard, mouse and touchpad through the HID event system of Apple's IOKit.framework, as on the Mac.  The FreeBSD WindowServer (the default) still reads `/dev/input` itself.

## What the Mac does (macOS 26.7.2, x86_64)

| observation | evidence |
|---|---|
| WindowServer hosts the HID event system: `IOHIDEventSystemCreate`, then `IOHIDEventSystemOpen(system, CGXHIDEventCallback, 0, 0, 0)` | Zword, SkyLight `_WSInitialize` (calls at 0x7ff8095d1e52 and 0x7ff8095d1e78), `CGXHIDEventCallback` 0x7ff8094cf439 |
| `com.apple.iohideventsystem` is a MachService of WindowServer | `/System/Library/LaunchDaemons/com.apple.WindowServer.plist` |
| The server is in IOKit.framework: it serves MIG subsystem 70000 and matches `IOHIDEventService` nodes | Zword, IOKit `IOHIDEventSystemCreate` 0x7ff806cf3104 |
| A client keeps a connection only if the server's process has an entitlement (`xpc_copy_entitlement_for_token` on the reply's audit token) | Zword, IOKit `___IOHIDEventSystemClientRefresh` 0x7ff806c5b125 |
| A service in a program is a virtual service: `IOHIDVirtualServiceClientCreateWithCallbacks`, `IOHIDVirtualServiceClientDispatchEvent` | IOKit.framework, run on pearOS |

## On pearOS

    /dev/input/event*  ->  pear-hid-evdev  ->  virtual services  ->  HID event system in WindowServer  ->  ws_input  ->  ws_server
    (FreeBSD evdev)        (IOKit/hid-evdev)                          (WindowServer/src/hid_input.c)

* **`pear-hid-evdev`** (IOKit, Mach-O, root): one virtual service per evdev device (keyboard, mouse, absolute pointer, touchpad).  Keys are keyboard events with HID usages
  (`IOKit/include/pear_hid_usage.h`); motion and buttons are pointer events (relative, or the position as a fraction with the absolute option); the wheel is a scroll event.
  The touchpad's gestures (taps, two-finger scrolling, three and four fingers) are recognised here, below the window server, as on the Mac.  New devices are found every two
  seconds.  When the event system appears (again) it makes its services anew, so the start order does not matter.
* **`hid_input.c`** (WindowServer): opens the event system and turns its events back into the server's input (modifiers, caps lock, pointer acceleration).  It is signed with
  the entitlements in `src/WindowServer.entitlements`; without them Apple's clients refuse the server.
* **The name.** `com.apple.iohideventsystem` belongs to the window server.  Where the Mach-O server is the window server, `hid-stub` (which holds the name for the FreeBSD
  server) must not run, and `pear-hid-evdev` is started by `IOKit/hid-evdev/launchd/com.pearos.hid-evdev.plist` (the image: see below).

## Scroll phases, gestures and the HID event in CGEvents

Translation observed on macOS 26.7.2 (a virtual service dispatching events, a listen-only `CGEventTap` reading them).

| HID event | CGEvent |
|---|---|
| scroll, units in lines | type 22, delta = -HID (natural scrolling), 10 points a line, field 99 = the HID phase (1, 2, 4, 8, 128) |
| scroll momentum 1, 2, 4 | field 123 = 2, 1, 3 (CG: 1 begin, 2 continue, 3 end) |
| scale (type 7), rotation (type 5) | type 29, field 110 = 8 / 5, field 132 = phase, value in field 113 (magnification) / 114 (degrees) |
| any of them | the event record carries the IOHIDEvent: tag `(length << 16) | 0x106d` after field 107, then the `IOHIDEventCreateData` bytes |

The two-finger recogniser and the momentum are in `IOKit/hid-evdev/touchpad.c`.  `WindowServer/test/mac/hid_record_probe.m` (CI, macOS) checks that Apple's CoreGraphics reads
the records and returns the attached event.  Delivery of these events to a running Mac application on pearOS is not checked yet.

## Console switching

Ctrl+Option+F1..F12 reach `hid_input.c`, which asks `WindowServerDisplay` (option `-v /dev/ttyv0`) to switch: the helper owns the display and the vt, pauses KMS on leave and
resumes on return.  Checked in the test VM with `vidcontrol -s` (console on leave, the picture back on return); not from the keyboard.

## In the image

`iso/build.sh` builds the Mach-O server (`WindowServer/macho-bsd.sh`), the display helpers and `pear-hid-evdev` (`IOKit/hid-evdev/build-bsd.sh`) into
`/usr/libexec/pearos/wsmacho`.  `wsbsd_windowserver` in `/etc/pearos.conf` selects the server: `macho` (default since 2027-01-02) or `native`.
With `macho` no `hid-stub` and no `wsbridge` run, and when the Mach-O server does not come up (or no launchd serves the Mach bootstrap) the
FreeBSD one is started.

The login window has input because the launchd started at boot (`wsbsd_launchd`) serves the Mach bootstrap before the window server starts
and stays for the whole run; `macdesktop` loads `com.pearos.hid-evdev` right after the server, the session's services are added to the same
launchd with `launchd-mach -l`.  Tried on the test VM (virtio-gpu, KMS): password typed at the login window, session, Finder, Spotlight,
pointer and clicks.  Not done: GPU glass.

A restarted server gets the name back (2027-01-02): `com.apple.iohideventsystem` has `ResetAtClose`, its port dies with the old server and launchd hands the next check-in a new one;
`pear-hid-evdev` makes its services again.  Tried with `macdesktop stop` and `start`: keys and pointer typed through the QEMU monitor reach the login window.  What did fail was the start
itself: `stop` leaves the server on the screen, so the next `start` found it running and took the FreeBSD server (`macdesktop` now ends the old one first).

## Tested

* `IOKit/hid-evdev/build.sh` (macOS, also CI `hid-evdev`): evdev reports in, Apple's IOKit events out (keys, repeat, motion, buttons, wheel, tablet, touchpad tap, two-finger
  scroll, momentum, pinch).
* pearOS test VM (2027-01-01), Mach-O WindowServer with the memory display and a Mach launchd running: keys, modifiers, caps lock, mouse motion, button and wheel typed
  through the QEMU monitor reach the server (`WSD_INPUT_LOG=1` prints them); an absolute pointer event sent through a virtual service arrives at its position.
* Normal boot of the test VM with `macho`: login window drawn through KMS, no input (above).  With `native`: login and desktop work.

## Missing

* Keyboard LEDs (caps lock), key repeat by the event system.
* `IOHIDEventService` nodes in darwinator's IORegistry with a user client, as the kernel drivers of a Mac: programs that match devices with `IOHIDManager` see nothing.
* The accelerated scroll values of fields 177 and 178.  A real touchpad was not tried.
