# Setup Assistant

Source: `apps/setupassistant`. The original is an 800 x 600 panel over a blurred backdrop. Only its Update page has been observed; the first-run flow cannot be reached on a Mac VM.

Ours has 18 pages with the original's English texts from its `Localizable.loctable` and SiriSetup.framework: country, languages, accessibility, privacy, transfer, Pear Account, terms, create account, express setup, appearance, update. `SETUPASSISTANT_PAGE=<name>` starts on a page.

It writes `com.apple.SetupAssistant` (`DidSee*`, `LastSeen*`), `AppleLanguages`, `AppleLocale`, `AppleInterfaceStyle` and `com.apple.SoftwareUpdate`. Sign-in shows Apple's server error. Account creation runs `sysadminctl` as root (never run).

Not verified: page layouts and order against the original.
