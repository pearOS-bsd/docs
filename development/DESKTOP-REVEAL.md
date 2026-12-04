# Click wallpaper to reveal desktop

macOS 14 (Sonoma) and later: a click on an empty part of the desktop moves every window to the edge of the screen so that the desktop shows; a second click on the desktop (or a click on the Dock tile of an application, or Command-Tab) brings the windows back.  System Settings > Desktop & Dock > "Click wallpaper to reveal desktop": **Always** (default) or **Only in Stage Manager**.

## What Apple does (evidence)

| fact | source |
|---|---|
| preference `EnableStandardClickToShowDesktop` of the domain `com.apple.WindowManager`, Boolean, YES = Always | selector `-[NSUserDefaults EnableStandardClickToShowDesktop]` and the key list the Dock registers (`[com.apple.windowmanager:prefs] Preferences: register [... "EnableStandardClickToShowDesktop" ...]`), `~/.pear/tmp/wmwp/WindowManager.cd.h`, `wmwp-log.txt` (Mac VM, macOS 26.7.2).  The same list has `EnableStageManagerClickToEmptyStage` (Stage Manager's own click) and `EnableShowDesktop` |
| the click is reported by AppKit to WindowManager | AppKit 26 has `-[NSWindow _handleDesktopBackgroundClickEnd]` -> `-[NSWMWindowCoordinator handleDesktopBackgroundClickEnd:]` -> `-[WMClientWindowManager notifyClickDidEndOnDesktopBackgroundWindow:]` (WindowManagement.framework), which is `WMXPCServerInterface notifyClickDidEndOnDesktopBackgroundWindow:` of the BSXPC service `com.apple.windowmanager.server` (strings of the Mac's AppKit and WindowManagement) |
| the work is done by WindowManager.app | it owns the window layout (`DesktopPeekMonitor`, `DesktopState` = peekState enter / entering / exit / exiting, `desktopIconsHidden`, `widgetsHidden`, the Dock's `xpcBeginDesktopPeekMonitor`, `ExposeToggleTransition.fromShowDesktop`, `ModalRevealAssertion` inclusions `windows`, `desktopFinderIcons`, `widgets`), see `research/docs/DOCK-WINDOWMANAGER-WALLPAPER.md` |
| **not known**: the animation (the distance the windows keep on the screen, the spring parameters of `peekState`), what the click activates, whether the widgets move | the spring values are only in WindowManager.app's code; measuring needs the Mac VM (it was stopped for this work).  Our constants are marked below |

## What pearOS does

* The window server of pearOS has no `WindowManagement` client: our AppKit never calls `notifyClickDidEndOnDesktopBackgroundWindow:`.  The Finder (which owns the desktop view, `FCDesktop.m`) therefore posts **`notify_post("com.apple.WindowManager.desktopBackgroundClickEnd")`** when the mouse button goes up on the empty desktop without a drag (and without Shift or Command).  The name is ours (not Apple's); it stands for that one call.
* The WindowManager daemon (`d/darwin/windowmanager`, the same program that serves `com.apple.windowmanager.external` to the Dock, file `showdesktop.c`) listens for it, reads the preference through CFPreferences (key absent = YES; NO ignores the click, Stage Manager does not exist on pearOS), and
  * **hides**: the windows that are on screen, level 0 to 8 (normal, floating, torn-off menu, modal panel), at least 80 x 80 points and not as big as the screen, slide to the nearest side edge of the screen (left or right, by the side of the screen the window centre is on; the menu bar and the Dock keep the top and the bottom) and keep **48 points** on the screen (`SLIVER`; **our guess**), in 14 steps of 28 ms (about 0.4 s, ease out; **our guess**).  The move is a **window transform** (`SLSSetWindowTransform`, a translation of the picture), not a change of the frame: an AppKit window is two or more windows of the window server (the application's own and the ones that carry its picture, in ordering groups that move together), their frames are what the application knows, and putting absolute frames back left the window at the wrong place (found on the VM: after the second click it stood at 0,0 instead of 180,96); with a transform nothing has to be put back (the identity ends the animation).  `SLSMoveWindow` is only the fallback when the transform is missing.  The menu bar, Dock, desktop icons (-2147483603), widgets (-2147483601), the Dock's helper windows and every window below level 0 stay;
  * **shows**: a second click, or any change in the windows that the user would cause by bringing an application forward (another window is now in front, a new window appeared; checked every 250 ms from 1.2 s after the hide: a click on a Dock tile, Command-Tab, a new window), moves them back to their old places in the same way.
* The window server lets the executables `Dock`, `wm-stub` and `WindowManager` change the windows of every connection (`WindowServer/src/wsd.c`, `conn_is_dock`); the last name was added for this.  The job `com.apple.WindowManager.agent` now has `RunAtLoad` (it used to start at the first look-up, but nothing looks it up when no Dock connects).

Settings: the preference file is `~/Library/Preferences/com.apple.WindowManager.plist` (the same as the Mac's); the pane "Desktop & Dock" of System Settings does not exist on pearOS yet, so the switch is `defaults write com.apple.WindowManager EnableStandardClickToShowDesktop -bool NO` (no `defaults` tool on the image: the Finder's test aid `/tmp/finder-wmpref` with 0 or 1 sets it, which the end-to-end harness uses).

## Not done

* The animation of the Mac (distance kept on the screen, spring) is a guess: measure on the Mac VM.
* The windows come back when another window is brought to the front, but the Finder's own activation by the click is not what shows them (the Mac activates the Finder without raising its windows; ours does the same: only the desktop view becomes key).
* Hidden windows stay in the window list of applications as they are; Mission Control or the Dock's genie do not know about the reveal.
* Widgets stay where they are (on the Mac they slide away with `widgetsHidden` only in some states: not checked).

## Verified live (GPU VM, ISO 12, 2026-12-04)

s17 7/7: the daemon runs; with the preference 0 a click leaves the window; with 1 the click makes the window slide out to the right edge (a 48 point sliver of the sidebar stays; the window region changes, no red button, the desktop icons stay); a second click brings it back to the same picture as before.  A faint thin outline of the old frame stays on the screen while hidden (seen in the screenshot, not understood: probably the shadow or hit-test window of the application, not moved by the transform).  The window server of ISO 12 does not know the executable name `WindowManager` (the change is in WindowServer 170b76b), so the daemon ran under the allowed name `wm-stub`.

## Tests

`apps/finder-cocoa/test/e2e` scenario **s17** (see FINDER-E2E.md): preference 0 leaves the window; preference 1 hides it (red button off the screen, window region changed), the second click brings it back to the same place.
