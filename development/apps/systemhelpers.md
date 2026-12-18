# Small system apps found by the window probe (2026-12-18)

Measured on the Mac VM (macOS 26.7.2). The texts of Apple's apps are read from the system app's own bundle at run time (`apps/common/SystemBundle.h`), none are copied into the repositories.

## Batteries (apps/batteries)

`com.apple.Batteries` 1.0, an iPad app. Window "Batteries" 1024 x 705 at (128,30): five empty nested groups, no control, with no accessory paired. Menus: Batteries, File, Edit, View, Window, Help. Ours: the same empty window and menus. Not written: the device list, the widget extension.

## Apple Diagnostics (apps/applediagnostics)

`com.apple.DiagnosticsModeAssistant`. Untitled rounded window 800 x 600 at (240,55): a scroll area with "Terms & Conditions" and the consent text, Disagree and Agree (130 x 38). Menus: the app, Window. Ours: the same, with the texts from `Localizable.loctable` (`DMA_*`). Agree and Disagree quit. The VM showed "By tapping", the table says "By clicking". Not written: the "Personal Data Use" block and its link, the session pages (a session needs Apple's service). The outcome of Agree and Disagree was not observed.

## Enhanced Logging (apps/enhancedlogging)

`com.apple.EnhancedLogging`. Window 800 x 632 at (240,47), transparent title bar, a picture, a bold title, the splash text, Continue. A sheet 260 x 154: "This Mac does not support Enhanced Logging." / "Please contact Apple Support for further assistance." / OK. Ours: the same, with the texts from the loctable (`SPLASH_BODY`, `UNSUPPORTED_DEVICE_*`); the picture is drawn (a ring and a pulse symbol), not Apple's asset. OK quits (the original's action was not observed). Not written: the supported flow (consent, collecting, review, upload).

## Xcode Previews (apps/previewshell)

`com.apple.PreviewShell`, an iPad app. Black window 1024 x 699 at (128,30): a picture 98 x 98, "Preview from Xcode", a link "How do I preview from Xcode" with a Safari symbol. Ours: window, text, link and menus. Not written: the picture (not found), the link address (not found: the button does nothing), the connection with Xcode.

## StageManagerOnboarding (apps/stagemanageronboarding)

`com.apple.windowmanager.StageManagerOnboarding`, LSUIElement. Untitled rounded window 640 x 600 at (320,100), level 3: heading, body, a picture (`StageManager_LT/DK.ca`), "Not Now" and "Turn On Stage Manager". Ours: the same; the picture is loaded as a CAPackage from the system bundle. Turn On writes `com.apple.WindowManager` `GloballyEnabled` and quits (checked on the VM); Not Now quits. Not verified: what the original writes, and the picture on pearOS.

## WorkoutAlert-Mac (apps/workoutalert)

`com.apple.WorkoutAlert-Mac`, handles `com.apple.workout`. With no file: an alert 260 x 234 (icon, "Cannot Open Workout", "This workout cannot be opened on this device because the file format is unsupported.", OK). Ours: the same, with the texts from `WorkoutAlertMac.loctable`. The runner icon is an asset-catalog icon and shows generic. Not written: opening a real workout file.

## Automator Application Stub (apps/automatorstub)

The stub from which Automator applications are copied. Alone it shows a critical alert 260 x 227: "The document "Automator Application Stub.app" could not be opened because it is damaged or incomplete." and OK. Ours: the same. Not written: running a workflow. The Automator badge on the icon was not compared.

## No window as designed

- ShortcutsActions, SystemIntents, MusicRecognitionMac: the 900 x 450 window is an empty SwiftUI hosting view; the first two have no Resources and no extension. Not written.
- FamilyExtensionHost: the window is real (six fields, a disabled "Request Age Range" button, three more buttons or labels) but it is an internal test harness for the private FamilyCircle `FAAgeRangeController`. Every control needs that service, so with no counterpart on pearOS the buttons would be dead. Not written.
- screencaptureui: the window started directly has an empty accessibility tree and nothing visible. The real UI (the `-U` toolbar, the selection, the thumbnail) appears only when `screencapture -U` starts it. Not measured yet.
