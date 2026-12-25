# Folder Actions Setup

Source: `apps/folderactionssetup`. Original `com.apple.FolderActionsSetup` 1.2.

A 480 x 378 window with "Enable Folder Actions", a folder table and a script table. The store is `com.apple.FolderActionsDispatcher` (`folderActionsEnabled`, `folderActions`).

Flows of the original, which ours follows:

1. "+" opens a folder-only open panel as a sheet.
2. The folder is added and a sheet "Choose a Script to Attach:" lists `/Library/Scripts/Folder Action Scripts`.
3. Cancel keeps the folder without a script.
4. Removing a script asks "Detach Script from Folder Action".
5. Removing a folder asks "Delete Folder Action".

Ours reads and writes through System Events' folder action suite, so it needs the Automation permission. System Events keeps its own copy, so deleting the preference key does not clear it.
