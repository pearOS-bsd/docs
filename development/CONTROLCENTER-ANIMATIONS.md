# Control Center animations

The real panel is SwiftUI, so its animations are not in the CoreAnimation stream. The values come from the
binary (`/System/Library/CoreServices/ControlCenter.app`, x86_64, macOS 26.7.2, read with Ghidra) and from
`lldb` breakpoints on the SwiftUI animation constructors (`research/cc-trace/animbp.py`).

## At run time

| Animation | When |
|---|---|
| `interpolatingSpring(mass 1, stiffness 631.6547, damping 51.6603, velocity 0)` | panel opens (response 0.25 s, damping 1.03) |
| `spring(0.25, 0.75)`, `spring(0.2, 1.0)` | pointer hover and press on tiles |
| `spring(0.5, 0.85)`, `spring(0.5, 1.0)`, `spring(0.33, 0.825)` | value and view changes |

No `easeInOut`, `easeOut` or `linear` call was seen while using the panel.

## In the code

| `spring(response, damping)` | Use |
|---|---|
| (0.5, 0.85) | a control's value changes (sliders, AirPlay, background sound) |
| (0.33, 1.0) | expanding and collapsing a module |
| (0.4867, 1.0) | live activities and banners |
| (0.6283, 0.7333) | banner dismissal |
| (0.5, 1.0) | view transitions |
| (0.15, 0.85) | interactive (drag, press) |
| (0.5, 0.3) | not identified |

`interpolatingSpring(mass 2, stiffness 300, damping 50)` is the page or modal anchored to its control
(`modalAnchoredFromDisplayable`); it was not seen firing at run time. The durations of the `easeInOut`,
`easeOut` and `linear` sites are not read.

## Ours

`CCSwiftUISpring(keyPath, response, damping)` builds a `CASpringAnimation` with stiffness
(2 pi / response)^2, damping 2 zeta sqrt(stiffness), mass 1. The panel opens with the run time spring (scale and
opacity), the page with `interpolatingSpring(2, 300, 50)`. The starting scales (94 % and 96 %) are guesses;
the fade-out (0.12 s) and the state cross-fade (0.15 s) are approximations.

Compared on a GPU Mac VM (`research/cc-trace/rec-panel.sh`): the panel opens with the same timing. The real
page grows out of its control in about 3 frames; ours scales from the panel's corner and takes about 5.
