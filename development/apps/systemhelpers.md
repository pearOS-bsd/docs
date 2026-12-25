# Small system apps

Apple's texts are read from the system bundle at run time (`apps/common/SystemBundle.h`); none are in the repository.

| program | ours | missing |
|---|---|---|
| Batteries | the empty 1024 x 705 window and menus | device list, widget |
| Apple Diagnostics | the consent window; both buttons quit | session pages |
| Enhanced Logging | the window and "not supported" sheet | the supported flow |
| Xcode Previews | black window with text and link | the picture, the link, Xcode connection |
| Stage Manager onboarding | the window; Turn On writes `com.apple.WindowManager` `GloballyEnabled` | |
| WorkoutAlert | the "Cannot Open Workout" alert | opening a workout |
| Automator Application Stub | the "damaged or incomplete" alert | running a workflow |

Not written: ShortcutsActions, SystemIntents and MusicRecognitionMac (empty windows), FamilyExtensionHost (a test harness for a private service).
