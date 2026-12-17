# Disk Utility (apps/diskutility, branch feature/diskutility)

Our `/System/Applications/Utilities/Disk Utility.app` (`com.apple.DiskUtility`, executable `Disk Utility`).  Objective-C, AppKit, one file (`apps/diskutility/src/main.m`).

## Rule that overrides Apple's behaviour

The program is **read only**: it lists disks and volumes and shows their properties.  It never formats, partitions, restores, repairs, mounts, unmounts or ejects anything, and it never writes to a storage medium (owner rule of 2026-12-15).  The toolbar buttons First Aid, Partition, Erase, Restore and Mount are present (same titles, same order as the original) and disabled; the menu items that would write are disabled too.

## What it does (state 2026-12-17)

* Window with a source-list sidebar (sections Internal, External, Disk Images) and a detail pane (name, kind and file system, a used/free bar, Mount Point, Type, Capacity, Owners, Available, Connection, Used, Device).
* Toolbar: View, Volume, First Aid, Partition, Erase, Restore, Mount, Info.  View toggles "Show Only Volumes" / "Show All Devices" (also in the View menu, Cmd-2).  Info (File > Get Info, Cmd-I) shows the same properties in a sheet.
* Menus: Disk Utility, File, Edit, View, Window, Help.  Titles are written from memory of the original and are NOT yet checked against it (see below).
* Data: `diskutil list -plist` and `diskutil info -plist <id>` when `/usr/sbin/diskutil` exists (a Mac); otherwise `statfs(2)` over the mounted file systems (pearOS has no `diskutil`).  `Disk Utility --selftest` prints the listing and exits (used by CI).

## Verified

* Built and ran on the Mac VM (macOS 26.7.2, clang, reims vGPU boot) on 2026-12-17: `build.sh` rc 0, `--selftest` rc 0, window 1107 x 600 (the original's size, read with the accessibility API), toolbar View, Volume, First Aid, Partition, Erase, Restore, Unmount, Info (same titles as the original's), menu bar Disk Utility, File, Edit, Images, View, Window, Help.
* Menu item titles were read from the original with the accessibility API (File, Edit, Images, View); shortcuts of the original for Disk Utility were not read (its dump came back empty), ours are guesses.
* Pictures: `~/.pear/pics/apps/diskutility-*` (see INDEX.md).  Differences seen side by side: ours has no Apple disk artwork (a plain drive symbol), no snapshot/container hierarchy, capacity box and "Other Volumes" segment are approximate, and the sidebar lists every volume of `diskutil list`.
* CI: `.github/workflows/diskutility.yml` builds on `macos-latest` and runs `--selftest`; merged to apps main on 2026-12-17 after the build on the Mac VM.

## Not done

* Everything the original writes to a disk (erase, partition, restore, first aid, mount, unmount, images).
* Comparison of window size, sidebar width, toolbar, detail layout, menu titles and shortcuts with the original on the Mac VM.
* The Images menu, Settings, the Help book, icons (we draw none yet).
* A build on FreeBSD (needs AppKit declarations for the open header tree).
