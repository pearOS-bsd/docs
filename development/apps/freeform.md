# Freeform / Peeform (apps/freeform, branch feature/freeform)

Original: `/System/Applications/Freeform.app`, `com.apple.freeform` 4.5 (630.120.3), SwiftUI + AppKit. Name on pearOS: **Peeform**. Measured 2026-12-17 on the Mac VM.

## Measured
* First run: a welcome dialog of 879 x 691 at (200,40): a large artwork, a logo line, the heading, a privacy note with a link and a Continue button (314 x 38 at 483,637). After Continue: the board browser, a window of 660 x 699 at (0,30), "Untitled", a sidebar of 240 points (Boards: All Boards, Recents, Shared, Favorites, each with its count, 0) and an empty content area with a scroll bar. Menus: Freeform, File, Edit, Insert, Format, Arrange, View, Window, Help.

## Ours
The welcome dialog (a plain dark gradient instead of the artwork, our heading and note) and the browser window with the sidebar at the measured frames. The counts are real (`.freeform` files in `~/Library/Application Support/Peeform`, none). `WelcomeShown` is kept. Menus from the original's tree, without the entries that advertise Apple's paid creator subscription.

Menu dump (closed 2026-12-17 night): the first dump was cut by the probe's time limit (only Freeform, File, Insert). It was read again with a native accessibility helper (the JavaScript one took minutes), the app frontmost after a 30 s wait: all nine menus, 420 lines, in 5 s. `MenuSpecData.h` is now generated from that dump: Freeform, File, Edit, Insert, Format (Font, Text, Indentation, Shapes and Lines, Table, Image, Shadow, Copy/Paste Style, Show Colors), Arrange (order, Align / Distribute Objects, Lock, Group, Constrain Proportions), View (as Icons / as List, Sort By, Content Hub, Connectors, Grid, Guides, Zoom, Scenes, Hide Sidebar), Window, Help (Freeform Help, What's New, Welcome). Left out on purpose: the two Apple Creator Studio items of the first menu and what AppKit adds itself (tab items, tiling, Start Dictation, Emoji, AutoFill, Services Settings). Verified on the VM: the menu bar of ours lists the nine menus; its tree against the original's differs only by those omitted items and the app name (Peeform / Freeform): the only differences in a diff of the two dumps.

Board window of the original (after the welcome dialog and two more first-run pages, Continue / Continue / Not Now): "Untitled" 660 x 699 at (0,30): the sidebar (Boards: All Boards, Recents, Shared, Favorites, count each) next to a canvas with scroll bars and a bottom bar: Show Scene Navigator, zoom out / Zoom (100%) / zoom in, Connectors (Off), Grid (On); toolbar: Hide sidebar, Go Back, board title, Content Hub, more toolbar items. Pictures `freeform-apple-welcome`, `freeform-apple-board`; ours `freeform-board`. Ours has the sidebar and the empty area only: the canvas, bottom bar, toolbar items and the extra first-run pages (a privacy page and a "Not Now" offer) are NOT done.

## Not done
Boards: the canvas, objects, drawing tools, collaboration, the board format of the original (not decoded) and iCloud sync.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17) after a fix of the first build error; welcome and browser compared by screenshot.
