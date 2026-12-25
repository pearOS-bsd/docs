# Console

Source: `apps/console`. Bundle id `com.apple.Console`.

Ours has the original's window (1000 x 500), sidebar, tabs, empty state, info pane and menus (`console/test/menu-reference.txt`). Messages come from `log stream --style ndjson`, or from `/var/log/messages` where there is no `log`.

Missing: activities, info pane details, search filter tokens, saved searches, other devices, Share, report handling (crash reports show as text). Reload loads only the last minute.
