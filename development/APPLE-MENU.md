# The Apple menu (the pear menu in pearOS)

What macOS 26.7.2 (25G332, x86_64 VM) does for each item, how that was found, and what pearOS has.  2026-12-15.

## Who draws it, who receives it

Every application draws the menu itself: AppKit's private class `_NSAppleMenu` (`+sharedMenu`, `-_addAppleMenuItems`).  The actions run in the application's process.  Everything that concerns the session is sent as an Apple event to the **system process**, which is `loginwindow`.

Evidence: accessibility dump of the menu of Finder and TextEdit (the `AXIdentifier` of an item is its selector), `lldb image lookup -rn _NSAppleMenu AppKit`, `disassemble` of the action methods.

| Item (with Option) | `_NSAppleMenu` method | What it does |
|---|---|---|
| About This Mac | `_aboutThisMacRequested:` | event `abtm` |
| (System Information) | `_systemInformationRequested:` | opens `com.apple.SystemProfiler` |
| System Settings… | `_systemSettingsRequested:` | opens `com.apple.systempreferences` (with updates: `x-apple.systempreferences:com.apple.preferences.softwareupdate?__OpenIfNotSeen`) |
| App Store | `_appStoreRequested:` | opens `com.apple.appstore` (with updates: `macappstore://showUpdatesPage?scan=true`) |
| Recent Items | `_recentsRequested:`, `_recentItemRequested:` | shared file lists (Applications, Documents, Servers); each entry has a "Show in Finder" alternate |
| Clear Menu | `_clearRecentItemsRequested:` | `_LSRemoveRecentItems` three times, NetFS URL approvals cleared |
| Force Quit… | `_forceQuitPanelRequested:` | event `apwn` |
| (Force Quit *app*, Shift-Option) | `_forceQuitRequested:` | `KillProcess` of the current process |
| Sleep | `_sleepRequested:` | event `slep` |
| Restart… | `_restartRequested:` | event `rrst` |
| (Restart) | `_restartNowRequested:` | event `rest` |
| Shut Down… | `_shutDownRequested:` | event `rsdn` |
| (Shut Down) | `_shutDownNowRequested:` | event `shut` |
| Lock Screen | `_lockScreenRequested:` | event `sclk` |
| Log Out *name*… | `_logOutRequested:` | event `logo` |
| (Log Out *name*) | `_logOutNowRequested:` | event `rlgo` |

In installer mode only, Sleep/Restart/Shut Down call `_NSShutdown`: `execl("/sbin/shutdown", "-s"|"-r"|"-h", "now")`.

### The event

`SendCoreAppleEventToSystemProcess(code)` (AppKit and HIToolbox have the same function):

* target: `typeProcessSerialNumber` `{0, 1}` (`kSystemProcess`);
* `AECreateAppleEvent('aevt', code, target, kAutoGenerateReturnID, kAnyTransactionID)`;
* for `rest`, `shut`, `rlgo` also the attribute `'rsst'`, type `'magn'`, four zero bytes, and the send is deferred to an event loop timer (`SendAETimer`);
* a sandboxed process asks `com.apple.hiservices-xpcservice` instead (`HIS_XPC_SendAppleEventToSystemProcess:`).

### loginwindow

`loginwindow` installs handlers for `aevt` `abtm apwn slep rrst rsdn rest shut logo rlgo sclk` (and `quia`, `ansr`, `obit`) and dispatches them in `_handleAppleEvent` (read in the arm64e slice: the x86_64 `__TEXT` of loginwindow is encrypted on disk).

* `abtm`: opens About This Mac (`com.apple.AboutThisMacLauncher`).
* `apwn`, and Command-Option-Escape (a hot key of loginwindow itself): `-[ProcessPanelController showForceQuitPanel]`, the panel is part of loginwindow.
* `slep`: `IOPMSleepSystem`.
* `sclk`: locks (ignored while the display is captured, or with `DisableScreenLockImmediate`).
* `logo`, `rrst`, `rsdn`: a dialog with a 60 s countdown; texts in `loginwindow.loctable` (`USER_*_MSG`, `WILL_*_INFO`, `RESTORE_BUTTON`).
* Before the session ends the applications are asked to quit (`GUIApplicationLogout`); one that does not quit interrupts it (`INTERRUPT_*`).

`login.framework` exports `SACLockScreenImmediate`, `SACRestartForUser`, `SACScreenLockEnabled` (client calls into loginwindow).

## What pearOS has: `apps/loginwindow/session`

