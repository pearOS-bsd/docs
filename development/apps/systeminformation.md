# System Information (apps/systeminformation, branch feature/systeminformation)

Our `/System/Applications/Utilities/System Information.app` (`com.apple.SystemProfiler`, executable `System Information`).  Objective-C, AppKit, one file (`apps/systeminformation/src/main.m`).  Read only.

## What it does (state 2026-12-16)

* Window with a sidebar of reports in three sections (Hardware, Network, Software; the report names are those of the original's sidebar, written from memory) and a report pane: a list of items when a report has several, and under it the details of the selected item as "Name:  value" lines (nested values indented).
* Data: where `/usr/sbin/system_profiler` exists (a Mac) its `-json` output for the same data types as the original uses (`SPHardwareDataType`, `SPStorageDataType`, `SPApplicationsDataType` ...); the JSON keys are turned into display names by a small table plus a generic rule (not Apple's localized names).  Where it does not exist (pearOS): native providers for Hardware, Memory, Storage, Network interfaces, Network volumes, Software, Applications and Frameworks (sysctl, statfs, getifaddrs, Info.plist files).  The other reports show "No information is available."
* File > Save As... writes the shown report as text.  Refresh (Cmd-R) drops the cache.
* `System Information --selftest` loads Hardware, Storage and Software and exits (used by CI).

## Verified

* Nothing is verified yet.  Written without a compiler for AppKit and without the Mac VM (its lock was held by other agents for the whole session).  Not built, not run, not compared with the original.
* CI: `.github/workflows/systeminformation.yml` builds on `macos-latest` and runs `--selftest`.

## Not done

* Comparison with the original: window size, title, sidebar, report layout, menus, shortcuts.
* The original's own key names and ordering of values (it uses a private framework); ours are approximations.
* Overview "System Report" entry, printing, the `.spx` document format, the Help book, an icon.
