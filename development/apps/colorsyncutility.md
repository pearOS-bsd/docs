# ColorSync Utility / ColorPink Utility (apps/colorsyncutility, branch feature/colorsyncutility)

Original: `/System/Applications/Utilities/ColorSync Utility.app`, `com.apple.ColorSyncUtility` 12.2.0 (431), AppKit. Name on pearOS: **ColorPink Utility**. Measured 2026-12-17 on the Mac VM.

## Measured
* Window "Profile First Aid" 590 x 488 at (345,83): title bar, a toolbar of 56 points with five items (Profile First Aid, Profiles, Devices, Filters, Calculator), a text area (571 wide, 344 high) with an explanation, buttons Repair and Verify (122 x 26) and a help button. Menus: ColorSync Utility, File, Edit, Window, Help. The Profiles, Devices, Filters and Calculator pages were not opened.

## Ours
The window with the toolbar and the first page at the measured frames. The data is real: Verify runs `ColorSyncProfileVerify` on each installed profile (`ColorSyncIterateInstalledProfiles`) and lists the problems; Repair stays dimmed (no public repair call, nothing found to fix); Profiles and Devices list `ColorSyncIterateInstalledProfiles` and `ColorSyncIterateDeviceProfiles` results; Filters lists the `.qfilter` files of `/System/Library/Filters`, `/Library/Filters` and `~/Library/Filters`. The explanation text is ours.

## Not done
The layout of Profiles, Devices and Filters (plain lists, not measured), profile details and editing, the Calculator.

## Verified
Builds on the Mac VM (after fixing the first compile error: the ColorSync iterators take C callbacks). **Does not show a window yet**: the process runs (no crash report, no output) but the accessibility tree and the window list show no window; cause not found (2026-12-17). Nothing was compared; no pictures of ours. Apple's reference picture is in the pictures folder (`colorsync-apple-firstaid-full.png`).
