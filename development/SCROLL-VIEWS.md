# Scroll views and flipped layers in the compositor

Written 2026-12-02 while fixing the Cocoa Finder's list, column, icon and gallery views.  The code is `WindowServer/src/ca_scene.c`
(`paint_layer_f`), the tests are `WindowServer/test/test_scroll.c` (run by `make check`) with the fixture
`WindowServer/test/data/finder-list-layers.txt`.

## What AppKit commits for an NSScrollView (measured)

The Finder logs the layer tree of a window when `/tmp/finder-debug` exists (`FCBrowser.m` `dumpLayers`: class of the layer, the view that
owns it and its `isFlipped`, frame, bounds, position, `geometryFlipped`, `masksToBounds`, `hidden`).  List view of a folder with five items:

```
FCListContent         view not flipped            gf 0
  NSScrollView        view flipped                gf 1
    NSVisualEffectView  view not flipped          gf 1   (undoes the flip)
    NSClipView        view flipped                gf 0   frame 0,0 705x436   bounds origin (0,-28)   masksToBounds
      NSTableView     view flipped                gf 0   frame 0,0 793x408
        NSTableRowView  view flipped              gf 0   frame y = 5, 29, 53, 77, 101  (24 high)  masksToBounds
          NSTableCellView  view not flipped       gf 1   (the flip toggles back for a non-flipped view)
    NSClipView (header)  view flipped             gf 0   frame 0,0 705x28
```

