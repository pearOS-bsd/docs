# Calendar (apps/calendar, branch feature/calendar)

Our `/System/Applications/Calendar.app` (`com.apple.iCal`, executable `Calendar`, version 16.0 / 3036.4.14 as the original on macOS 26.7.2 so that LaunchServices accepts the bundle id).  Objective-C, AppKit, one file (`apps/calendar/src/main.m`), no private frameworks, no daemon.

## What the original is (measured on the Mac VM, macOS 26.7.2, 2026-12-16)

* AppKit (not SwiftUI), 3687 symbols, links the private CalendarKit / CalendarFoundation / CalendarDatabase family; its window is a split view (`CalendarSplitView`: calendar list 228 pt, month/day area, inspector 240 pt) of 935 x 598 pt at (200, 31).  The calendar list is hidden on first run (`CalendarSidebarShown = 0`).
* Toolbar: calendar-list button, notifications (tray) button, `+`, centred Day / Week / Month / Year segmented control, search.  Under the toolbar: the big title ("December 2026", month bold, year regular), previous / Today / next at the right.  Month view: weekday names ("Mon" ... , week starts per region), weekend columns shaded, today a red circle, other-month days grey, events as light pills with a star (holiday calendars) or a dot.  Day view: all-day band, hours, red "now" line with the time, mini month and "No Event Selected" in the inspector.  Cmd-N (File > New Event or Reminder) opens a popover (New Event, New Reminder, "Create Quick Event" field).
* Menus: Calendar, File, Edit, View, Window, Help; titles and shortcuts of ours are taken from the original's accessibility menu tree (`menudump.js`, kept in `~/.pear/tmp/cal/out`): File "New Event or Reminder" Cmd-N, "New Calendar", "New Calendar Group", "New Calendar Subscription…", "Import…", "Export", "Close All"; View "By Day/Week/Month/Year" Cmd-1..4, "Go to Today" Cmd-T, "Go to Date…" Shift-Cmd-T, "Show Calendar List" etc.
* Data: the original keeps its events in a CoreData/SQLite store (`Calendar.sqlitedb`, owned by `calaccessd` / `CalendarAgent`, launch agent `com.apple.CalendarAgent`), not as files.  It reads and writes iCalendar (`com.apple.ical.ics`, .ics) through Import / Export.  Preference keys seen: `CalendarSidebarShown`, `NSSplitView Subview Frames CalendarSplitView`, `CalFirstVisibleDate`, `last selected calendar list item`, `defaultCalendarID`.

## What ours does

* Window of the same size and position (935 x 598), unified toolbar, hidden calendar list (228 pt, check boxes with calendar colours, state kept in the calendar's `Info.plist`), the big title and previous / Today / next in the content area, the same menu titles and shortcuts (above).
* Day, Week, Month, Year views drawn by one view: month grid with weekend shading, today circle, event pills, "N more"; week and day with hours, all-day band and a red now line; year with twelve mini months.  Click selects a day, double-click opens the event editor (title, location, all-day, start, end, repeat Never / Every Day / Week / Month / Year, calendar, notes), Delete there removes the event.  Search filters titles, locations and notes.
* Data in Apple's format: one iCalendar file (`BEGIN:VCALENDAR` ... `BEGIN:VEVENT` with UID, DTSTAMP, DTSTART, DTEND, SUMMARY, LOCATION, DESCRIPTION, RRULE; folded lines, escaped text; unknown properties and sub-components are kept when a file is written back) per event in `~/Library/Calendars/<UUID>.calendar/Events/<UID>.ics`, calendar title and colour in `<UUID>.calendar/Info.plist` (`Title`, `Color`).  `CAL_DIR` puts the root elsewhere.  RRULE FREQ DAILY / WEEKLY / MONTHLY / YEARLY with INTERVAL, COUNT, UNTIL is expanded.  File > Import adds the events of an .ics file; Export writes all events as one .ics.  Opening an .ics (document type `com.apple.ical.ics`) imports it.
* `Calendar --selftest` checks the parser, escapes, all-day, COUNT rule, write/read round trip and the store (CI runs it).

## Verified

See the "Verified" section at the end (filled in from the runs on the Mac VM).

## What needs a daemon we do not have, or is not done

* The store of the original (`Calendar.sqlitedb`, `calaccessd`, CalendarAgent), iCloud / CalDAV / Exchange accounts, subscriptions, holiday and birthday calendars, alerts and notifications (`usernoted`), Siri / natural language quick events, travel time, invitations and availability, Find My / Maps locations.  The `~/Library/Calendars/<UUID>.calendar/Events/*.ics` layout is ours (the Mac VM had no such directory): the real files are the `.ics` that Import / Export read and write.
* The inspector pane (event details, mini month), the Cmd-N popover (ours opens the editor panel), drag to move or resize events, repeat rules beyond FREQ / INTERVAL / COUNT / UNTIL (BYDAY, BYMONTHDAY, EXDATE are kept in the file but not expanded), time zones (TZID dates are read as local time), Settings, print, Help book, tab bar, other languages, icon (none, no Apple artwork).
* A build on FreeBSD (needs AppKit declarations for the open header tree).

## Verified (Mac VM, macOS 26.7.2, 2026-12-17)

* Built with clang on the Mac VM, `--selftest` passes, the app launches and draws.  Window sizes, toolbar order, tile and column sizes and menu titles were measured on the original and matched (pictures in `~/.pear/pics/apps/calendar-*`: ours, and Apple's for comparison).
* Typed data was stored in the files / database described above and read back on restart.
* Not verified: other languages, dark mode, behaviour on FreeBSD (the Mach-O app runs on the Mac VM only), reading the files with Apple's own app.
