# macOS window and control look in our GNUstep AppKit

This applies to the GNUstep-based AppKit (`AppKit/back-wsd`). Programs on Apple's AppKit draw their own look.
Measured on macOS 27 with a probe program using AppKit's own `NSWindow` and controls, dark appearance.

## Window

Client side (`AppKit/back-wsd/WsdMacTheme.m`, a GSTheme and decoration view; `WSD_NO_MACTHEME=1` turns it off,
`WSD_APPEARANCE=light` picks a light palette that was not measured):

* corner radius 16, title bar 32 pt;
* traffic lights 14 x 14 at x = 9, 32, 55, y = 9 from the title bar's bottom;
* title 16 pt high at x = 82, `.AppleSystemUIFaceHeadline` 13 pt, windowFrameTextColor;
* title bar (35,35,36) key, (34,34,34) inactive; content starts 32 pt below the top;
* button gradients (top, middle, bottom): close (247,94,85) (244,83,70) (239,104,97); minimise (251,180,1)
  (253,193,1) (254,207,48); zoom (51,194,1) (0,188,0) (78,194,58); inactive grey 76, 71, 67 with a lighter rim.

Server side (`WindowServer/src/shadow.c`): rounded corners, a Gaussian shadow shifted down (key window sigma 19,
density 0.72, offset 19; other windows density 0.41, offset 18) and a 1 px inner rim, white at 10 %. A window
that sends its own shadow properties uses those (`FINDER-PIXEL-DIFF.md`).

## Controls

Colours are over the window colour. "+N %" means lightened (dark) or darkened (light) by N %.

* Push button and pop-up: rounded rectangle, radius 5, 24 pt high; fill +8 % dark, +7.5 % light; pressed +17 %
  and +16.5 %. Default button (0,122,255), pressed (25,135,255) dark and (0,110,230) light, white title.
* Disabled text: 20 % (dark) or 23 % (light) of the foreground.
* Check box and radio: 16 pt, fill +10 % when off, accent with white mark when on, check box radius 4, 6 pt
  between image and title.
* Text field: 1 px border +5 %, fill (23,24,25) or white, radius 6.
* Search field: capsule, magnifier 14 pt at 8 pt, text at 19 pt, clear button 8 pt from the right.
* Slider: 6 pt track +12 %, 20 pt knob (218,220,222) with a soft shadow.
* Progress bar: 8 pt capsule, track +10 %. Stepper 20 x 24, radius 6. Level indicator: 10 segments, 16 pt high.
* Segmented control: container +8 %, radius 6, selected segment accent; labels centred.
* Tab view: capsule of tabs (selected +20 %) above a rounded box (border +12 %, fill +3.5 %). Group box: panel
  +3.5 %, starting 3.5 pt below the title top.
* Table header 28 pt with a strip 3.5 % lighter and a 1 px hairline.
* Legacy scrollers: 11 pt track (5 % / 4.7 % foreground) and knob, (158,160,164) dark, (122,122,122) light.
* NSVisualEffectView: translucent tint (alpha 0.58, 0.72 for title bar and menu) over a blur of radius 30.
* Menu bar 30 pt. The dark window colour is tinted by the wallpaper ((30,30,30) neutral); light is white.

## NSAlert

`-[NSAlert runModal]` is replaced in `WsdMacTheme.m` (`WSD_NO_MACALERT=1` keeps GNUstep's): borderless panel
260 pt wide, radius 26, icon 52 pt at (26, 26), bold title and 13 pt text at x = 22, 28 pt capsule buttons 16 pt
from the edges, background (31,31,31) dark, (236,236,236) light.

## Comparing

`uitest/` renders every control in a fixed layout; `uitest/tools/compare.py` prints the mean difference per
control against the macOS screenshot. The floor is about 8 because the fonts differ (no San Francisco). Largest
dark-mode differences: date picker 21.7, table 13, combo box 12.3, pressed check box 10.6, checked box 10,
stepper 9.9.

## Missing

Side and top edge resizing, hover glyphs on the traffic lights, title bar vibrancy, toolbars and unified title
bars, full screen. The light appearance was not measured precisely.
