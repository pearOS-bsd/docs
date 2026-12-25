# Dock animations

Measured on the Mac VM (macOS 26.7.2) from the accessibility tree and screenshots;
`research/dock-trace/axpoll.c` samples at 200 Hz. The Mac VM has no GPU, so GPU effects such as the genie warp
cannot be seen there.

## Magnification (`apps/dock-cocoa/DockMagnify.m`)

Preferences `magnification`, `largesize` (default 128), `tilesize`. Measured with tile size 46, largesize 80, 25
items, pointer at x = 100, 400, 640, 900, 1200:

* The slot of an item is 49.9 at rest and 83.6 under the pointer. With d the distance from the pointer to the
  item's centre at rest, `slot(d) = 49.9 + (83.6 - 49.9) g(d)`, `g(d) = (1 + cos(pi (d / 175)^1.2)) / 2` for
  d < 175, else 0 (error under 0.6 px on 31 points). Peak slot = largesize + 3.6.
* Separators grow from 22.4 to about 34.6 (0.415 of the icons' growth).
* The item under the pointer keeps the pointer at the same fraction of its slot. Positions match within 0.7 px
  for pointer x 100 to 900; at 1200 the real Dock clamps at the right end, which ours does not.
* The bar widens past the screen edge, keeps its height of 66, and icons overflow upwards from the baseline.
* The hover label rides on the magnified icon.

Not measured: enter and leave timing (ours eases over about 0.1 s), whether the range of 175 depends on the
sizes, side orientations (done by symmetry).

## Launch bounce (`DockBounce.m`)

Period 0.69 s, height 14.4 px at tile size 46 (scaled with the tile), delay 0.05 s; off when `launchanim` is
false.
