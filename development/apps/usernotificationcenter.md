# UserNotificationCenter

Source: `apps/usernotificationcenter`. The window that `CFUserNotification` shows for other programs.

## On a Mac

| job | program | service |
|---|---|---|
| `com.apple.UserNotificationCenter` | `uncd` | `com.apple.UNCUserNotification` |
| `com.apple.UserNotificationCenterAgent` | `UserNotificationCenter.app` | `com.apple.UNCUserNotificationAgent` |

## Protocol

- The client looks up `com.apple.UNCUserNotification` and sends one Mach message: `msgh_id` = flags, body = 4 zero bytes and an XML plist with `Token` and `Timeout`, reply port a send-once right. `uncd` forwards it to the agent with `AlertSource` added.
- The reply's `msgh_id` holds the button (0 default, 1 alternate, 2 other, 3 cancel or timeout), check box `i` as `1 << (8 + i)`, pop-up choice as `n << 24`. Text field values are in a plist body.

## Ours

A Cocoa program that serves the agent name, and with `--uncd` also the daemon name. It works with Apple's client and behind Apple's `uncd`, for buttons and check boxes. Job: `launchd/com.apple.UserNotificationCenterAgent.plist`. On pearOS, Apple's CoreFoundation sends the message; this has not been run there.

Missing: returning typed text, `AlertTopMost`, sound, `LocalizationURL`, the login window instance.

## Related windows on a Mac, not wired

- The Apple events permission prompt (Don't Allow, Allow): `tccd` should ask through this window.
- The encrypted disk image password prompt.
- Problem Reporter: a 520 x 195 window "<App> quit unexpectedly." with Show Details, OK, Reopen; preference `com.apple.CrashReporter` `DialogType`.
- PowerChime (`com.apple.powerchime`): plays `connect_power.aif` when AC is attached.
