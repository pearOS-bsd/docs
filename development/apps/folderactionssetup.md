# Folder Actions Setup (apps/folderactionssetup)

Original: `com.apple.FolderActionsSetup` 1.2 (39), measured on the Mac VM, 2026-12-18.

## Measured

Window 480 x 378 at (129,276): "Enable Folder Actions" box, table (On, Folders with Actions), table (On, Script), plus and minus segments, Show Folder, Edit Script. The store is `com.apple.FolderActionsDispatcher` (`folderActionsEnabled`, `folderActions`). The binary holds the delete and detach confirmation strings.

## Ours

Same frame and controls. It reads and writes through System Events' folder action suite, the same store as Apple's. The script chooser sheet is ours (lists `/Library/Scripts/Folder Action Scripts`) and was not measured.

## Not verified

The add, remove and attach flows were not exercised on the VM.
