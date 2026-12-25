# Click wallpaper to reveal desktop

On macOS 14 and later a click on an empty part of the desktop moves every window to the edge of the screen. A
second click, a click on a Dock tile or Command-Tab brings the windows back. System Settings > Desktop & Dock >
"Click wallpaper to reveal desktop" has Always (default) or Only in Stage Manager.

## What Apple does

| Fact | Source |
|---|---|
| Preference `EnableStandardClickToShowDesktop` in `com.apple.WindowManager`, Boolean, YES = Always. The same list has `EnableStageManagerClickToEmptyStage` and `EnableShowDesktop` | WindowManager.app's preference list, macOS 26.7.2 |
| AppKit reports the click: `-[NSWindow _handleDesktopBackgroundClickEnd]` to `-[WMClientWindowManager notifyClickDidEndOnDesktopBackgroundWindow:]`, part of the BSXPC service `com.apple.windowmanager.server` | AppKit and WindowManagement.framework |
| WindowManager.app does the move (`DesktopPeekMonitor`, `DesktopState`, `desktopIconsHidden`, `widgetsHidden`) | `research/docs/DOCK-WINDOWMANAGER-WALLPAPER.md` |

Not known: how much of each window stays on screen, the spring parameters, what the click activates and whether
widgets move.

## What pearOS does

* The Finder owns the desktop view and posts `notify_post("com.apple.WindowManager.desktopBackgroundClickEnd")`
  on mouse up on the empty desktop without a drag, Shift or Command. The notification name is ours; it stands for
  the AppKit call above.
* The WindowManager daemon (`d/darwin/windowmanager`, `showdesktop.c`, job `com.apple.WindowManager.agent`,
  `RunAtLoad`) reads the preference through CFPreferences (absent means YES).
  * Windows at level 0 to 8, at least 80 x 80 points and smaller than the screen, slide to the nearest side and
    keep 48 points on screen, in 14 steps of 28 ms. The 48 points and the timing are not measured on a Mac.
  * The move is a window transform (`SLSSetWindowTransform`), not a frame change, because an AppKit window is
    several window server windows whose frames the application knows. `SLSMoveWindow` is only the fallback.
  * The menu bar, Dock, desktop icons, widgets and windows below level 0 stay.
  * The windows come back on a second click, or when another window comes to the front or a new one appears
    (checked every 250 ms from 1.2 s after the hide).
* WindowServer lets the executables `Dock`, `wm-stub` and `WindowManager` change the windows of every
  connection (`wsd.c`, `conn_is_dock`).

There is no Desktop & Dock pane yet. The preference is in
`~/Library/Preferences/com.apple.WindowManager.plist`; the Finder's test aid `/tmp/finder-wmpref` (0 or 1) sets
it.

## Missing

* The Mac's animation.
* A faint outline of the old frame can stay on screen while a window is hidden. Cause not known.
* Mission Control and the Dock do not know about the hidden state.
* Widgets stay where they are.

## Test

`apps/finder-cocoa/test/e2e` s17: with the preference 0 the window stays; with 1 it slides out and the second
click brings it back to the same place.
