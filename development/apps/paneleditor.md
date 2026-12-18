# Panel Editor

Original: `com.apple.AssistiveControl.editor` 2.0 (383), measured on the Mac VM (macOS 26.7.2).

## What the original shows

At launch it opens `switchControlUserPanels1.ascconfig` (Switch Control Panel Collection) in a 1100x699 window at (90,30). No test document is needed.

Layout:

- Floating sidebar with a list "custom panels" (one row, "New Panel").
- Graph-paper canvas.
- Inspector, 290 points wide.

Toolbar labels: Add Panel, Remove Panel, Preview (dimmed), Add Button, Group and Ungroup (dimmed), Inspector.

Inspector for a panel:

- "Show For Applications:" pop-up ("Select Apps…", "None.")
- "Show:" ("In Custom Panel List")
- "Auto Scan Style:" ("Step")
- "Gliding Lens Size:" ("5", dimmed)
- ticked "Show adjustments" and "Show Home button"

Menus: Panel Editor, File, Edit, Format, Window, Help.

Document type: `.ascconfig` (`com.apple.AssistiveControl.panel`, a package).

## Ours (`apps/paneleditor`)

Same window size and position, list, canvas, inspector and menu titles. Add Panel and Remove Panel change the open collection for real. Picture: `paneleditor-window`.

## Not done

- Opening and saving the `.ascconfig` package (the format is not measured yet).
- Add Button, Group/Ungroup, Preview, Import: the items are disabled.
- No reference picture of the original is kept (it was lost with the VM snapshot).
