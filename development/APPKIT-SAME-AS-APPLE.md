# AppKit: ours in place of Apple's

Goal: our AppKit and UIFoundation replace Apple's and a program cannot tell. Comparisons run on GitHub
`macos-26` runners; Apple's binaries are never in a repository. For name coverage of all frameworks see
[ABI-COMPLETENESS.md](ABI-COMPLETENESS.md).

pearOS runs Apple's AppKit from the user's cache. Our AppKit (`AppKit/decompiled`, built into `/open/AppKit` by
`open/build-appkit-bsd.sh`) is a separate line of work.

## Size of the job

Apple's AppKit 26.7.2 has about 2,800 Objective-C classes, 65,800 method symbols and 5,029 exports. Ours has a
few hundred classes. In a count over 22 real programs, 956 distinct AppKit symbols are imported and ours
defined 708 of them (74 %); of the Finder's 413, 368. Missing: newer private classes (`NSGlassView`,
`NSWritingToolsCoordinator`), C functions (`NSAccessibility*` helpers, `NSRectClip`, `NSDrawNinePartImage`,
alert sheets) and Swift names.

Defining a name is not behaving like Apple. By method names, of the classes both have, ours has about 11 %
(`NSView`, `NSWindow` a few percent). The counts were not repeated since 2026-12-16.

## What is compared and equal

| Part | Where | Test (workflow) | Result |
|---|---|---|---|
| 2,162 exported string and floating point constants | `AppKit/decompiled/src/AppKitConstants.m` (`tools/appkit-constants.py`, `gen-constants.py`) | `constants` | all equal, on the runner and under darwinator. A value often differs from its name (`NSAccessibilityChildrenAttribute` is `@"AXChildren"`) |
| `NSTextStorage`, `NSConcreteTextStorage` | `UIFoundation/src` | `textstorage` | 340 lines identical; 343 of 343 on pearOS |
| `NSParagraphStyle`, `NSMutableParagraphStyle`, `NSTextTab` | `UIFoundation/src` | `paragraphstyle` | identical (on pearOS one difference: the archive of a decimal tab's terminator, from that Foundation) |
| `NSTextList`, `NSTextBlock`, `NSTextTable`, `NSTextTableBlock` | `UIFoundation/src` | `reflect` | samples identical |
| custom view drawing: `NSRectFill*`, `NSFrameRect*`, `NSRectClip`, `NSBezierPath` fill, stroke, clip, device colors | `AppKit/decompiled/src/OpenDrawing.m` | `window` (`window_probe`) | 10 of 10 scenes pixel identical |
| `NSView` display path: needs display flags, `display*`, `lockFocus`, `cacheDisplayInRect:toBitmapImageRep:` | `OpenDisplay.m`, `NSView.m`, `NSBitmapImageRep.m` | `window` (`display_probe`) | 54 of 54 lines identical; cached bitmaps differ by at most 1 level |

A real window of ours shows and redraws on a test window server under darwinator
(`decompiled/test/window_hello.m`, `tools/vm-window-hello.sh`; pictures `appkit-window-hello-pearos.png`,
`appkit-window-display-pearos.png`). CoreGraphics there is Apple's.

## Behavior found

`NSTextStorage`:

* `+alloc` returns `NSConcreteTextStorage`; `copy` is an `NSConcreteAttributedString`.
* `edited:range:changeInLength:` takes the old range. Merged edits: `start = min(starts)`,
  `end = max(end, location + length) + delta`.
* Deletes and attributed replaces report mask 3, string replaces 2, attributes 1; a zero length change nothing.
* Order in `processEditing`: will notification, delegate will, fix attributes, layout managers (last added
  first), did notification, delegate did. With nothing edited it still notifies, mask 0, range
  `{NSNotFound, length}`.
* A run without a font is read as Helvetica 12. Coding keys `NSString`, `NSAttributes`, `NSDelegate`.

Paragraph style and tabs:

* `NSTextAlignmentRight` is 2, center 1; archives use right 1, center 2.
* A new style has 12 left tabs at 28 to 336; setting nil restores them, an empty array removes them.
* Setters do not clamp. Right to left default for ar, he, fa, ur.

Text blocks: dimensions Width 0, MinimumWidth 1, MaximumWidth 2, Height 4, MinimumHeight 5, MaximumHeight 6.
`NSTextList` compares by identity.

Views and drawing:

* Apple's oval is a move and four curves from -45 degrees without `closePath`; the rounded rect starts top left
  with corner factor 0.55228.
* `NSRectFill` copies, it does not composite.
* A child view's axis flips only when it is flipped against its parent.
* `setNeedsDisplay:NO` is ignored for a view in a window. `display` of such a view draws nothing at once; the
  window draws at the next run loop turn.
* `cacheDisplayInRect:` draws at once, in Generic RGB without a window and sRGB with one; rows padded to 16
  bytes. On macOS 26 a view does not clip its subviews.

## Replacing Apple's class

Inserting a library with `DYLD_INSERT_LIBRARIES` does not replace a class of the shared cache: the runtime
keeps Apple's. Replacement means replacing the whole image (UIFoundation with `NSLayoutManager` and `NSFont`,
because Apple's layout manager calls about 20 private selectors of the text storage). Not done on a Mac, and
`/open/AppKit` takes UIFoundation from the cache.

## Missing

* `NSLayoutManager`, `NSFont`, `NSFontDescriptor`, `NSShadow`, `NSGlyphInfo`, colour classes.
* `NSTextContainer`, `NSStringDrawingContext`, `NSTextAttachment` have partial cores (line break mode range,
  copy, descriptions and archive keys differ).
* Layout and drawing methods of the text block classes; threading of the text storage.
* `NSView`: layout, tracking areas, layers, animation, constraints, `clipsToBounds`.
* Text and image drawing; button and text field cells.
* With our CoreGraphics underneath, curved edges differ, 12 functions our AppKit imports were missing, and it
  cannot yet be put under AppKit on pearOS (see [COREGRAPHICS-PARITY.md](COREGRAPHICS-PARITY.md)).
