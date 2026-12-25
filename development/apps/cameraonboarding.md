# Continuity Capture and Center Stage onboarding

Source: `apps/continuitycaptureonboarding`, `apps/cinematicframingonboarding`. Originals `com.apple.ContinuityCaptureOnboardingUI` and `com.apple.CMViewSrvc`, both view services.

The originals are borderless white windows at level 200: 482 x 546 "Use iPhone as a Webcam" and 494 x 560 "Center Stage". Ours have the same windows and strings, with pictures drawn in code. The second shows "(null) is now using Center Stage.", as the original does.

Missing: the XPC context that names the app and enables Continue, Learn More and the other buttons. Remind Me Later closes the window.