`SessionEvents.m` handles the ten events (dialogs, countdown, quitting the applications, power actions), `ForceQuitPanel.m` is the panel, `main.m` the agent with Command-Option-Escape, `SystemEvent.c` the sender (the same event as AppKit's).  `sh build.sh OUT` on a Mac.  `-DLW_DRYRUN` (the test library) only logs power actions and the end of a session.

### Proof on the Mac VM (2026-12-15)

**Apple's caller, our component.**  `lwsession-test.dylib` was loaded into the running `loginwindow` (lldb `dlopen`; our `AEInstallEventHandler` calls replace Apple's handlers; SIP off, AMFI relaxed; a restart removes it).  The items of TextEdit's and Finder's Apple menu were pressed through accessibility (`AXPress` on the `_NSAppleMenu` item).  Log: `received aevt` for `rrst rsdn logo rest shut rlgo slep abtm apwn sclk`, our Restart/Shut Down/Log Out dialogs on the screen (Cancel and default button, and the countdown running out), About This Mac opened, our Force Quit panel listed TextEdit and Finder and force quit TextEdit.  Sleep and the power actions were dry runs.

**Our caller, Apple's component.**  `sysevent rsdn|apwn|abtm|logo` (our sender) brought up loginwindow's shut down dialog, its Force Quit panel, About This Mac and its log out dialog.

### Lower calls (darwinator, branch `feature/darwin-reboot`)

Darwin system call 55 (`reboot`) answered `EPERM` to everyone.  It now restarts or powers off with FreeBSD's privilege check (`RB_HALT` = power off).  Tried in a throw-away FreeBSD 14.5 VM with a static Mach-O: `r` restarted it (boot time changed), `h` powered it off (`acpi0: Powering system off`); without privilege `EPERM`.  pearOS itself runs FreeBSD's `/sbin/shutdown`; Apple's `shutdown`/`reboot` use `reboot3`, which our launchd does not implement.

### Not working / not verified

* **Apple event delivery between processes on pearOS: first piece written, not yet proven** (round 2, see "How AE.framework finds the receiver").  `SDK/src/AppleEvents.m` is in-memory only (our own apps compiled against the SDK do not use it for the menu).
* The agent has not run on pearOS (no FreeBSD test machine was free), it is not in the image and has no launchd job.
* Lock Screen: in the injected test `SACLockScreenImmediate` called from inside loginwindow did not lock; a separate tool calling it then hung.  The agent's lock on pearOS uses the session script (`/var/run/wsbsd/lock.UID`).
* Restart, Shut Down, Sleep and Log Out were not executed by our code.  How Apple's unprivileged loginwindow reboots the machine was not found (it does not import `reboot3`); we run `/sbin/shutdown` (pearOS: the account is in group operator).
* Recent Items, System Settings and App Store are done by AppKit in the application.  Our GNUstep menu (`AppKit/back-wsd/WsdMenuBar.m`) has none of the Option alternates and an empty Recent Items; it still runs the power commands itself and does not send these events.
* "Reopen windows when logging in" is shown and not stored.

## How AE.framework finds the receiver (decompiled from AE, AppleEvents-944, 2026-12-15)

`appleeventsd` is a **directory**, not a router.  `AESendMessage` asks it for the target's Apple Event Mach port and then sends the Mach message to the target itself (`sendToModernProcess`); the receiver's `AEReceiveMachPortRunLoopReceiver` decodes it (`aeDecodeMachMsg`).  Commands of the XPC service `com.apple.coreservices.appleevents` seen in AE: 100 check-in (known), **300 look-up** (below), the process assertion calls, `kAEReturnSessions`, `kAEExitAppleEventsDServer`, copy entitlements, copy status string (not decoded yet).

Look-up (`_AppleEventsLookupApplicationPortWithBlock`, reply handler `handleLookupApplicationPortReply`):

* request: `{command 300, [asn uint64 = high<<32|low], [appName], [bundleID], [signature uint64], [pid int64], [session int64], options}`;
* reply: `{success true, result: [ {asn, pid, port (Mach send right), bundleID, appName, signature, token, needsProcessAssertion} ]}`; an empty `result` or no `success` makes AE return a CFError code -99, which `AESendMessage` reports as `procNotFound` (-600).

`d/darwin/appleeventsd` (branch `feature/appleevents-routing` of d) now keeps the check-ins with the bundle identifier of the process's `.app` and answers command 300 with the stored port.  The system process (PSN {0, 1}, ASN 1) is the loginwindow that checked in (by name or bundle id).  This part of the wire comes from the decompiled client only: **the Mac VM was not free** (another agent held the lock), so Apple's daemon was not observed answering it.  What is known only from the client: the key names and types above.  Not known: whether Apple's daemon matches the bundle id case-insensitively, what it puts in `token`, how it resolves ASN {0,1}, and what it checks about the sender (`com.apple.private.appleevents.allowedtosend`, TCC `kTCCServiceAppleEvents`).

