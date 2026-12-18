# Folder Actions Setup (apps/folderactionssetup)

Original: `com.apple.FolderActionsSetup` 1.2 (39), measured on the Mac VM, 2026-12-18.

## Measured

Window 480 x 378 at (129,276): "Enable Folder Actions" box, table (On, Folders with Actions), table (On, Script), plus and minus segments, Show Folder, Edit Script. The store is `com.apple.FolderActionsDispatcher` (`folderActionsEnabled`, `folderActions`). The binary holds the delete and detach confirmation strings.

## Ours

Same frame and controls. It reads and writes through System Events' folder action suite, the same store as Apple's. The script chooser sheet is ours (lists `/Library/Scripts/Folder Action Scripts`) and was not measured.

## Add, attach, detach and delete flows (2026-12-18, third pass, Mac VM)

Measured on the original. The "+" under "Folders with Actions" is the accessibility element `AXButton sub=AXSegment desc="add"` at (160,628) (the earlier attempt searched for the title "Add" and never found it); a real mouse click on its coordinates works, as do the "remove" segment (185,628) and the script "+" / "-" at (387,628) / (411,628). The window moves to (204,255) while the sheets are open.

1. "+": a plain open panel as a sheet on the window (buttons Cancel and Open, only folders can be chosen; files are greyed; it starts in Documents).
2. Open: the folder is added at once (and selected) and the script sheet follows: "Choose a Script to Attach:" above a bordered list of the file names of `/Library/Scripts/Folder Action Scripts` with their `.scpt` extension (sorted without regard to case), buttons Cancel and Attach (default). The sheet is 331 wide.
3. Cancel on the script sheet keeps the folder in the list without a script. The script "+" opens the same sheet again.
4. Attach: the script row appears with its On box ticked; "Edit Script" and the script "-" enable when it is selected.
5. Script "-": sheet alert, caution icon, bold "Detach Script from Folder Action", "Do you really want to detach this Script from the Folder Action?", buttons Cancel and OK (default).
6. Folder "-": the same alert with "Delete Folder Action" and "Do you really want to delete this Folder Action and its list of attached scripts?".

Pictures: `folderactionssetup-apple-script-sheet-full.png`, `-apple-detach-full.png`, `-apple-delete-full.png` (original), `folderactionssetup-window[-full].png`, `-script-sheet-full.png` (ours).

Ours does the same (sheet open panel, script sheet, the two alerts as sheets, same texts and buttons) and was run on the Mac VM through the whole flow with the same click sequence: folder added, script attached (System Events needs the script path as a POSIX file converted to text, a plain POSIX string was refused), detach and delete alerts shown. Not compared: the position of the open panel (the original's screenshot of it was taken too late), what the original does with Show Folder / Edit Script, and the names kept in `com.apple.FolderActionsDispatcher` by the original against System Events' (the key `folderActions` is written by both).

Trap: System Events keeps its own copy of the folder actions, so deleting the `folderActions` default between runs does not clear it ("There is already a folder action with this path"); use `tell application "System Events" to delete every folder action`. A program that talks to System Events needs the Automation permission: on the VM it was granted in the TCC database for the binary path.

## History

Second round (2026-12-18): the original was driven on the Mac VM; clicking "Enable Folder Actions" ticked it, the folder and script tables stayed empty, the "+" under "Folders with Actions" and the "-" are shown (the "-", "Show Folder", "Edit Script" and the script "+" / "-" are dimmed without a selection). The attempt to press "+" through the accessibility tree did not open the folder chooser (the wrong element was pressed), so the add, remove and attach flows are still not measured and ours is unchanged. `/Library/Scripts/Folder Action Scripts` was read for the script list of ours.
