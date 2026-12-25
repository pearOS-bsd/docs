# com.apple.dock.server

The CoreDock service: what applications (AppKit, HIServices) send to the Dock. MIG style, subsystem base 96500,
reply id = request id + 100. Implementation: `apps/dock-cocoa/DockServer.m`, `DockAlea.m`.

## Requests

| Id | Form | Meaning |
|---|---|---|
| 96519 | complex, one port descriptor (send right), NDR, process serial number | a client registers (`_DSRegisterClient`); no reply |
| 96521 | simple, reply port, two ints (4, 0) | a query. Without an answer the minimize button of every window is greyed out. Ours answers success and 1 (layout and value of the real reply not verified) |
| 96508 | complex, one out-of-line descriptor (the items), NDR, psn, size, transaction id | `CoreDockMinimizeItemsWithTitle` |
| 96509 | simple, NDR, psn, window, two order words, transaction id | `CoreDockRestoreItem`; the application waits 8 s for TransactionComplete |
| 96544 | complex, one out-of-line descriptor with the name, NDR, size, flags | `CoreDockSendNotification`; no reply |

Unknown requests that want a reply get success and the value 1. While `/tmp/dock-server.debug` exists, the Dock
logs events (to the file named on its first line) and keeps out-of-line data in `/tmp/dock-ool-<id>-<n>.bin`.

## The Dock to the client

To the port registered with 96519 (the `DockClientDefs` subsystem, id 97000):

| Id | Meaning |
|---|---|
| 97000 | SelectWindow (window id): a click on a minimized tile; AppKit restores the window |
| 97003 | TransactionComplete (item, transaction id, result: 1 no animation, 0 after the animation) |

## The "alea" serialization

`"alea"`, then u32 values: a dictionary of entries, each a key (u32 length, u32 0, UTF-16LE) and a value (type,
length, 0, data). Minimize data has `title` (string), `animate` (boolean) and `item` (u32 1, 3, 4, 0, window id).
A notification name is `"alea"`, u32 0, u32 length, u32 0, UTF-16LE.

## Notifications sent through it

`Apps.app` sends `com.apple.launchpad.toggle` with 96544. Our Dock relays that name as a distributed
notification and our Spotlight shows a grid of applications. How Apple's Dock hands it on was not observed.

## Full screen

AppKit talks to `com.apple.dock.fullscreen` with XPC dictionaries (`message` is the opcode, numbers are
uint64): 1 enter, 2 exit, 4 title, 5 create space, 7 remove, 0xc update space, 0xe update subspace, 0x10 can add
tile, 0x11 add tile, 0x12 to 0x14 tiles. `DockFullScreen.m` creates a type 4 space, moves the windows into it,
makes it current and answers the rest with success; `/tmp/dock-no-fullscreen` leaves the service out. What
Apple's Dock does inside (transitions) is not known.

## Minimize

The window goes off screen at once, and a tile with the application's icon appears between the folders and the
Trash. The real Dock animates a genie with `SLSSetWindowWarp` on the other process's window (about 58 calls),
puts the window in a space of its own and shows a thumbnail. Missing: the animation and the thumbnail.

The real Dock also registers for window notifications (`SLSRegisterConnectionNotifyProc` types 102, 103, 106,
107, 119, 750, 751, 763, 764, 904 to 907, 1411 to 1422, 1500 to 1503). `DockNotify.m` registers them when
`DOCK_NOTIFY` is set; no notification arrived on a Mac, and how they are delivered without AppKit is not known.