* AppKit sets a layer's `geometryFlipped` to `view.isFlipped XOR (flip of the parent's layer)`: the flip **accumulates** down the tree
  (a parity), a flipped view whose superview is already flipped has `gf` 0.  A layer's `gf` therefore says how the y of its **sublayers** is
  measured: from the top when the parity of the chain root..layer is odd.
* The clip view's bounds origin (0, -28) leaves room for the table header (full-size scroll content).  With y measured downwards, a point q of the
  clip view is at `q - bounds.origin` below the top of the clip view: **a negative origin moves the content down**.
* `masksToBounds` is set on the clip view, on every row and on the scrollers; `hidden` on the knob slot of an overlay scroller.

## What the compositor did wrong (before 2026-12-02)

1. (`146bf7e`) the parity was not accumulated: the table came out mirrored (rows in reverse order).
2. The bounds origin of a flipped parent was subtracted in the bottom-up frame: `y = (ph - (fy + h)) - pby`.  The right term is
   `ph - (fy - pby + h)`, i.e. `+ pby`.  With `pby = -28` the table sat 56 px too high: its first rows were drawn over the header and, outside the
   clip view, under the toolbar (`flipped_y()` in `ca_scene.c`).
3. `masksToBounds` was not implemented (the file header said "Not yet: transforms, masks"): the document view of a scroll view ran over everything
   around it.  Now the painter keeps a clip rectangle (`ca_canvas.clip`) that every `masksToBounds` layer narrows for its sublayers.
4. `hidden` layers were drawn.

## Where the flag bits come from (decompiled)

`CA::Render::Layer::show` of QuartzCore (a debug printer) tests the bits of the 64-bit word at offset `0x28` of the layer object and prints their names:
bit `0x28` `masksToBounds`, `0x2a` `hidden`, `0x2b` `geometryFlipped`, `0x30` `contentsDither false`, `0x32` `contentsAlignsToPixels`, `0x33` `contentsOpaque`,
`0x2c`..`0x2f` `doubleSided false`, `sortsSublayers false`, `usesWebKitBehavior`, `flipsHorizontalAxis`.  The high half is the word that `ca_scene` calls
`unk[2]` (offset `0x2c`): `masksToBounds` = `0x100`, `hidden` = `0x400`, `geometryFlipped` = `0x800` (the last one agrees with what was measured on
NSHostingView's layer, `SwiftUI/docs/EVIDENCE.md`).  `CA::Render::Layer::compute_frame_offset` returns "complex" when `(flags & 0x8800) != 0`, so a flipped
layer's frame goes through `compute_frame_transform` (a matrix) on the Mac; `ca_scene` does the equivalent for the flip with `flipped_y`.

## Verified in the guest (2026-12-02, new ISO, WindowServer with the fixes)

* List view: the header is on top, the rows start below it, nothing is drawn over the toolbar, the icon column shows file, file, folder, folder, file.
* Icon view: the icons start at the top of the content area.
* The remaining "list view reversed" symptom was NOT the compositor: the rows came out in descending order from the application
  (`resort` ran with `asc=1`, every comparison returned -1, the result was `Gamma.csv,Folder2,Folder1,Beta.txt,Alpha.txt`).  The layer tree the
  window server received had the widest text (Gamma.csv, kind "CSV document") in the first row, so the rows were in the order the Finder sent.
  Cause: the headers of ravynOS' Foundation (`Foundation/upstream/ravynos-Foundation/Headers/Foundation/NSObject.h`) declare
  `typedef enum NSComparisonResult { -1, 0, 1 }`, a 32-bit enum; on the Mac it is an `NSInteger`.  A comparator block compiled against it returns -1 as
  `0x00000000ffffffff` in rax, which Apple's Foundation reads as +4294967295 ("a is greater than b"), so every `sortUsingComparator:` sorted backwards
  (only blocks that compute the value themselves; a block that returns the result of a message send passes rax through and works, which hid it).
  Fix: `dyld/tools/sdk/patch-foundation-headers.py` makes it `enum NSComparisonResult : long` (commit 078ce9d); every program built with
  `try-appkit.sh` / `build-appkit-bsd.sh` headers gets it.  Programs built against an already assembled `sdk/ravyn` copy must be rebuilt after the SDK
  headers are assembled again.
* Column view: `FCColumnView.m` sizes the NSBrowser to its columns (commit f56f486 in `apps`); verified in the guest only for the part that does not
  depend on it (the first column lists the items in order); the four empty columns still showed with the old Finder binary, the rebuilt one was not
  looked at because the shared guest was saturated (load 50, 5 to 9 FPS).
* Stray knob after the slider drag: not reproduced again; with hidden layers skipped and `masksToBounds` clipped the old culprit (a hidden layer drawn
  unclipped) is gone; not verified in the guest.

## The File menu (menu bar) is not a compositor problem

On the guest `WindowServer.log` of the click on "File": window 260 (frame 102,31 314x698) is created, placed, level 101, ordered in, and **no second
window and no render context ever follow** (`render context N (client ...): window M at the window of the client` is missing).  A right-click context
menu creates two windows: the frame window (261, 251x235) and a content window (262) that gets a render context and is ordered in relative to the
frame window.  So for the menu bar menus AppKit never creates (or never attaches a context to) the content window; `ca_scene.c` has nothing to draw.
Next step is on the AppKit side: what the menu bar tracking does differently from `popUpMenuPositioningItem` (not a scroll view problem: the menu is
not painted at all).  The guest was too slow (load 50) for more experiments: menus took more than 10 s to fill in.

## The scroll pocket (not done)

`NSScrollViewMirrorView` (titlebar, 720x52) holds an `NSPortalView` with a `CAPortalLayer`: the Mac shows the top of the scroll content blurred under the
toolbar through a portal.  `ca_scene` decodes the portal layer (class `P`) but paints nothing for it.  The faint rows over the Finder's toolbar in the
old screenshots were the unclipped table, not the portal.

## Tools

* `/tmp/ca-tree-canvas` (a number: the width of the canvas): the compositor logs the tree it paints on canvases of that width (`ca_tree:` lines
  with the five flag words) without a restart.
* `CA_RAW=dir` (also through `/var/run/wsbsd/wsd.env`): every commit and its out-of-line data are written to `dir/ca.bin` and `ca-ool-*`; `tools/caoffline`
  paints them again offline.
* Every restart of the window server in the test VM leaves the daemons of the old stack spinning in the kernel (they cannot be killed, load 50 to 100)
  until the VM is rebooted; plan for few restarts and a reboot afterwards.
