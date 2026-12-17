# Freeform / Peeform (apps/freeform, branch feature/freeform)

Original: `/System/Applications/Freeform.app`, `com.apple.freeform` 4.5 (630.120.3), SwiftUI + AppKit. Name on pearOS: **Peeform**. Measured 2026-12-17 on the Mac VM.

## Measured
* First run: a welcome dialog of 879 x 691 at (200,40): a large artwork, a logo line, the heading, a privacy note with a link and a Continue button (314 x 38 at 483,637). After Continue: the board browser, a window of 660 x 699 at (0,30), "Untitled", a sidebar of 240 points (Boards: All Boards, Recents, Shared, Favorites, each with its count, 0) and an empty content area with a scroll bar. Menus: Freeform, File, Edit, Insert, Format, Arrange, View, Window, Help.

## Ours
The welcome dialog (a plain dark gradient instead of the artwork, our heading and note) and the browser window with the sidebar at the measured frames. The counts are real (`.freeform` files in `~/Library/Application Support/Peeform`, none). `WelcomeShown` is kept. Menus from the original's tree, without the entries that advertise Apple's paid creator subscription.

Known gap: the menu dump of the original was cut off by the probe's time limit, so only the Freeform and File menus are in `MenuSpecData.h` (the menu bar of ours shows Peeform, File, Insert); Edit, Format, Arrange, View, Window and Help are to be read again.

## Not done
Boards: the canvas, objects, drawing tools, collaboration, the board format of the original (not decoded) and iCloud sync.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17) after a fix of the first build error; welcome and browser compared by screenshot.
