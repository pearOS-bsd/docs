# A titled NSWindow hangs without the HID event system server

## Symptom

A Mach-O AppKit program stops in `-[NSWindow initWithContentRect:styleMask:backing:defer:]`: the process lives
and only 1x1 windows exist. Borderless windows work.

## Cause

Every titled window runs `-[NSThemeFrame _updateButtons]`, `-[NSPressGestureRecognizer init]`,
`+[NSEvent doubleClickInterval]`, `NXClickTime`, `IOHIDEventSystemClientCreateWithType`,
`io_hideventsystem_open`: a Mach message to `com.apple.iohideventsystem`. launchd creates that port at start. If
nothing receives on it, the message is queued and the main thread waits in `mach_msg`. (A dead port returns an
error at once and does not hang.)

`hid-stub` (`IOKit/hid-stub`) serves the port. The image starts it (`/usr/libexec/pearos/hid-stub`, from
`iso/launchd/libexec/wsbsd_macstack`). A hand-made test stack must start it too.

## Testing

* `kill -STOP` hid-stub and start Calculator: no window. `kill -CONT`: it appears within seconds.
* Start a Mach-O app as the user from a root ssh session:
  `su alex -c '...Contents/MacOS/X &'`, then `WS_SOCKET=/var/run/WindowServer.sock wswins | grep WxH`.
* To tell a hang from an idle run loop: dtrace `fbt::darwin_mach_msg2:entry` on the main thread and symbolize
  with `darwinator/tools/a2s.py`.
