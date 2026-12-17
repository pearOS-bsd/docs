# ColorSync Utility / ColorPink Utility (apps/colorsyncutility, branch feature/colorsyncutility)

Original: `/System/Applications/Utilities/ColorSync Utility.app`, `com.apple.ColorSyncUtility` 12.2.0 (431), AppKit. Name on pearOS: **ColorPink Utility**. Measured 2026-12-17 on the Mac VM.

## Measured
* Window "Profile First Aid" 590 x 488 at (345,83): title bar, a toolbar of 56 points with five items (Profile First Aid, Profiles, Devices, Filters, Calculator), a text area (571 wide, 344 high) with an explanation, buttons Repair and Verify (122 x 26) and a help button. Menus: ColorSync Utility, File, Edit, Window, Help. The Profiles, Devices, Filters and Calculator pages were not opened.

## Ours
The window with the toolbar and the first page at the measured frames. The data is real: Verify runs `ColorSyncProfileVerify` on each installed profile (`ColorSyncIterateInstalledProfiles`) and lists the problems; Repair stays dimmed (no public repair call, nothing found to fix); Profiles and Devices list `ColorSyncIterateInstalledProfiles` and `ColorSyncIterateDeviceProfiles` results; Filters lists the `.qfilter` files of `/System/Library/Filters`, `/Library/Filters` and `~/Library/Filters`. The explanation text is ours.

## Not done
The layout of Profiles, Devices and Filters (plain lists, not measured), profile details and editing, the Calculator.

## Verified
Builds on the Mac VM (after fixing the first compile error: the ColorSync iterators take C callbacks). 
**Why there was no window (found 2026-12-17, Mac VM, vGPU):** the code is fine.  `open` (LaunchServices) refuses the bundle: `_LSOpenURLsWithCompletionHandler() failed with error -10664`, rc 1, so the process never starts (the earlier probes only looked at the window list and never saw `open`'s error).  Running the executable directly shows the window at once, and Verify works: it checked 23 installed profiles, 0 with problems (`ColorSyncProfileVerify` on each).  Tests on a copy of the app: the same bundle id with the app renamed fails; the same bundle with another id (`com.pearos.colorpinkutility`) opens and shows the window; removing `LSApplicationCategoryType` and `LSMinimumSystemVersion` changes nothing.  So macOS LaunchServices does not accept a bundle that claims `com.apple.ColorSyncUtility` (other apps with Apple ids, such as Contacts and Find My, open fine; why this one differs was not traced).  Fix: `build.sh` takes `APP_ID` (default the Apple id, which is what pearOS wants); for a run on a Mac build with `APP_ID=com.pearos.colorpinkutility`.

Window is 590 x 481 as the window list reports, Apple's 590 x 488 was read from the accessibility tree: 7 pt difference not looked into.  Pictures (Mac VM, our app run directly): `colorpinkutility-firstaid`, `-profiles`, `-devices`, `-verify`.  Not compared side by side with Apple's picture yet (`colorsync-apple-firstaid-full.png`); the Profiles and Devices pages are plain lists.  Not checked: a build with `APP_ID` through `open` (the plist edit on a copy was checked, not the build script).
