# screencaptureui ("Screenshot", apps/screencaptureui)

Measured on the Mac VM (macOS 26.7.2), 2026-12-18, by starting `screencapture -iU` and by the system way (Command-Shift-5 through the QMP socket), with the accessibility tree, the window list and QMP screendumps.

VM trap: over ssh, `screencapture` and accessibility work only in the first step after a boot; QMP screendump and QMP input events always work.

## The original

`com.apple.screencaptureui`, LSUIElement, a launch agent with the Mach service `com.apple.screencaptureui`. The window list shows layer 24 (overlay), 1499 (toolbar), 1000 (tooltips) and 3 (the "Screenshot" window).

- **Overlay:** 1280 x 800 at 0,0. In selection mode the screen is dimmed 50 % black outside a rectangle (default 960 x 600, centred) with a dashed black and grey 1 pt border and eight 8 pt grey handles with a white ring. In window mode the window under the pointer is tinted blue (about 24 % alpha). The entire-screen mode shows nothing.
- **Toolbar:** a glass pill 550 x 50, its left edge at the display's middle (`toolbarOrigin` "{640, 59}"). Buttons: close (16), entire screen, window, selection (44 x 36 hit areas), a separator, the same three for recording, a separator, "Options" (78 x 36), and a blue "Capture" (79 x 36), which becomes "Record" in the recording modes and "Capture" with a timer. Tooltips: Capture Entire Screen, Capture Selected Window, Capture Selected Portion, Record ..., Stop Screen Recording.
- **Options menu:** Save to (Desktop, Documents, Clipboard, Mail, Preview, Other Location...), Timer (None, 5 Seconds, 10 Seconds), Options (Show Floating Thumbnail, Remember Last Selection), Capture (Show Mouse Pointer). In the recording modes: QuickTime Player instead of Clipboard and Preview, Microphone (None), Show Mouse Clicks.
- **Preferences** it writes in `com.apple.screencapture`: `location` and `location-last` ("~/Documents/"), `target` (file, clipboard, mail, preview), `captureDelay`, `show-thumbnail`, `save-selections`, `showsCursor`.
- **After a capture:** the file is written at once ("Screenshot 2026-12-18 at 08.44.37.png") and a thumbnail 128 x 80 (white 4 pt frame) appears at the bottom right for about 5 seconds. A click opens the "Screenshot" window (960 x 600 at 160,80: close, title, markup, delete, share, Done). A right click gives Save to Desktop, Documents, Clipboard, Open in Mail, Preview, Photos, Show in Finder, Delete, Markup, Close. During a recording the pill shrinks to a stop button and the menu bar gets a stop item.
- **Texts:** the `Localizable.loctable` of the bundle (`CAPTURESCREEN` and others).

## Ours

Equal on screen for everything above: overlay (50 % dim, eight handles), window picker, toolbar, options menu, thumbnail and its menu. After the same clicks it writes the same preference keys (`captureDelay`, `location`, `location-last`, `save-selections`, `show-thumbnail`, `showsCursor`, `target`). The real capture works and saves with Apple's file name and the `kMDItemScreenCapture*` metadata. `apps/screencapture -U` starts it (`PEAR_SCREENCAPTUREUI`). The shared picture, preference and file-name code is in `common/ScreenShotFile.h`.

## Not written or not verified

Video recording (Record does nothing), the Markup tools (the button is greyed), a remembered selection, the pointer in the picture, the thumbnail animation and stacking. The last edit (writing `toolbarOrigin` at start) was not recompiled after the final VM session. Not checked on pearOS.
