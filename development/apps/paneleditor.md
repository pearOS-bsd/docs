# Panel Editor

Source: `apps/paneleditor`. Original `com.apple.AssistiveControl.editor` 2.0, part of Assistive Control.

## The original

A 1100 x 700 window: panel list, graph paper canvas and a 299 point inspector. It opens `~/Library/Application Support/com.apple.AssistiveControl/switchControlUserPanels1.ascconfig`.

## Package format

- `Contents/Info.plist`: `ASCConfigurationDisplayName`, `ASCConfigurationIdentifier`, `ASCConfigurationProductSupportType` ("Switch"), `ASCConfigurationVersion` ("7.1"), `CFBundleIdentifier`, `CFBundleName`.
- `Contents/Resources/PanelDefinitions.plist`: `Panels` keyed `USER.<uuid>` (DisplayOrder, GlidingLensSize, Hide flags, Name, PanelObjects, Rect, ScanStyle, ShowPanelLocationString, UsesPinnedResizing) and `ToolbarOrdering`.
- `Contents/Resources/AssetIndex.plist`: an empty dictionary.

A button object has ButtonType 0, DisplayText, FontSize 12, ID `Button.<uuid>`, PanelObjectType "Button", Rect.

## Ours

Reads and writes this format (`PE_DOC` names another file). Add Panel, Remove Panel, Add Button and Save work.

Missing: the button inspector, selecting, moving and resizing, Group, Preview, Import, the panel inspector controls, Open and Save As, the system templates.
