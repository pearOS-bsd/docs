# Setup Assistant (apps/setupassistant)

Original: `/System/Library/CoreServices/Setup Assistant.app`, measured on the Mac VM (macOS 26.7.2), 2026-12-18.

## Measured

An 800 x 600 panel at (240,100) over a blurred full-screen backdrop. Only the Update page ("Update Mac Automatically") was measured as a layout: first-run mode cannot be reached on the Mac VM. Removing `.AppleSetupDone` and turning autologin off still boots into the user session, where the app shows only the Update page.

## Ours

18 pages, with the original's own English texts taken from its `Localizable.loctable` and from SiriSetup.framework. The key names come from its defaults. "Apple Account" is shown as "Pear Account".

Pages: country, languages (Customize leads to preferred languages, input sources and dictation), accessibility, data and privacy, transfer, Pear Account sign in, terms, create account, express set up (Customize leads to location, analytics, screen time and Siri), appearance, update.

`SETUPASSISTANT_PAGE=<name>` starts on a page.

Writes:

- `com.apple.SetupAssistant`: the `DidSee*` and `LastSeen*` keys.
- Global domain: `AppleLanguages`, `AppleLocale`, `AppleInterfaceStyle`.
- `com.apple.SoftwareUpdate`: `AutomaticDownload`, `AutomaticallyInstallMacOSUpdates`.

Sign in: Continue shows Apple's own server-error text, because there is no sign-in service. Account creation runs `sysadminctl` only as root. Otherwise Apple's "Computer account creation failed" alert shows. That path was never run.

## Not verified

The layout of every page except Update, the page order and transitions, the keyboard and Wi-Fi pages, and whether Apple writes the same keys at the same moments.
