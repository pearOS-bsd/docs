# Automator (apps/automator)

Original: `com.apple.Automator` 2.10 (534.1), measured on the Mac VM, 2026-12-18.

## Measured

- Type sheet 536 x 481: Workflow, Application, Quick Action, Print Plugin, Folder Action, Calendar Alarm, Image Capture Plugin, Dictation Command; Open an Existing Document..., Close, Choose.
- Window 1000 x 699 at (0,30). Toolbar: Library, Media, Record, Step, Stop, Run. Left pane: Actions and Variables, Name search, Library tree, action list, description pane. Workflow area: "Drag actions or files here to build your workflow." Bottom: Log and Duration.

### Measured in the second round (2026-12-18, Mac VM)

- The runtime is a public framework: `Automator.framework` (`AMWorkflow`, `AMBundleAction`, `AMWorkflowController`, `AMWorkflowView`, headers in the SDK). `AMBundleAction initWithContentsOfURL:` loads a `.action` bundle, `.parameters` holds the values (Run Shell Script: `COMMAND_STRING`, `shell`, `inputMethod`, `source`), `.view` is the parameter view from the bundle's nib, `AMWorkflow writeToURL:` writes a `.workflow`, `AMWorkflow runWorkflowAtURL:withInput:error:` runs one. 254 items in `/System/Library/Automator` (227 actions with a name and category), 7 `.definition` bundles; ready-made workflows in `/System/Library/Services`.
- Descriptions of the eight document types (the text under the icons in the type sheet): Workflow "Workflows can be run from within Automator."; Application "Applications are self-running workflows. Any files or folders dropped onto an Application will be used as input to the workflow."; Quick Action "Quick Actions are workflows that may be added to Finder, Touch Bar, and the Services menu. You can manage Quick Actions in System Settings."; Print Plugin "Print plugins are workflows that are available in the print dialog. They accept PDF versions of the document being printed."; Folder Action "Folder Actions are workflows that are attached to a folder in the Finder. Items added to the folder cause the workflow to run and are used as input to the workflow."; Calendar Alarm "Calendar Alarms are workflows that are run when triggered by an event in Calendar. They receive no input."; Image Capture Plugin "Image Capture plugins are workflows that are available in Image Capture. They receive image files as input."; Dictation Command "Dictation Commands are workflows that are run when triggered by Dictation. They receive no input."
- Adding an action (double-click in the list) puts a card with the real parameter view in the workflow area (Get Specified Text: a text box and "Results", "Options" tabs; Run Shell Script: "Shell:" pop-up /bin/zsh, "Pass input:" pop-up "to stdin", a text box holding `cat`). The window title gets the subtitle "Edited".
- Run (tooltip "Begin execution of the workflow"): the action shows a green check, the Log lists "Get Specified Text completed" and "Workflow completed" with "0.034 seconds" and the status bar shows a green check and "Workflow completed".
- Save (Cmd-S): sheet "Save As:", "Tags:", "File Format:" "Workflow", "Where:" Documents; the window title becomes the file name. The bundle holds `Contents/document.wflow` (AMApplicationBuild 534.1, AMApplicationVersion 2.10, AMDocumentVersion 2, `actions` with the full action dictionaries), `Contents/Info.plist` (`CFBundleName` only) and `Contents/QuickLook/Thumbnail.png` (618 x 189 for one action).
- Variables tab: tree Date & Time, Locations, System, Text & Data, User, Utilities; list starts AppleScript, Applications, Audio Support, Computer name, Computer uptime, Current day, ...; names and descriptions are in `Automator.framework/Resources/Variables.loctable`.
- Library icons come from `AMIconName` of the action (an application name: TextEdit, Terminal, Music).

## Ours

Same layout. The library is read from the real `.action` bundles (`AMName`, `AMCategory`, `AMApplication`, `AMIconName`, `AMDescription`, `AMKeywords`) in `/System/Library/Automator`, `/Library/Automator` and `~/Library/Automator`. With none installed it shows empty.

The workflow is the framework's own, as in the original: double-click loads the action with `AMBundleAction` and adds it to an `AMWorkflow`; `AMWorkflowView` draws the card with the action's real parameter view; Run, Step and Stop go to `AMWorkflowController`, its delegate fills the Log rows ("<action> completed", "Workflow completed", durations) and the status bar; Cmd-S saves with `AMWorkflow writeToURL:` plus `CFBundleName` and the Thumbnail; Open and "Open an Existing Document..." read with `AMWorkflow initWithContentsOfURL:`. The eight type descriptions are the measured texts.

Verified on the Mac VM (our app against the original, same steps): the chooser, adding Get Specified Text, Run (log rows, durations, status bar, tooltip), Cmd-S (title becomes T1, "Edited" disappears, `T1.workflow` has `Contents/document.wflow`, `Info.plist`, `QuickLook/Thumbnail.png` like the original's), Step. The `.action` parameter view comes from Apple's own bundle, so on pearOS it needs `Automator.framework` from macdeps.

## Not done

- The card is about 195 points wide in ours and fills the area in the original (the framework lays the card out from the view width; the cause was not found, `AM_DEBUG=1` logs the view tree). A workflow opened from a file shows its actions to `AMWorkflow` but no cards yet (same layout problem).
- Variables tab (list and tree), Media browser, Most Used and Recently Added contents, the header views of the other document types (Quick Action, Folder Action ... have their own bar on top of the workflow), Record.
- Library icons: ours uses the icon of the named application; the original's pictures were not matched one by one.
- Not compared: running a workflow with real input, the Results and Options tabs of a card, Application and other document types saved.
