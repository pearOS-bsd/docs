# Calibration Assistant

Our own `Calibration Assistant.app` (apps/calibrationassistant, branch feature/calibrationassistant 3d3709d, merged to apps main). Written 2026-12-17.

## Measured on the Mac VM (macOS 26.7.2)
- Window frame, title (the display's name), captions and menu titles of Apple's Calibration Assistant.

## Ours
- Frame, title, captions and menu titles match Apple's.
- The controls move but apply nothing: pearOS has no display colour driver to receive a calibration.

## Verified
- Built and run on the Mac VM with the vGPU boot; compared by screenshot and System Events frame.
- Picture: calibrationassistant-window (Mac VM, not pearOS).

## Not verified
- The full menu tree was not diffed against Apple's; the accessibility dump came back empty, layouts were measured from screenshots.
- Applying a calibration (no display driver).
- Not run on pearOS.
