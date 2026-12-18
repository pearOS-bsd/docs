# Continuity Capture and Cinematic Framing onboarding (apps/continuitycaptureonboarding, apps/cinematicframingonboarding)

Originals: `com.apple.ContinuityCaptureOnboardingUI` and `com.apple.CMViewSrvc` (CoreMediaIO Resources), UIKit view services, measured on the Mac VM when started directly, 2026-12-18.

## Measured

Borderless rounded white windows, level 200, title "Untitled", LSUIElement:

- 482 x 546 at (400,104): "Use iPhone as a Webcam", two rows, a footer, Learn More, Remind Me Later, and a disabled Continue.
- 494 x 560 at (394,104): "Center Stage", "(null) is now using Center Stage.", a detail text, "About Camera and ARKit & Privacy...", "Change via the menu bar Video button", a disabled Continue.

A 1 x 1 host window also exists in both. The strings come from the original loctables ("en").

## Ours

Same windows and strings; the two pictures are drawn in code. The Cinematic Framing text shows "(null)" as the original does. Remind Me Later closes the window (assumed).

## Not done

The XPC context that supplies the app name and enables Continue, Learn More (the URL is unknown), the actions of the other buttons, the 1 x 1 window. The accessibility frames were not compared: the original's accessibility walk hung.
