# Journal (apps/journal, branch feature/journal)

Original: `/System/Applications/Journal.app`, `com.apple.journal` 2.0 (49.120.2), AppKit. Measured 2026-12-17 on the Mac VM.

## Measured
* **Corrected 2026-12-17 (second measurement, Mac VM with the vGPU, snapshot, first run, `defaults read com.apple.journal`: domain does not exist):** the earlier "no window" was a too short wait.  The process starts at once and shows its menu bar (Apple, Journal, File, Edit, Format, View, Entry, Window, Help), but the window needs about a minute on that VM (the VM was heavily loaded: nothing at 5 s and 15 s after `open -a Journal`, window present at the third look, process age 1 min 9 s).  The window is 918 x 699 at (181,30), owner name "Journal", and it is already there when the app is activated again.  Process state: running (not hung).
* What the window shows at first run: the Journal window behind (toolbar with the sidebar button, a "+" button and a Search field; sidebar with an Insights card "0 Entries This Year", a Places card with a map, and the "Journals" list with one journal named "Journal", count 0) and on top a modal "Welcome to Journal" sheet: the app icon, three lines (write about your day and add photos, videos, places; schedule time, streaks, habit; sync with iCloud and lock the journal) and a Continue button.  The window controls are dimmed while the sheet is up.  Nothing asked for a sign-in before the sheet; Continue was not pressed (the next pages, such as Journaling Suggestions and the lock, were not seen).
* Pictures: `journal-apple-welcome.png` / `-full.png` (Apple's original, reference only, not for the site).
* Menus read with System Events: titles, keys and which items are dimmed.
* Info.plist, linked libraries and entitlements are in the measurement set.

## Ours
The same menu bar (titles, keys, dimmed items) and no window. Icon is ours.  This is now known to be wrong: the original opens a window (see Measured, 2026-12-17 correction); ours still has none and has to get the timeline window and the welcome sheet.

## Not done
The timeline, entries, the editor, suggestions, Journaling Suggestions and sync: the original's store and services were not reachable on the VM, so what the app shows once a journal opens is not known. Nothing is invented.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); the menu bar was compared. Our app has no window; Apple's has (picture above).
