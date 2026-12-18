# Folder Actions Setup (apps/folderactionssetup)

Original: `com.apple.FolderActionsSetup` 1.2 (39), measured on the Mac VM, 2026-12-18.

## Measured

Window 480 x 378 at (129,276): "Enable Folder Actions" box, table (On, Folders with Actions), table (On, Script), plus and minus segments, Show Folder, Edit Script. The store is `com.apple.FolderActionsDispatcher` (`folderActionsEnabled`, `folderActions`). The binary holds the delete and detach confirmation strings.

## Ours

Same frame and controls. It reads and writes through System Events' folder action suite, the same store as Apple's. The script chooser sheet is ours (lists `/Library/Scripts/Folder Action Scripts`) and was not measured.

## Not verified

The add, remove and attach flows were not exercised on the VM. Second round (2026-12-18): the original was driven on the Mac VM; clicking "Enable Folder Actions" ticked it, the folder and script tables stayed empty, the "+" under "Folders with Actions" and the "-" are shown (the "-", "Show Folder", "Edit Script" and the script "+" / "-" are dimmed without a selection). The attempt to press "+" through the accessibility tree did not open the folder chooser (the wrong element was pressed), so the add, remove and attach flows are still not measured and ours is unchanged. `/Library/Scripts/Folder Action Scripts` was read for the script list of ours.
