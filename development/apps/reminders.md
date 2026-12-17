# Reminders (apps/reminders, branch feature/reminders)

Our `/System/Applications/Reminders.app` (`com.apple.reminders`, executable `Reminders`, version 7.0 / 3976.11 as the original on macOS 26.7.2).  Objective-C, AppKit, one file (`apps/reminders/src/main.m`), no private frameworks, no daemon.

## What the original is (measured on the Mac VM, macOS 26.7.2, 2026-12-16)

* SwiftUI + AppKit; window 768 x 692 at (120, 72) (`NSWindow Frame TTRMMainWindowFrameAutosaveName`), split view (`TTRMMainWindowSplitView`) 368 pt sidebar | 400 pt list.  Toolbar: Add List, Sidebar (left of the divider); Add Reminder `+` and a 226 pt search field (right).
* Sidebar (accessibility tree): a grid "Pinned lists and system Smart Lists" of four tiles 164 x 60 (Today blue, Scheduled red, All dark grey, Completed grey; each with an icon, the count, the name), the "Sync Reminders with iCloud" card (only when not signed in), "My Lists" and the list rows (24 pt coloured circle with a list glyph, name, count).  Flagged / Assigned to Me tiles are optional.
* List: the list name big in its colour with the count at the right, "0 Completed • Clear   Show", a divider, the reminders (circle, title, notes line, due date, info button), "No Reminders" when empty.  A new reminder row opens in place with Notes, Add Date, Add Location buttons.
* Menus (accessibility tree): File "New Reminder" Cmd-N, "New List" Shift-Cmd-N, "New Group", "New Section", "Pin List", "Share List", "Show Reminder Info" Cmd-I, "Close All"; Edit "Mark Due Date As" (Today Cmd-T, Tomorrow, This Weekend, Next Week), "Indent / Outdent Reminder".
* Data: CoreData SQLite stores `~/Library/Group Containers/group.com.apple.reminders/Container_v1/Stores/Data-*.sqlite`, owned by the agent `remindd` (`com.apple.remindd`, ReminderKit); preferences `group.com.apple.reminders.plist`.

## What ours does

* Same window size and position, same toolbar, 368 pt sidebar with the four tiles (164 x 60, counts), My Lists with counts and Add List, list header in the list colour, the Completed line, "No Reminders", rows with a circle, an editable title, the notes / due line (overdue in red) and a flag.  New Reminder (Cmd-N, `+`, the button) adds a row and edits it in place; the circle completes; Return commits; an empty title deletes the row.  Search filters title and notes.  View > Show Completed.  Flag toggles from the Reminder menu.
* Data in Apple's format: iCalendar `VTODO` (RFC 5545: UID, DTSTAMP, SUMMARY, DESCRIPTION, DUE as date or date-time, PRIORITY, STATUS NEEDS-ACTION / COMPLETED, COMPLETED, `X-APPLE-FLAGGED`), one `.ics` per reminder in `~/Library/Reminders/<UUID>.list/`, list title and colour in `Info.plist`.  `REM_DIR` puts it elsewhere.  Unknown properties are kept.
* `Reminders --selftest` (CI runs it).

## Verified

See the "Verified" section at the end.

## What needs a daemon we do not have, or is not done

* The store and sync of the original (`remindd`, ReminderKit CoreData stores, iCloud, shared lists, assignments, Siri suggestions, location and message alerts): the `~/Library/Reminders/<UUID>.list` layout is our own (an Apple VTODO export would be the interchange format), not the original's SQLite.  Our files are not read by Apple's Reminders.
* Subtasks / indent, sections, groups, smart lists, templates, tags, attachments, URLs, repeat rules, early reminders, the info popover (Add Date / Add Location buttons are not drawn), the iCloud card, the Flagged tile (reachable only through the Reminder menu flag), drag and drop, Settings, Help.
* A build on FreeBSD (needs AppKit declarations for the open header tree).

## Verified (Mac VM, macOS 26.7.2, 2026-12-17)

* Built with clang on the Mac VM, `--selftest` passes, the app launches and draws.  Window sizes, toolbar order, tile and column sizes and menu titles were measured on the original and matched (pictures in `~/.pear/pics/apps/reminders-*`: ours, and Apple's for comparison).
* Typed data was stored in the files / database described above and read back on restart.
* Not verified: other languages, dark mode, behaviour on FreeBSD (the Mach-O app runs on the Mac VM only), reading the files with Apple's own app.
