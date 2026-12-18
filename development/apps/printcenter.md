# Print Center (apps/printcenter)

Original: /System/Applications/Utilities/Print Center.app, com.apple.printcenter 1.0 (32.7). Measured on the Mac VM (vGPU, no printer, 2026-12-18).

## Measured
* Window 900 x 450 at (190,155), title "No Printers"; sidebar 250 wide with "All Jobs" and a "+" at the foot; three grey placeholder bars in the content.
* Menus: Print Center, File, Edit, View, Printer, Job, Window, Help.

## Ours
Same window, sidebar, content and menus. Printer and Job items are disabled.

## Not written
Printers and jobs (they come from the printing system's daemon); "+" does nothing. Our toolbar sidebar-toggle button did not show on the VM.
