# System Settings app

Source: `apps/settings-cocoa` (`main.m` window, search, history and `x-apple.systempreferences:` URLs; `SSUI.m` rows; `SSPanes.m` panes). See also [System Settings](../SYSTEM-SETTINGS.md).

## The original's window

723 x 625, 52 point toolbar with Back and Forward, sidebar divider at 223, 32 point rows. The panes are `.appex` bundles of `com.apple.Settings.extension.ui`.

## Panes

| pane | works |
|---|---|
| General | the list; About and Date & Time open |
| About | host name, model, processor, memory, version |
| Appearance | light/dark, accent and highlight colour, sidebar icon size, wallpaper tint, scroll bars |
| Sound | alert sound and volume, UI sounds, output and input devices, volume and mute |
| Desktop & Dock | Dock settings (`com.apple.dock`), title bar double-click, tabs, window tiling, Mission Control |
| Displays | resolution of the main display |
| Date & Time | 24-hour time, date, time zone |
| others | listed, the pane is empty |

The account row opens a Pear Account pane that says the service is not available. Pictures in `assets/` are our own (`PROVENANCE.md`). Some preference keys are not confirmed against Apple's.
