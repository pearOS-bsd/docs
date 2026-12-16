# Console (apps/console, branch feature/console)

Our `Console.app` (`com.apple.Console`), an AppKit program. Status 2026-12-17: **builds and starts on the Mac VM (macOS 26.7.2), merged to apps main**; the window (1000 x 500 at 140,165), sidebar, tabs, empty state and info pane look like the original in a side by side picture; menus were built from the original's tree but our menu dump was not finished in the turn (not diffed); streaming ran only to the point of a picture.

## What it is meant to do
* Window 1000 x 500 at 140,165 (the original's size and place, read with the accessibility API), unified toolbar with title `Console` and subtitle `N messages`, sidebar (Devices, Reports: Crash Reports, Spin Reports, Log Reports, Diagnostic Reports, Mac Analytics Data, system.log), tab row (All Messages / Errors and Faults), message table, info pane, empty state "No Messages / Start streaming".
* Messages: `log stream --style ndjson` (the unified log, the original's source); on a system without `log` it follows `/var/log/messages`.  Columns of View > Visible Columns (Type, Time, Process, Message by default).
* Menus: the whole tree of the original (titles, order, shortcuts) is `console/test/menu-reference.txt`, read from the original with the accessibility API; the program builds its menus from it (`common/MenuSpec.h`).
* Icon: our own (`tools/mkicon.py`).

## Not done / differs (first version)
Activities view and activity columns, Info pane Details, filter tokens of the search field (plain text filter only), saved searches, devices other than this Mac, Share, Open Recent, Reveal / Move to Trash of reports, report parsing (crash reports show as text), Reload loads the last minute only.

## Verified
Only the original's side: menu tree, window frame, pictures (`console-apple-*.png`, Mac VM).  Nothing of ours has run yet.
