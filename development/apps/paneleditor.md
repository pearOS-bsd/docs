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

### Measured in the second round (2026-12-18, Mac VM, saving from the original)

- The app is `/System/Library/Input Methods/Assistive Control.app/Contents/Resources/Panel Editor.app`. The document opened at launch is `~/Library/Application Support/com.apple.AssistiveControl/switchControlUserPanels1.ascconfig` (accessibility `AXDocument`); Cmd-S saves in place (the subtitle "Edited" goes away).
- Package: `Contents/Info.plist` (ASCConfigurationDisplayName "Default Panels", ASCConfigurationIdentifier <uuid>, ASCConfigurationProductSupportType "Switch", ASCConfigurationVersion "7.1", CFBundleIdentifier `com.apple.AssistiveControl.panel.newDoc.defs`, CFBundleName "Assistive Control Panels", CFBundleShortVersionString 2.0, CFBundleVersion 383, NSHumanReadableCopyright), `Contents/Resources/PanelDefinitions.plist`, `Contents/Resources/AssetIndex.plist` (empty dictionary). No `version.plist`, no code signature (the system templates in `AssistiveControlSupport.framework/Resources/*.ascconfig` have both).
- `PanelDefinitions.plist`: `Panels` (key `USER.<uuid>`) -> DisplayOrder, GlidingLensSize 5, HasTransientPosition, HideHome, HideMinimize, HidePanelAdjustments, HideSwitchDock, HideSwitchDockContextualButtons, HideTitlebar, ID, Name "New Panel", PanelObjects, ProductSupportType "All", Rect `{{323, 146}, {100, 25}}`, ScanStyle 0, ShowPanelLocationString "CustomPanelList", UsesPinnedResizing; `ToolbarOrdering` (ToolbarIdentifiersPriorToBasePanel: ACSH.systemPanel.dynamic.hoverText, .bestSuggestions, .bestFunctionKeys; ToolbarIdentifiersAfterBasePanel empty).
- Add Button: a black rounded button "untitled" (100 x 25) appears on the canvas (at 218,270 in canvas coordinates) with eight resize handles; the document is "Edited"; the inspector changes to "Visual & Auditory": Name "untitled", Font Size "Medium", Font Color "Default", Position "Center", Image "None", Button Color "Default", Spoken Phrase "untitled", Sound "Default System Sound", and "Action": pop-up "None" ("No action..."). The saved object: ButtonType 0, DisplayImageResourceIsTemplate false, DisplayImageWeight "FontWeightRegular", DisplayText "untitled", FontSize 12, ID `Button.<uuid>`, PanelObjectType "Button", Rect `{{0, 0}, {100, 25}}`.
- Toolbar help texts: Add Panel "Add a new panel", Remove Panel "Remove selected panel", Preview "Preview the panel", Add Button "Add a new button". Add Button, Group, Ungroup, Inspector are at x 910, 995, 1046, 1118.
- The window is 1100 x 700 at (90,35) by the accessibility tree.

## Ours, second round

The collection is a real package: it is read from the same path (or `PE_DOC`) and written the same way (Contents/Info.plist, Resources/PanelDefinitions.plist, Resources/AssetIndex.plist). The panel list shows the `Name` of each panel in `DisplayOrder`; Add Panel adds a `USER.<uuid>` panel with the measured defaults, Remove Panel removes one, Add Button adds the measured button object to the selected panel and draws it on the canvas, Cmd-S saves, the subtitle shows "Edited". A copy of the original's saved package (with one panel and one button) is the test input.

Verified on the Mac VM: our app opened that copy (list "New Panel", sidebar, inspector as before), Add Button drew the "untitled" button within 5 points of where the original draws it (586,366 against 586,371), Add Panel added a second row, Cmd-S wrote Info.plist, PanelDefinitions.plist and AssetIndex.plist with two panels and the buttons in the measured format. A DisplayOrder clash (new panel got 1 like the first) was found there and fixed afterwards (the first panel is 1, the next is the highest plus one).

### Verification pass (2026-12-18, Mac VM, rebuilt from apps main)

Rebuilt and run next to the original in one session (pictures `paneleditor-window-full.png` ours, `paneleditor-apple-full.png` original):

- The DisplayOrder fix holds: after Add Panel and Cmd-S the saved `PanelDefinitions.plist` has DisplayOrder 1 and 2.
- Window: ours 1100 x 700 at (90,35) (CGWindowList). The original's frame is 1100 x 699..700 at y 30..35 and differs between launches, so the y value is not reproducible.
- Differences found in the pictures and fixed: the sidebar was a white list (now a source list with the glass behind it and the selection 250 wide), the graph paper (the original draws 2 point lines every 5 points, every 25, 50 and 100 points in four colours: measured pixel values are in `PEPaper`), the inspector (left edge 21 points in for the title, 41 for labels and controls, controls 218 wide, rows at the measured centres), the toolbar glyphs (Preview is `play.square`, Group and Ungroup are `square.on.square.squareshape.controlhandles` and `squareshape.controlhandles.on.squareshape.controlhandles`, Inspector is a custom item with `info.circle`, so every item is a round glass button as in the original) and the inspector width (299).
- Still different: the graph paper grid is not aligned to the original's scroll offset, the scroll thumbs differ (the original's canvas is smaller and scrolled), the original's sidebar row is 3 points higher.

## Not done

- The inspector of a selected button (Name, Font Size, Font Color, Position, Image, Button Color, Spoken Phrase, Sound, Action), selecting, moving and resizing buttons, Group/Ungroup, Preview, Import: the items stay disabled or are not drawn.
- The panel inspector controls (Show For Applications, Show, Auto Scan Style, Gliding Lens Size, the two check boxes) are still not bound to the panel's keys.
- File > Open of another `.ascconfig`, "Save As", the system templates (`NewDocTemplate.ascconfig`).
- No reference picture of the original is kept as a site picture (the Mac VM screenshots are in the pictures folder, not for the site).
