# Scroll views and flipped layers in the compositor

Code: `WindowServer/src/ca_scene.c` (`paint_layer_f`, `flipped_y`). Test: `WindowServer/test/test_scroll.c` with
`test/data/finder-list-layers.txt`, run by `make check`.

## What AppKit commits for an NSScrollView

List view of a folder with five items (the Finder logs the layer tree when `/tmp/finder-debug` exists):

    FCListContent         view not flipped    gf 0
      NSScrollView        view flipped        gf 1
        NSVisualEffectView  view not flipped  gf 1   (undoes the flip)
        NSClipView        view flipped        gf 0   frame 0,0 705x436  bounds origin (0,-28)  masksToBounds
          NSTableView     view flipped        gf 0   frame 0,0 793x408
            NSTableRowView  view flipped      gf 0   frame y = 5, 29, 53, 77, 101  masksToBounds
              NSTableCellView  view not flipped  gf 1
        NSClipView (header)  view flipped     gf 0   frame 0,0 705x28

* `geometryFlipped` is `view.isFlipped XOR` the flip of the parent's layer, so the flip accumulates down the
  tree as a parity. A layer's sublayers are measured from the top when the parity from the root to it is odd.
* A negative bounds origin moves the content down (the room for the table header). The y of a child of a flipped
  parent is `ph - (fy - pby + h)`.
* `masksToBounds` layers clip their sublayers (`ca_canvas.clip`); `hidden` layers are not drawn.

## Flag bits

The 64-bit word at 0x28 of the layer object (`CA::Render::Layer::show`): `masksToBounds` 0x28, `hidden` 0x2a,
`geometryFlipped` 0x2b, `doubleSided false` to `flipsHorizontalAxis` 0x2c to 0x2f, `contentsDither false` 0x30,
`contentsAlignsToPixels` 0x32, `contentsOpaque` 0x33. In the high word at 0x2c these are `masksToBounds` 0x100,
`hidden` 0x400, `geometryFlipped` 0x800.

## Scroll pocket and portals

The blur of content under the toolbar is described in `FINDER-PIXEL-DIFF.md`.

## NSComparisonResult in the SDK headers

ravynOS's Foundation headers declare `NSComparisonResult` as a 32-bit enum; on the Mac it is `NSInteger`. A
comparator block built against them returns -1 as `0x00000000ffffffff`, which Apple's Foundation reads as
positive, so `sortUsingComparator:` sorts backwards. `dyld/tools/sdk/patch-foundation-headers.py` and the app
build scripts patch the headers. Programs built against an older copy of `sdk/ravyn` must be rebuilt.

## Tools

* `/tmp/ca-tree-canvas` (a width): log the layer tree painted on canvases of that width (`ca_tree:`).
* `CA_RAW=dir` (also in `/var/run/wsbsd/wsd.env`): write every commit to `dir/ca.bin` and `ca-ool-*`;
  `tools/caoffline` paints them offline.
* Restarting the window server in a test VM leaves old daemons spinning until a reboot.
