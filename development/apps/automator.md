# Automator (apps/automator)

Original: `com.apple.Automator` 2.10 (534.1), measured on the Mac VM, 2026-12-18.

## Measured

- Type sheet 536 x 481: Workflow, Application, Quick Action, Print Plugin, Folder Action, Calendar Alarm, Image Capture Plugin, Dictation Command; Open an Existing Document..., Close, Choose.
- Window 1000 x 699 at (0,30). Toolbar: Library, Media, Record, Step, Stop, Run. Left pane: Actions and Variables, Name search, Library tree, action list, description pane. Workflow area: "Drag actions or files here to build your workflow." Bottom: Log and Duration.

## Ours

Same layout. The library is read from the real `.action` bundles (`AMName`, `AMCategory`, `AMApplication`, `AMDescription`, `AMKeywords`) in `/System/Library/Automator`, `/Library/Automator` and `~/Library/Automator`. With none installed it shows empty. Double-click adds a card. Opening a `.workflow` lists its action names.

## Not written

Running, saving, Variables, action parameters, Media, Most Used and Recently Added. The descriptions of the other seven document types were not measured.
