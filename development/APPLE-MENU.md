# The Apple menu (the pear menu in pearOS)

What macOS 26.7.2 does for each item and what pearOS has.

## Who draws it and who receives it

Every application draws the menu with AppKit's private class `_NSAppleMenu` (`+sharedMenu`,
`-_addAppleMenuItems`), and the actions run in the application. What concerns the session is sent as an Apple
event to the system process, `loginwindow`. Evidence: the accessibility dump of the menu (the `AXIdentifier` of
an item is its selector) and disassembly of the action methods.

| Item (with Option) | `_NSAppleMenu` method | What it does |
|---|---|---|
| About This Mac | `_aboutThisMacRequested:` | event `abtm` |
| (System Information) | `_systemInformationRequested:` | opens `com.apple.SystemProfiler` |
| System Settings | `_systemSettingsRequested:` | opens `com.apple.systempreferences` (with updates, the Software Update URL) |
| App Store | `_appStoreRequested:` | opens `com.apple.appstore` |
| Recent Items | `_recentsRequested:`, `_recentItemRequested:` | shared file lists (Applications, Documents, Servers); Show in Finder alternates |
| Clear Menu | `_clearRecentItemsRequested:` | `_LSRemoveRecentItems` three times, clears NetFS URL approvals |
| Force Quit | `_forceQuitPanelRequested:` | event `apwn` |
| (Force Quit app, Shift-Option) | `_forceQuitRequested:` | `KillProcess` of the current process |
| Sleep | `_sleepRequested:` | event `slep` |
| Restart | `_restartRequested:` | event `rrst` |
| (Restart) | `_restartNowRequested:` | event `rest` |
| Shut Down | `_shutDownRequested:` | event `rsdn` |
| (Shut Down) | `_shutDownNowRequested:` | event `shut` |
| Lock Screen | `_lockScreenRequested:` | event `sclk` |
| Log Out name | `_logOutRequested:` | event `logo` |
| (Log Out name) | `_logOutNowRequested:` | event `rlgo` |

In installer mode Sleep, Restart and Shut Down run `/sbin/shutdown` directly.

### The event

`SendCoreAppleEventToSystemProcess(code)` (AppKit and HIToolbox):

* target `typeProcessSerialNumber` `{0, 1}` (`kSystemProcess`);
* `AECreateAppleEvent('aevt', code, ...)`;
* for `rest`, `shut`, `rlgo` also the attribute `'rsst'` of type `'magn'`, four zero bytes, sent from a timer;
* a sandboxed process asks `com.apple.hiservices-xpcservice` instead.

### loginwindow

It installs handlers for `abtm apwn slep rrst rsdn rest shut logo rlgo sclk` (and `quia`, `ansr`, `obit`) and
dispatches them in `_handleAppleEvent`.

* `abtm` opens `com.apple.AboutThisMacLauncher`.
* `apwn` and Command-Option-Escape (a hot key of loginwindow) show the Force Quit panel, part of loginwindow.
* `slep` calls `IOPMSleepSystem`.
* `sclk` locks (ignored while the display is captured or with `DisableScreenLockImmediate`).
* `logo`, `rrst`, `rsdn` show a dialog with a 60 s countdown (texts in `loginwindow.loctable`).
* Applications are asked to quit first (`GUIApplicationLogout`); one that does not quit interrupts.

`login.framework` exports `SACLockScreenImmediate`, `SACRestartForUser`, `SACScreenLockEnabled`.

## How AE.framework finds the receiver

`appleeventsd` is a directory, not a router. `AESendMessage` asks it for the target's Apple Event port
(command 300) and sends the Mach message itself.

* Request: `{command 300, asn (high<<32|low), appName, bundleID, signature, pid, session, options}`.
* Reply: `{success true, result: [{asn, pid, port, bundleID, appName, signature, token,
  needsProcessAssertion}]}`. An empty result gives -600 (`procNotFound`).
* Command 100 checks a process in, 600 asks for the sender's entitlements (answer `{success, insandbox, token,
  uuid}`; without an answer the event is dropped), 700 announces a launched process.

`d/darwin/appleeventsd` implements 100, 300, 600 and 700; details and the differences from Apple in its
`README.md`. The system process is the loginwindow that checked in. `test/live.sh` (CI, macOS runner) sends
events between two programs built against Apple's AE.framework through Apple's daemon and through ours with the
same result.

## What pearOS has

`apps/loginwindow/session`: `SessionEvents.m` handles the ten events (dialogs, countdown, quitting
applications, power actions), `ForceQuitPanel.m` is the panel, `main.m` the agent with Command-Option-Escape,
`SystemEvent.c` sends the same event as AppKit. `sh build.sh OUT` on a Mac; on FreeBSD through `bsd.manifest`.
`-DLW_DRYRUN` only logs power actions.

`iso/build.sh` installs it as `/usr/libexec/pearos/loginwindow-session.app` with the job
`com.apple.loginwindow.session`. No image with that job has been built.

Checked by hand on a private VM: Apple's `_NSAppleMenu` in Finder and Calculator delivers `rrst`, `abtm` and
`apwn` through Apple's AE.framework and our `appleeventsd` to the agent. The restart dialog counts down, Cancel
works, Force Quit lists the running applications. On the Mac VM, with the agent's handlers injected into
`loginwindow`, all ten events from Apple's menus reached our code.

Not working or not verified:

* Restart confirmed with the button took the VM down and it did not come back within five minutes. Cause not
  known.
* About This Mac opens the launcher but no window, because nothing serves `com.apple.systemprofiler`.
* Shut Down, Log Out, Sleep and Lock Screen are not tried on pearOS. `SACLockScreenImmediate` did not lock on
  the Mac from inside loginwindow; the agent on pearOS uses `/var/run/wsbsd/lock.UID`.
* How Apple's unprivileged loginwindow reboots the machine is not known. We run `/sbin/shutdown` (the account is
  in group `operator`). darwinator implements Darwin system call 55 (`reboot`) with FreeBSD's privilege check;
  our launchd does not implement `reboot3`.
* Our GNUstep menu (`AppKit/back-wsd/WsdMenuBar.m`) has no Option alternates, an empty Recent Items and runs the
  power commands itself.
* "Reopen windows when logging in" is shown and not stored.
