# Paired Devices (apps/paireddevices, branch feature/paireddevices)

Our `Paired Devices.app` (`com.apple.PairedDevices` 7.1 / 715.2).  The original shows the pairing manager of Rapport (`RPPairingManagerUIController`, private frameworks Rapport, RapportUI, CoreUtils) and also serves an XPC listener.

Observed on the Mac VM: a window `Paired Devices` of 468 x 256 (CGWindowList), an empty list with alternating rows and, under it, a spinner with `Looking for devices...`; menus from its nib are the Xcode template (Paired Devices, File, Edit, Window, Help).  Ours: same size (468 x 256), same texts and layout (list 428 x 150 at 20,24; spinner and label under it), the same menu titles.

Not done: the pairing itself (Rapport is Apple's private protocol: it is not guessed), the XPC listener (`listener:shouldAcceptNewConnection:`), the template menus' actions (Open, Save ... are inert as in the original), key equivalents were set to the template's usual ones and were **not** read from the original (the accessibility dump of menus timed out).  The window never finds a device, which is also what the original shows with nothing paired.

Build: `sh build.sh OUT`; `--selftest` (5 top-level menus).  Pictures: `paireddevices-window(.png / -full.png)`, `paireddevices-apple-window-full.png`.
