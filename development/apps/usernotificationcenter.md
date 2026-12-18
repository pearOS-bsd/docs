# UserNotificationCenter (apps/usernotificationcenter)

`com.apple.UserNotificationCenter` 82, `NSUIElement`.  The alert window that `CFUserNotification` shows for other programs.  Written 2026-12-18 from the triage of the system helpers (DEFAULT-APPS.md: "role NOT covered", highest visibility).  Measured on the Mac VM (macOS 26.7.2, 1280 x 800); sources and the README are in apps `usernotificationcenter/`.

## What the Mac does

Launchd jobs (plists read on the Mac VM): `com.apple.UserNotificationCenter` (system daemon `/System/Library/CoreServices/uncd`, Mach service `com.apple.UNCUserNotification`), `com.apple.UserNotificationCenterAgent` (per user, `UserNotificationCenter.app`, service `com.apple.UNCUserNotificationAgent`) and `com.apple.UserNotificationCenterAgent-LoginWindow` (the same program in the login window session, KeepAlive).

* Client to daemon: Apple's open source `CFUserNotification.c` (`CoreFoundation/upstream/CF`): `bootstrap_look_up2("com.apple.UNCUserNotification")`, one Mach message, `msgh_id` = the CFUserNotification flags, body = 4 bytes (descriptor count 0) + an XML plist of the dictionary plus `Token` and `Timeout`, reply port = a send-once right.
* Daemon to agent (captured with a dump server in place of the agent, Apple's `uncd` forwarding a client's request): the same message, same flags, same reply port, the plist plus `AlertSource` (the client's process name).  Flags seen: 2 caution, 3 plain, 1 note; `0x20003` plain with the secure-field bit of field 1.
* The agent answers on the client's reply port: `msgh_id` = response flags (button 0 default, 1 alternate, 2 other, 3 cancel; a timeout of the request's `Timeout` also answers 3), body a plist (`TextFieldValues`) when there are text fields.  Check box `i` is `1 << (8 + i)`, the pop-up selection `n << 24`.

The window (AX tree and screen dumps through QMP, pictures `usernotificationcenter-window.png`, `-complex-window.png`, `-notice-window.png` in `~/.pear/pics/apps`): `AXSystemDialog`, level 8, 260 wide, 349 wide with text fields; an image 66 x 66 at (19, 19); header at y 99; message at y 125; then progress bar (317 wide), pop-up (319 x 26), text rows (label 61 wide, field 250 x 23), check boxes (radio buttons with the radio flag), then the buttons (230 x 30 stacked, 112 x 30 side by side).  Icons: note and stop from CoreTypes (`AlertNoteIcon`, `AlertStopIcon`), caution a yellow triangle, plain the generic application icon.

## pearOS

`apps/usernotificationcenter` (commit `ba15008` on apps main): a Cocoa application with the raw Mach server; it serves `com.apple.UNCUserNotificationAgent` and, with `--uncd`, also `com.apple.UNCUserNotification` (pearOS has no `uncd`).  The window is an `NSAlert` with an accessory view built from the dictionary.  launchd job: `launchd/com.apple.UserNotificationCenterAgent.plist` (both names, program `/usr/libexec/pearos/UserNotificationCenter.app`).

Both directions on the Mac VM (`test/check.sh`, eight kinds of `test/client.c`, a picture and the AX tree of each, the button pressed through System Events):

1. Apple's client (CoreFoundation of the Mac) against our program serving both names (`check.sh both`, Apple's `uncd` booted out): the eight alerts show and the responses (button, check boxes) reach the client.
2. Apple's `uncd` against our agent (`check.sh agent`, only the agent name is ours): the same eight alerts, the same responses.

The AX tree matches the Mac's (window 349 x ~344 with text fields; subrole, rows and button frames within 2 points: our text field and pop-up frames are 2 points taller than the Mac's).  Not done: the typed text coming back (buttons were pressed without typing), `AlertTopMost` over the screen saver, the sound, `LocalizationURL`, the login window instance.  **Not run on pearOS, and pearOS's own `CFUserNotification` (`CoreFoundation/src/CFUserNotification.c`) still shows the alert in its own process instead of sending this message**: next step is to make it send the Mac's message, then every daemon's alert goes through this window.

## Measured for the next helpers (not written)

* **Problem Reporter** (the crash dialog; `ReportCrash` agent starts it through `openApplicationAtURL:configuration:` with a custom Apple event, `com.apple.ProblemReporter`, preference `com.apple.CrashReporter` `DialogType`): started for a crashing GUI app 4 s after the crash.  Window "Problem Report for Crashy" 520 x 195 at (380, 156), a title with the proxy icon of the `.ips` file, caution icon 66 x 66, bold "<App> quit unexpectedly.", the text "Click Reopen to open the application again. This report will be sent automatically to Apple.", a disclosure triangle "Comments", buttons `?` (help, 26 x 26), Show Details, OK, Reopen (105 x 26); picture `problemreporter-window.png`.  The Apple event's class and id were not captured.
* **PowerChime** (job `com.apple.powerchime`, `LSUIElement`, started by notifyd `com.apple.system.powersources.source`): strings of the binary: plays `connect_power.aif` on AC attach (`handlePowerAttach`, `ChimeOnAllHardware` / `ChimeOnNoHardware` defaults of `com.apple.PowerChime`, needs an `InternalBattery` otherwise), keeps a display wake assertion while it plays, shows a battery HUD (`BatteryWindow`, BatteryUIKit) on attach; a notify post on the VM did not start it (no battery).
