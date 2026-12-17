# Input method containers

Our own containers for KoreanIM, SCIM, TCIM, TYIM, VietnameseIM, PressAndHold, TrackpadIM, TransliterationIM and EmojiFunctionRowIM (apps/inputmethods, branch feature/inputmethods 0259381, merged to apps main). Written 2026-12-17.

## Measured on the Mac VM (macOS 26.7.2)
- Each of Apple's containers opens a window of 480 x 392.

## Ours
- All nine are built and run; the window size is 480 x 392 for all nine, as Apple's.
- They are containers only: no input engine (candidate window, dictionary) is written.

## Verified
- Built and run on the Mac VM with the vGPU boot; size compared by screenshot and System Events frame.
- Picture: koreanim-window (Mac VM, not pearOS).

## Not verified
- The window position differs from Apple's and varies per container.
- No typing through any of them was tried.
- Not run on pearOS.

## Not written (measured only, 2026-12-17)
Quick Look Simulator, Accessibility Tutorial, Panel Editor, Build Web Page, MakePDF, Share Screen Request, the two Japanese input methods, SoftwareUpdateLauncher and Cocoa-AppleScript Applet stay running with at most a menu bar and no window 10 s after launch; what triggers their windows is unknown. DictationIM, FileSystemUIAgent, MCXDiskAuthorization, Remote Desktop Message, Shared Screen Viewer and Web App never ran as a process after `open` (no UI). Wish is a Tcl/Tk launcher. How pearOS resolves bundle ids through launchservicesd for the no-UI ones was not checked.
