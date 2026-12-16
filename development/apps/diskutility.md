# Disk Utility (apps/diskutility, branch feature/diskutility)

Our `/System/Applications/Utilities/Disk Utility.app` (`com.apple.DiskUtility`, executable `Disk Utility`).  Objective-C, AppKit, one file (`apps/diskutility/src/main.m`).

## Rule that overrides Apple's behaviour

The program is **read only**: it lists disks and volumes and shows their properties.  It never formats, partitions, restores, repairs, mounts, unmounts or ejects anything, and it never writes to a storage medium (owner rule of 2026-12-15).  The toolbar buttons First Aid, Partition, Erase, Restore and Mount are present (same titles, same order as the original) and disabled; the menu items that would write are disabled too.

## What it does (state 2026-12-16)

* Window with a source-list sidebar (sections Internal, External, Disk Images) and a detail pane (name, kind and file system, a used/free bar, Mount Point, Type, Capacity, Owners, Available, Connection, Used, Device).
* Toolbar: View, Volume, First Aid, Partition, Erase, Restore, Mount, Info.  View toggles "Show Only Volumes" / "Show All Devices" (also in the View menu, Cmd-2).  Info (File > Get Info, Cmd-I) shows the same properties in a sheet.
* Menus: Disk Utility, File, Edit, View, Window, Help.  Titles are written from memory of the original and are NOT yet checked against it (see below).
* Data: `diskutil list -plist` and `diskutil info -plist <id>` when `/usr/sbin/diskutil` exists (a Mac); otherwise `statfs(2)` over the mounted file systems (pearOS has no `diskutil`).  `Disk Utility --selftest` prints the listing and exits (used by CI).

## Verified

* Nothing is verified yet.  The source was written without access to a compiler for AppKit and without the Mac VM (the lock `/tmp/macvm.lock` was held by other agents for the whole session of this work).  It has not been built, has not been run and has not been compared with the original.
* CI: `.github/workflows/diskutility.yml` builds on `macos-latest` and runs `--selftest`.

## Not done

* Everything the original writes to a disk (erase, partition, restore, first aid, mount, unmount, images).
* Comparison of window size, sidebar width, toolbar, detail layout, menu titles and shortcuts with the original on the Mac VM.
* The Images menu, Settings, the Help book, icons (we draw none yet).
* A build on FreeBSD (needs AppKit declarations for the open header tree).
