# Automator

Source: `apps/automator`. Original `com.apple.Automator` 2.10.

## The original

- Type sheet 536 x 481: Workflow, Application, Quick Action, Print Plugin, Folder Action, Calendar Alarm, Image Capture Plugin, Dictation Command.
- Window 1000 x 699. Toolbar Library, Media, Record, Step, Stop, Run. Library and variables on the left, workflow area, Log and Duration below.
- The engine is the public `Automator.framework` (`AMWorkflow`, `AMBundleAction`, `AMWorkflowController`, `AMWorkflowView`).
- A saved `.workflow` has `Contents/document.wflow` (AMDocumentVersion 2), `Contents/Info.plist` (`CFBundleName`) and `Contents/QuickLook/Thumbnail.png`.
- Variable names and descriptions are in `Automator.framework/Resources/Variables.loctable`; library icons come from `AMIconName`.

## Ours

Same layout. The library is read from the `.action` bundles in `/System/Library/Automator`, `/Library/Automator` and `~/Library/Automator`. Double-click adds an action with its real parameter view. Run, Step, Stop, the Log, Save and Open use the framework. On pearOS it needs `Automator.framework` from `macdeps`.

`AMWorkflowView` creates no layout constraints for its cards in our setup, so the app pins them itself (`relayoutCards`). The card is 173 points high (the original's about 150) and cannot be dragged or reordered.

Missing: drag and drop of actions, the Variables tab, Media browser, Most Used and Recently Added, the header bars of the other document types, Record.
