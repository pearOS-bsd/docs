# Screenshot (screencaptureui)

Source: `apps/screencaptureui`; shared code in `common/ScreenShotFile.h`. `screencapture -U` starts it (`PEAR_SCREENCAPTUREUI`).

## The original

- Layers: overlay 24, toolbar 1499, tooltips 1000.
- Selection: the screen is dimmed 50 % outside a rectangle (default 960 x 600) with eight handles.
- Toolbar pill 550 x 50: close, entire screen, window, selection, three recording modes, Options, Capture.
- Options: Save to, Timer (none, 5, 10 seconds), floating thumbnail, remember selection, show pointer.
- Preferences in `com.apple.screencapture`: `location`, `location-last`, `target`, `captureDelay`, `show-thumbnail`, `save-selections`, `showsCursor`.
- A capture is saved at once as "Screenshot <date> at <time>.png" and a 128 x 80 thumbnail shows for 5 seconds.

## Ours

The same overlay, window picker, toolbar, menu, thumbnail, preference keys, file name and `kMDItemScreenCapture*` metadata.

Missing: video recording, Markup, remembered selection, pointer in the picture, thumbnail animation. Not checked on pearOS.

On the test Mac VM, `screencapture` and accessibility work over ssh only in the first step after a boot; QMP screendumps and input always work.