Proof (2026-12-15, CI `appleeventsd-live` of d, an Intel macOS runner; the arm64 runner queue timed out): `test/live.sh` runs the same two programs, built against Apple's AE.framework (`aeprobe recv` installs a handler and waits, `aeprobe send PID` sends `aevt/odoc` with a `typeKernelProcessID` target), once with Apple's appleeventsd and once with ours (LaunchDaemon `com.pearos.t.aed`, selected with the environment variable `__APPLEEVENTSSERVICENAME`).  Both ways deliver (`GOT odoc`, status 0, `SENDER/RECEIVER: same outcome`).  With ours the receiver also sends command 600 for the sender (entitlements by audit token): without an answer the event is dropped (found that way); Apple's answer to a plain process is `{success true, insandbox false, token (echoed), uuid}`, ours the same without the uuid.  A copy of the probe named `loginwindow` receives `aevt/abtm` sent to PSN {0, 1}.  Not shown: the system process on Apple's daemon (it would reach the real loginwindow), Apple's answer to a look-up (only the client was decompiled), pearOS (the FreeBSD lab VM had another agent's launchd stack restarting continuously and a second launchd cannot coexist; `d/darwin/appleeventsd/test/labtest-ae.sh` is ready for it).

### Next steps

1. Run `labtest-ae.sh` on pearOS (darwinator) when the lab VM's launchd is free: Apple's AE.framework from the cache between two processes.
2. Ship the agent (`apps/loginwindow/session`, built on a Mac like the other Mach-O apps) with a LaunchAgent job; today only the GNUstep loginwindow is in the image.
3. Read the entitlements of the sender (`csent`) for command 600 and decode the other commands (process assertions, sessions) from AE.
4. Observe Apple's daemon on the Mac VM when it is free: command 300 reply for a bundle id, ASN {0,1}, the `token` and `uuid` fields.

## Round 2 status (2026-12-15)

- d `feature/appleevents-routing` final commit d925071: hygiene, appleeventsd-live and dock-services-2 all green on macos-15-intel.
- Not done, blocked by shared resources: `labtest-ae.sh` on the FreeBSD VM (other launchd instances running there, two cannot coexist); Mac VM runs (only 5 GB available, 10 GB needed, lock file held/present). Items 3 to 8 of the round 1 list are unchanged.

## Round 3 status (2026-12-15)

- Tried `labtest-ae.sh` on the FreeBSD build VM with the shots stack (launchd, WindowServer) and another launchd running: our launchd logged `notifyd: bootstrap_check_in failed: 00000016`, `aeprobe recv` printed nothing and no send happened. Confirmed: a second launchd cannot get the system bootstrap names while another stack holds them. The test needs an idle VM (or its own VM); nothing was left running or changed (sysctls were already dyld=1, two_volumes=2).
- Mac VM again not usable: 5 GB available, `/tmp/macvm.lock` present.
- No code change. Real fraction unchanged: 3 of about 8 appleeventsd commands (100, 300, 600) implemented; no menu item run on pearOS or the Mac VM.
- Next: run the lab test and the menu items as soon as the shots/release e2e stack is gone and the Mac VM has 10 GB free.

## Round 4 status (2026-12-15)

Blocked again by shared machines, no code added.

- Build VM: the shots launchd stack (WindowServer, notifyd, wsbridge) is still running, so labtest-ae.sh cannot start a second launchd (names already held).
- Mac VM: /tmp/macvm.lock is held (flock -n fails), a Mac qemu is running, free -g shows 6 GB available (10 GB needed). Not touched.
- Real fraction unchanged: 3 of about 8 appleeventsd commands (100, 300, 600). No menu item has run on pearOS or the Mac VM.
- Next: run labtest-ae.sh when the shots stack is gone; Mac VM observations of command 300/600 under flock; then ship loginwindow session job and rewrite AppKit/back-wsd/WsdMenuBar.m (Option alternates, Recent Items, send Apple events instead of running shutdown itself).

## On pearOS, 2026-12-25

The agent is built on FreeBSD (`loginwindow/session/bsd.manifest`, `BSD_ROOT` for the deeper directory) and `iso/build.sh` puts it in `/usr/libexec/pearos/loginwindow-session.app` with the job `com.apple.loginwindow.session`.  The image with that job was not built; the program was copied into a private VM running ISO dv26 and started by hand.

Verified there (software and virgl GL sessions): Apple's `_NSAppleMenu` in Finder and Calculator delivers `rrst`, `abtm` and `apwn` through Apple's AE.framework and our `appleeventsd` to the agent (the first delivery between processes proven on pearOS).  Restart shows the dialog with the countdown, Cancel works, Force Quit lists the running applications.  Restart and then "Restart" took the VM down; it did not come back up within five minutes (cause not determined).

Not working: About This Mac opens the launcher but no window appears, because nothing serves `com.apple.systemprofiler` (on a Mac, System Information does).  Not tried: Shut Down, Log Out, Lock Screen, Sleep.
