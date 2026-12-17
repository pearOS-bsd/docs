# Shortcuts (apps/shortcuts, branch feature/shortcuts)

Original: `/System/Applications/Shortcuts.app`, `com.apple.shortcuts` 7.0 (4711.1.3), SwiftUI + AppKit. Measured 2026-12-16/17 on the Mac VM.

## Measured
* Window 1000 x 630 at (140,48); sidebar panel 217 wide (rows 32 high: Gallery, Automation, "Library", All Shortcuts, Share Sheet, Quick Actions); toolbar: new folder, sidebar toggle, title, add, icon/list switch, search field.
* All Shortcuts with an empty library: "No Shortcuts", "Shortcuts you create, add from the Gallery, or import will appear here.", a Browse Gallery button. Automation: "No Automations" / "Make shortcuts run automatically." (only the add button in the toolbar). Quick Actions: "No Shortcuts" / "Shortcuts added to the Services menu will appear here." Gallery: back/forward buttons, the title and a loading indicator ("LOADING") while Apple's gallery service answers (it never filled in during the probe).
* Menus: Shortcuts, File (New Shortcut, New Folder, New Automation, Open, Open Recent, Rename…, Duplicate, Import…, Export…, Share, Add to Dock), Edit (Search Actions, Move Up/Down, Control Flow, Comment, Set Variable, …), View (Show Gallery / Automations / All Shortcuts, Show Action Library, Shortcut Details, Action Info), Shortcut (Run, Stop), Window, Help.

## Ours
Window, sidebar, toolbar and the empty pages at the measured frames; menus and keys from the original's tree. Selection of the page is kept in `SelectedPage`.

## Not done
The library (the original's Core Data store `Shortcuts.sqlite` is not decoded; File > New Shortcut beeps), the editor, running actions (they are the apps' App Intents), the Gallery content (Apple's service; ours shows the loading state, nothing invented). The Share Sheet page was not measured: ours uses the same layout as Quick Actions with analogous wording.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); the four pages compared by screenshot. Differences: sidebar tint, symbols are SF Symbols close to the original's, no gallery.
