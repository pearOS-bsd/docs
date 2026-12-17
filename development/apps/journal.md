# Journal (apps/journal, branch feature/journal)

Original: `/System/Applications/Journal.app`, `com.apple.journal` 2.0 (49.120.2), AppKit. Measured 2026-12-17 on the Mac VM.

## Measured
* The process starts, becomes frontmost, shows its menu bar (Journal, File, Edit, Format, View, Entry, Window, Help) and creates **no window** (window count 0, with and without a second activation). A screenshot of the whole screen shows only the menu bar change; no sheet or dialog was found (accessibility tree empty).
* Menus read with System Events: titles, keys and which items are dimmed.
* Info.plist, linked libraries and entitlements are in the measurement set.

## Ours
The same menu bar (titles, keys, dimmed items) and no window. Icon is ours.

## Not done
The timeline, entries, the editor, suggestions, Journaling Suggestions and sync: the original's store and services were not reachable on the VM, so what the app shows once a journal opens is not known. Nothing is invented.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); the menu bar was compared. No picture of a window exists because there is none.
