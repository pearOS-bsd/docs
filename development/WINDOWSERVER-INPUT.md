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
  server) must not run, and `pear-hid-evdev` is started by `IOKit/hid-evdev/launchd/com.pearos.hid-evdev.plist`.  The image does neither yet.

## Tested

* `IOKit/hid-evdev/build.sh` (macOS, also CI `hid-evdev`): evdev reports in, Apple's IOKit events out (keys, repeat, motion, buttons, wheel, tablet, touchpad tap).
* pearOS test VM (2027-01-01), Mach-O WindowServer with the memory display: keys, modifiers, caps lock, mouse motion, button and wheel typed through the QEMU monitor
  reach the server (`WSD_INPUT_LOG=1` prints them); an absolute pointer event sent through a virtual service arrives at its position; driver started before and after
  the server.

## Missing

* The events do not carry the HID event to applications: WindowServer makes its own CGEvents from them (the Mac's translator attaches the IOHIDEvent).
* No hardware scroll phases or momentum, no gesture events: touchpad gestures are still sent as key chords and notched scrolling, as the FreeBSD server does.
* Keyboard LEDs (caps lock), key repeat by the event system, keyboard layouts other than what the server already does.
* `IOHIDEventService` nodes in darwinator's IORegistry with a user client, as the kernel drivers of a Mac: programs that match devices with `IOHIDManager` see nothing.
* A real touchpad, and a KMS display, were not tried.
