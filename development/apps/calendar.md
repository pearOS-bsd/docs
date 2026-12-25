# Calendar

Source: `apps/calendar/src/main.m`. Bundle id `com.apple.iCal`, version 16.0. AppKit, no daemon.

## The original

- AppKit with private CalendarKit frameworks. Window 935 x 598: calendar list 228 points (hidden at first run), month or day area, inspector 240 points.
- Toolbar: calendar list, notifications, +, Day / Week / Month / Year, search.
- Events are in a Core Data store (`Calendar.sqlitedb`) owned by `calaccessd` / `CalendarAgent`. It imports and exports iCalendar files.
- Preference keys: `CalendarSidebarShown`, `CalFirstVisibleDate`, `last selected calendar list item`, `defaultCalendarID`.

## Ours

Same window, toolbar and menus; Day, Week, Month and Year views; an event editor; search.

Events are iCalendar files, one per event, in `~/Library/Calendars/<UUID>.calendar/Events/<UID>.ics`, with title and colour in `<UUID>.calendar/Info.plist`. This layout is ours; Apple's Calendar does not read it. `CAL_DIR` moves the root. Unknown properties are kept. RRULE is expanded for FREQ DAILY, WEEKLY, MONTHLY, YEARLY with INTERVAL, COUNT, UNTIL. Import and Export handle `.ics`.

`Calendar --selftest` checks the parser and the store.

Missing: accounts and sync, subscriptions, alerts, natural language entry, invitations, the inspector, drag to move or resize, other repeat rules, time zones (TZID is read as local time), Settings, printing.
