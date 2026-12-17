# Notes (apps/notes, branch feature/notes)

Our `/System/Applications/Notes.app` (`com.apple.Notes`, executable `Notes`, version 4.13 / 3146.141.6 as the original on macOS 26.7.2).  Objective-C, AppKit, one file (`apps/notes/src/main.m`), links `libsqlite3`, no private frameworks, no daemon.

## What the original is (measured on the Mac VM, macOS 26.7.2, 2026-12-16)

* SwiftUI + AppKit; window 1000 x 660 at (140, 85); split views (`noteSplitViewAutoSaveName`): folders 228 pt | note list 280 pt | note 491 pt.  Window title "Notes – N notes" / "Notes – No notes".
* Toolbar (picture): new folder, sidebar toggle | the folder name and note count, "..." (view options), compose (New Note) | Aa (Format), checklist, table, attachments | share, "..." (more), search.  Sidebar "On My Mac" > Notes (count), Recently Deleted.  The list groups notes by date ("Today", "Previous 7 Days", months); a row is the title in bold, time and a snippet, the folder.  The note has its date centred at the top.
* On first run a "Welcome to Notes" sheet (Continue) and "Turn On iCloud" dialogs.
* Menus (accessibility tree): File "New Note", "New Folder", "New Smart Folder", "Share", "Import to Notes…", "Export as" (PDF, Markdown), "Pin Note", "Lock Note", "Duplicate Note"; Edit "Paste and Match Style", "Attach File…", "Add Link…", "Find"; Format "Title" ... "Monostyled", lists, "Checklist", "Table", "Font".
* Data: `~/Library/Group Containers/group.com.apple.notes/NoteStore.sqlite` (CoreData; tables `ZICCLOUDSYNCINGOBJECT`, `ZICNOTEDATA` with gzip-compressed protobuf bodies (`ZDATA`), CloudKit fields), attachments in the same container, agent processes for sync.  Preferences in `com.apple.Notes` (`noteSplitViewAutoSaveName`, `NSWindow Frame Notes`, `windowStateArchive`).

## What ours does

* Same window size and position, three panes with the measured widths, the toolbar above, "Folder – N notes" window title, folders (Notes, Recently Deleted with counts), note list grouped by date with title / time / snippet / folder, rich text editor (bold, italic, underline, fonts, Title / Heading / Subheading / Body / Monostyled, checklist marker, table, image attachment, paste, undo), date line, search over the note list, delete to Recently Deleted and erase there, Import (RTF, text, HTML) and Export as RTF, `application:openFile:`.
* Data: a SQLite database with the tables `ZACCOUNT`, `ZFOLDER`, `ZNOTE`, `ZNOTEBODY` of the legacy CoreData store of Notes (the `NotesV7.storedata` layout: HTML in `ZNOTEBODY.ZHTMLSTRING`, dates in seconds since 2001-01-01) at `~/Library/Containers/com.apple.Notes/Data/Library/Notes/NotesV7.storedata` (`NOTES_DB` puts it elsewhere).  Bodies are HTML written with AppKit's HTML exporter.
* `Notes --selftest` (CI runs it).

## Verified

See the "Verified" section at the end.

## What needs a daemon we do not have, or is not done

* The current store of macOS: `NoteStore.sqlite` with gzip protobuf bodies and CloudKit (iCloud sync, sharing, collaboration, locked notes, the agent processes) is NOT written; the database of ours is the legacy layout, so Apple's current Notes does not open it.  Notes of other formats come in through Import (RTF, text, HTML).
* Gallery view, smart folders, tags, mentions, pinned notes, folders you create, locked notes, scans, audio, handwriting (PaperKit), Apple Intelligence, Pages export, PDF / Markdown export, Settings, the welcome sheet, Help, true checklists (ours inserts a check box character), tables are AppKit text tables not Notes tables.
* A build on FreeBSD (needs AppKit declarations for the open header tree).

## Verified (Mac VM, macOS 26.7.2, 2026-12-17)

* Built with clang on the Mac VM, `--selftest` passes, the app launches and draws.  Window sizes, toolbar order, tile and column sizes and menu titles were measured on the original and matched (pictures in `~/.pear/pics/apps/notes-*`: ours, and Apple's for comparison).
* Typed data was stored in the files / database described above and read back on restart.
* Not verified: other languages, dark mode, behaviour on FreeBSD (the Mach-O app runs on the Mac VM only), reading the files with Apple's own app.
