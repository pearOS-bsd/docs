# Reminders

Source: `apps/reminders/src/main.m`. Bundle id `com.apple.reminders`, version 7.0. AppKit, no daemon.

## The original

A 768 x 692 window: sidebar 368 points with four Smart List tiles and My Lists, list 400 points. Stores are Core Data SQLite files under `~/Library/Group Containers/group.com.apple.reminders/`, owned by `remindd`.

## Ours

Same window, tiles, lists, rows and menus; new, complete, edit, delete, flag and search.

Each reminder is an iCalendar `VTODO` file in `~/Library/Reminders/<UUID>.list/`, with list title and colour in `Info.plist` (`REM_DIR` moves it). The layout is ours; Apple's Reminders does not read it.

```sh
Reminders --selftest
```

Missing: sync and sharing, location alerts, subtasks, sections, groups, smart lists, tags, attachments, repeat rules, the info popover, Settings.
