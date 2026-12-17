# Display Calibrator

Our own `Display Calibrator.app` (apps/displaycalibrator, branch feature/displaycalibrator f9e276c, merged to apps main). Written 2026-12-17.

## Measured on the Mac VM (macOS 26.7.2)
- Frame and the Introduction pane of Apple's Display Calibrator. Only pane 1 (Display Adjustment) was saved as a reference picture.

## Ours
- Frame and the Introduction pane match Apple's.
- Continue is disabled: the following panes are not written.

## Verified
- Built and run on the Mac VM with the vGPU boot; compared by screenshot.
- Picture: displaycalibrator-intro (Mac VM, not pearOS).

## Not verified
- All panes after the Introduction (the first pass clicked 8 times through Apple's app but only pane 1 was kept).
- Colour wheel hue orientation and the slider look differ slightly from Apple's.
- Not run on pearOS.
