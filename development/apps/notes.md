# Notes

Source: `apps/notes/src/main.m`. Bundle id `com.apple.Notes`, version 4.13. AppKit and SQLite.

## The original

Window 1000 x 660: folders 228 points, note list 280, note 491. The store is `~/Library/Group Containers/group.com.apple.notes/NoteStore.sqlite` (Core Data; `ZICCLOUDSYNCINGOBJECT`, `ZICNOTEDATA` with gzip protobuf bodies).

## Ours

Same window, panes, toolbar and menus; folders Notes and Recently Deleted; rich text editing, images, search, Import (RTF, text, HTML) and Export (RTF).

The database uses the legacy layout (`ZACCOUNT`, `ZFOLDER`, `ZNOTE`, `ZNOTEBODY`, HTML bodies) at `~/Library/Containers/com.apple.Notes/Data/Library/Notes/NotesV7.storedata`; `NOTES_DB` moves it. Apple's current Notes does not open it.

```sh
Notes --selftest
```

Missing: the current store format, sync, sharing, locked notes, gallery view, own and smart folders, tags, pinning, scans, handwriting, real checklists and tables, PDF export, Settings.
