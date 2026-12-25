# Numbers from the decompiled Dock

macOS 26.7.2, x86_64 slice of `Dock.app`, read with Ghidra through REA. Symbols are kept (`DockBar::`,
`DOCKTileLayer::`, `DOCKIndicatorLayer::`). Only numbers are recorded here.

Main classes: `DockBar` (layout, magnification, floor), `DOCKTileLayer` (tile art, glass chicklet, labels),
`DOCKLabelLayer`, `DOCKIndicatorLayer`, `DockGlassMaterial{Environment,LayerController,LayoutConfiguration}`,
`DockBarMouseEventHandler`.

* Running indicator (`DOCKIndicatorLayer::updateIndicatorForSize:`, 0x100011d43): tile size 33 and up, 4 x 4
  with radius 2; below, 3 x 3 with radius 1.5.
* Tile layout (`DOCKTileLayer::_computeLayoutFrameFromBounds:`, 0x10011c472): the image layer is the tile bounds
  inset by `tileInset` on every side. By `barOrientation` (0 bottom, 1 left, 2 right) the origin gets extra
  `tileInset` on the sides and, when the floor flag is set, 5 pt towards the screen edge (+5 right, -5 bottom
  and left).

Not read yet: `tileInset` per tile size, the bar geometry accessors, the magnification code
(`DockBar::updateWithContext:`, 0x100108ab2), label metrics, the glass layout configuration.
