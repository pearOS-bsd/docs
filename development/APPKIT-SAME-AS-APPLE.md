# AppKit: ours in place of Apple's (measured, 2026-12-15)

Goal of the owner: our AppKit and UIFoundation can take the place of Apple's on the Mac and a program cannot tell.  This page says what was measured, what was done in the first slice, what the tests prove and what is still open.  Evidence is on the pages of the runs named below (GitHub Actions, `macos-26` runner = the macOS we follow); the real binaries were only read on the laptop (`~/.pear/extracted/AppKit`, never in a repository).

## 1. What has to be provided (inventory)

Real AppKit of macOS 26.7.2 (x86_64, from the cache): 2,797 Objective-C classes, 65,777 method symbols, 5,029 exported symbols.  Ours (`/open/AppKit`, built on FreeBSD by `open/build-appkit-bsd.sh`): 295 classes, about 3,600 method symbols.  Method symbols are an upper bound for behaviour: a name that exists can still do too little.

What real programs import from AppKit (22 programs of the Mac and third parties, `nm -u`, only names that the real AppKit exports): 956 distinct symbols.

| program | AppKit imports | ours before | ours now |
|---|---|---|---|
| Stickies | 37 | 37 | 37 |
| Digital Color Meter | 14 | 11 | 14 |
| Calculator | 26 | 18 | 25 |
| Font Book | 40 | 35 | 37 |
| Preview | 208 | 145 | 200 |
| CotEditor | 282 | 137 | 176 |
| Finder | 413 | 210 | 368 |
| all 22 together (distinct) | 956 | 333 (35 %) | 708 (74 %) |

"ours" counts a name that the library defines.  Stickies also uses four classes of UIFoundation (`NSFont`, `NSLayoutManager`, `NSTextContainer`, `NSTextStorage`): of these our UIFoundation slice has `NSTextStorage`.

What is left in the 248 names: 42 classes (mostly private ones of the newest AppKit: `NSGlassView`, `NSWritingToolsCoordinator`, ...), 53 C functions, metaclasses and instance variable symbols (`NSAccessibilityUnignoredAncestor`, `NSRectClip`, `NSDrawNinePartImage`, `NSBeginAlertSheet`, ...), 153 Swift-mangled names.

Class by class (names of methods, from the symbol tables of the real AppKit and of ours): of the 226 classes that ours and Apple's both have, Apple's have 29,214 method symbols and ours has 3,116 of them (11 %); `NSView` 26 of 1,401, `NSWindow` 55 of 2,232, `NSTableView` 18 of 1,173, `NSTextFieldCell` 0 of 165, `NSBezierPath` 51 of 123, `NSColor` 93 of 291.  Real symbols count categories and private helpers too, so this is a floor, not the share of behaviour a program needs.

## 2. Slice 1: the data constants of AppKit (AppKit repository)

Every data constant that AppKit exports and that is a string or a floating point value is now defined by `decompiled/src/AppKitConstants.m`: 2,162 (the 1,447 that the public headers declare: 1,422 strings and 25 values such as `NSFontWeightBold` and `NSAppKitVersionNumber`; and 715 more that the symbol table of the real AppKit has and that are string literals, found without a header).

* How: `tools/appkit-constants.py` reads only the NAMES and types from the headers of the runner's SDK, `decompiled/test/constants_dump.m` reads the VALUES from the process that links the real AppKit, `tools/gen-constants.py` writes the file.  Workflow `.github/workflows/constants.yml` builds the committed file into a dylib, reads it with the same program and diffs against the real one: **all equal** (public part: run 49492632438; with the 715 private ones: the workflow `constants`, same program).  On the pearOS VM the `/open/AppKit` built from it, loaded by the real dyld on darwinator, gives the same 2,162 values (diff of the two lists empty).
* What it replaced: 104 older definitions in `decompiled/src/*.m` and `open/stubs-extra.m`.  **70 of them had a wrong value** (the name used as the value: `NSAccessibilityChildrenAttribute` was `@"NSAccessibilityChildrenAttribute"`, Apple's is `@"AXChildren"`; the pasteboard, appearance and view animation constants too) and **15 were functions where Apple has a string** (`NSAccessibilityButtonRole`, ...: a program reading the data symbol would have read machine code).  Nobody noticed because no test compared values.
* 999 of the 1,447 values differ from the name, so a guess by name is not possible.
* Built with `open/build-appkit-bsd.sh` on the FreeBSD VM: 241 objects, 0 failed, no duplicate symbol; the tests of `decompiled/Makefile` link the file too.
* 160 of the public names live in other libraries (UIFoundation, ...) and are only re-exported by the real AppKit (`NSFontAttributeName` and the other attribute names, the document attributes, ...); the file defines them all because our UIFoundation is a stub; they move when ours is loaded.
* NOT covered: 12 symbol table names that are not string literals (created at run time), integer and struct constants (`NSEdgeInsetsZero`, `NSZeroRect` come from Foundation), constants that are created at run time instead of being literals.

## 3. Slice 2: NSTextStorage (UIFoundation repository)

`UIFoundation/src/NSTextStorage.{h,m}`: `NSTextStorage` (abstract) and `NSConcreteTextStorage`, notifications, delegate protocol, layout manager list, edit state, attribute fixing (default font), keyed coding.  NSLayoutManager, NSTextContainer, NSFont stay open.

How it was made (rule "do what Apple does"): the interface comes from the class dump of UIFoundation in the cache (`ipsw dyld macho ... --objc`, instance variables, selectors, protocols); the behaviour from `test/textstorage_probe.m`, one program that runs against Apple's class (`-framework AppKit`) and against ours (Foundation only) on the runner and prints what a program can see.  `.github/workflows/textstorage.yml` diffs the two outputs: **the diff is empty** (run 49492653754, 340 lines: classes, notifications, delegate calls with masks and ranges, merging of edits, layout manager calls, fixing, exceptions, coding keys).

Facts found in Apple's behaviour (each is a line of the probe; ours does the same):

* `+[NSTextStorage alloc]` returns an `NSConcreteTextStorage`; `copy` is an `NSConcreteAttributedString`, `mutableCopy` an `NSConcreteMutableAttributedString`; `attributedSubstringFromRange:` is not a text storage.
* `edited:range:changeInLength:` takes the range of the characters that were replaced (the old range).  The state is a start, an end in the new coordinates and the summed change.  With several edits: `start = min(starts)`, `end = max(end, location + length) + delta`, `editedRange = {start, end - start}`.  Fitted on 67 combinations of previous and new edit, all 67 equal.
* `deleteCharactersInRange:` and `replaceCharactersInRange:withAttributedString:` report both masks (3), `replaceCharactersInRange:withString:` only characters (2), attribute changes only attributes (1); a change of zero length reports nothing.
* Outside a group every edit runs `processEditing` at once; inside `beginEditing`/`endEditing` (nested; an unbalanced `endEditing` does nothing) only the last `endEditing` does.  Order: will notification, delegate will, fix attributes, layout managers (the last one added first), did notification, delegate did.  Edits made by the delegate during "will" merge into the state and do not start another round.  `processEditing` with nothing edited still notifies, with mask 0 and range `{NSNotFound, previous length}`; afterwards the location is `NSNotFound` and the length stays.
* `addLayoutManager:` does not look for a duplicate and calls `setTextStorage:` on it; `removeLayoutManager:` removes one entry and calls `setTextStorage:nil`.
* Attributes are fixed when they are read: a run without `NSFont` gets Helvetica 12 (the same object, so equal runs merge); the read answers with the longest run.  `fixesAttributesLazily` is YES, `ensuresFixingAttributes` YES, `ensuresFixingFontAttributes` NO.
* Coding: class `NSTextStorage`, keys `NSString` (a mutable string), `NSAttributes`, `NSDelegate`; secure coding.

Fraction: of the 66 selectors that the class dump lists for `NSTextStorage` 43 are public and 28 of them are implemented (missing: `coordinateAccess:`, `coordinateEditing:`, `coordinateReading:`, `beginEditTrackingForContextRange:`, `endEditTracking`, `fixGlyphInfoAttributeInRange:`, `fontSetChanged`, `setEditedMask:`, `textStorageController`, `setTextStorageController:`, `cui...`, `finalize`), 2 of 23 private ones; `NSConcreteTextStorage` 18 of 30 (the rest are locking and intent helpers).  Not compared: threads (reader/writer lock), the Swift attributed string bridge, scripting, writing tools tracking.

## 3b. Slice 3: NSParagraphStyle, NSMutableParagraphStyle, NSTextTab (UIFoundation repository)

Same method: `test/paragraphstyle_probe.m` (257 lines of output: defaults, what the setters keep, tab stops, copies, equality per property, description text, archive keys, language directions) runs against Apple's classes and against `src/NSParagraphStyle.m` + `src/NSTextTab.m`; `.github/workflows/paragraphstyle.yml` diffs them (empty diff on macos-26, run 49495604426).  The core that was in the AppKit repository (`decompiled/src/NSParagraphStyle.m`, written from the class dump only) was replaced; the probe found these differences from Apple, all fixed:

* `NSTextAlignmentRight` is 2 and `NSTextAlignmentCenter` is 1 (the old header had them the other way round); the archive keeps the old numbers (right 1, center 2).
* A new style has 12 left tab stops at 28, 56, ... 336, `allowsDefaultTighteningForTruncation` YES; `setTabStops:nil` brings the 12 back, `@[]` keeps none; the default tabs are archived as null, set tabs as an array.
* `addTabStop:` keeps the array sorted by location (the 12 default tabs included), `removeTabStop:` removes one equal tab.
* The setters do not clamp (negative spacing is kept); the alignment is one byte (-1 gives 255), a writing direction other than -1, 0, 1 becomes 0; `setParagraphStyle:nil` resets every field.
* `isEqual:` looks at every field including the tightening flag and the tab stops; `copy` of an immutable style is the style.
* `description` of a style and of a tab (`28L`, `12.25C`, `R`, `J`, `N`, `?`, `D` for a decimal tab, then the options); archive keys (`NSAlignment`, `NSWritingDirection` = direction + 1, `NSTabStops`, zero values left out); an `NSTextTab` archives `NSLocation`, `NSType`, and `NSTextAlignment` only when it has options; a decimal tab has the decimal separator of the locale as column terminator.
* `+defaultWritingDirectionForLanguage:` is right to left for ar, he, fa, ur, ... (ours does not ask NSLocale: the Foundation of a system without locale data answers left to right for every language).

Not covered: text lists and text blocks inside a style (only the empty arrays were compared), the Markdown presentation intents, `horizontalAlignment`/`baselineInterval` and other private selectors.  The copy in `AppKit/decompiled/src/NSParagraphStyle.*` and `NSTextTab.*` stays until the build takes UIFoundation's sources (then it is deleted).

## 3b2. Slice 4: NSTextList, NSTextBlock, NSTextTable, NSTextTableBlock (UIFoundation repository)

`test/reflect_probe.m` goes through the Objective-C runtime only, so one file runs against Apple's classes and ours: superclass chain, protocols, method and property names, defaults, what the setters keep, copies, equality, `description`, archive keys, plus samples (`.github/workflows/reflect.yml`; the samples must be identical, the class surface is reported).  The samples are identical (list markers of 22 formats for 13 item numbers, block layers and archive, table flags, table block); found and fixed: the dimension numbers of `NSTextBlockDimension` (Width 0, MinimumWidth 1, MaximumWidth 2, Height 4, MinimumHeight 5, MaximumHeight 6; the old header had them wrong), the storage of a block (slots 0-6 dimensions, 8-19 padding, border and margin by edge; value types as a bit mask, the vertical alignment in its top two bits and cut to 3), the archive keys (`NSParam<n>`, `NSValueTypes`, `NSNumCols`, `NSTableFlags` 1 collapse, 2 hide, 4 fixed layout, `NSRowNum`, ...), the markers (alphabetic markers wrap after z, below 1 they run on into the characters before `a`; roman numerals only 1 to 3999; octal and hexadecimal unsigned; hyphen is U+2043, box is U+25AB), `NSTextList` compares by identity, `-[NSTextTableBlock init]` raises.
NOT done: the layout and drawing methods of the block classes (`rectForLayoutAtPoint:...`, `boundsRectForContentRect:...`, `drawBackgroundWithFrame:...`, 3 to 4 per class; they need the layout manager), the keys of the border colors in the archive (not sampled: needs `NSColor`), `NSShadow` (needs `NSColor`).

## 3b3. Measured gaps: NSTextContainer, NSStringDrawingContext, NSTextAttachment

The same probe (`.github/workflows/reflect-text.yml`, a report, not a gate) on the cores that were written in the AppKit repository (copied to `UIFoundation/src` unchanged): methods of Apple's class against ours (names): `NSTextContainer` 56 against 16 (all 16 are Apple's), `NSStringDrawingContext` 58 against 10 (7 are Apple's; the tracking adjustment members are not on Apple's class), `NSTextAttachment` 54 against 19.  Also different: `NSTextContainer.lineBreakMode` setter: Apple's turns a value outside 0 to 5 into 0, ours keeps it, `copy` raises in ours (Apple's makes a new object), the `description` of all three, `NSTextAttachment.allowsTextAttachmentView` is YES by default and `fileType` stays nil when set through the key (ours takes the string), the archive (`NSTextContainer`: keys `NSLayoutManager`, `NSMinWidth`, `NSTCFlags`, `NSTextLayoutManager`, `NSTextView`; `NSTextAttachment`: `NSFileWrapper`).  Not fixed in this run (time); they are the next step of the list below.

## 3c. Run on pearOS itself (not on a Mac)

The same two probes were built for pearOS (`UIFoundation/tools/vm-run.sh`: clang for x86_64-apple-macosx, ld64.lld, the header tree of dyld/tools/sdk) and run on the FreeBSD VM under darwinator with the real dyld and the real Foundation of the cache.  Output of our NSTextStorage there: **343 of 343 lines identical** to Apple's NSTextStorage on macOS 26.  The samples of the list and block classes: identical too (the class surface differs by the layout and drawing methods).  Output of our NSParagraphStyle family: identical except for the archive of the decimal tab's column terminator (the character set of that Foundation encodes a range as a string; on macOS the diff is empty).  The 1,447 constants of `/open/AppKit` (built on FreeBSD, loaded by the dyld of the VM through `constants_dump`) are **1,447 of 1,447 equal** to the values read from the real AppKit on the runner.  All on the VM happened in `/root/wf-appkit` only; nothing of the system was changed.

## 3d. Slice 5 (round 2, 2026-12-16): a window whose view draws itself (AppKit repository, branch `wf/appkit-diff`)

Why this slice: the simplest programs (a custom `NSView` with `drawRect:`) need the drawing calls, and ours had none of them: `-[NSBezierPath fill]`, `stroke`, `addClip`, `+fillRect:`, `NSFrameRect` and `-[NSView displayRectIgnoringOpacity:inContext:]` did not exist (the window drew only the controls that the backend paints itself), `NSRectFill` used source-over where Apple copies, and a view that is flipped against its parent was drawn upside down.

* New `decompiled/src/OpenDrawing.m` (no window server dependency, every call goes to the CGContext of the current `NSGraphicsContext`): `NSRectFill` (copy, as Apple), `NSRectFillUsingOperation`, `NSRectFillList(UsingOperation)`, `NSFrameRect`, `NSFrameRectWithWidth(UsingOperation)` (four pieces that do not overlap), `NSRectClip`; `NSBezierPath` `fill`, `stroke` (width, cap, join, miter, flatness), `addClip`, `+fillRect:`, `+strokeRect:`, `+clipRect:`, `+strokeLineFromPoint:toPoint:`; `-[NSView displayRectIgnoringOpacity:inContext:]`; `NSColor` `colorWithDeviceRed:...`, `colorWithDeviceWhite:alpha:`. The `NSFrameRect` stand-in of `open/stubs-extra.m` is gone.
* `OpenDrawView` (OpenBackend.m): the axis of a child is the axis of its parent, turned over inside the frame only when the child is flipped against the parent (before: only the view's own flag; a flipped Finder-style parent with unflipped children drew them upside down).
* `NSBezierPath` found by the probe and fixed: Apple's oval is a `moveTo` and four curves from -45 degrees counter-clockwise (no `closePath`), the rounded rect starts top left, uses 0.55228 as corner factor and ends with `closePath` + `moveTo`, a close element carries the start of its subpath, and `bounds` is the tight box while `controlPointBounds` has the control points (ours had the two swapped).

Test: `decompiled/test/window_probe.m` is one program (public API only; Apple's SDK headers on a Mac, ours through `probe_compat.h` on pearOS) that draws 10 scenes into a 48 x 36 bitmap through `displayRectIgnoringOpacity:inContext:` (rectangles with translucent copy and source-over, frames, ovals, strokes with caps and joins, even-odd fill, clip, graphics state, flipped and nested views) and prints every pixel and the elements of four paths; `tools/pixeldiff.py` compares two outputs.  Workflow `.github/workflows/window.yml` builds our AppKit on the runner with `open/build-appkit.sh` (the Mac build) and runs the probe against Apple's AppKit and against ours; the probe prints `IMAGE <class> <path>` so the output shows which image answered (ours: the workspace copy of `/open/AppKit`, never Apple's).
* On pearOS (FreeBSD VM, real dyld on darwinator, the real CoreGraphics of the cache, our AppKit built by `open/build-appkit-bsd.sh` into a private directory, `AppKit/tools/vm-window-probe.sh`): **10 of 10 scenes identical to Apple's on macOS, pixel for pixel**; 32 of 33 path lines identical (the last one is `bounds` of a path that touches 0: Apple prints 0, ours -2.2e-16).  First run of the probe: 5 of 10 (nested flipped views upside down; oval and clip edges off by up to 6 of 255); after the flip and flatness fixes 6 of 10; after Apple's oval and rounded rect elements 10 of 10.
* On the macOS runners (macos-26 and macos-15-intel, run 49838176122 of the AppKit workflow `window`; our AppKit against Apple's CoreGraphics): **10 of 10 scenes identical on both**, same as the VM.  With **our CoreGraphics** (the `CoreGraphics` branch `feature/cg-slice-geometry-bitmap`, interposed over the runner's with `DYLD_INSERT_LIBRARIES`, `pcg_calls` read from the process: `OVERRIDE ours-loaded calls=2468`, our AppKit image answers): scenes with rectangles, frames, nested and flipped views are identical; scenes with curves differ at the edges (up to 32 of 255; the known curve flattening and stroke joins of our CoreGraphics, see COREGRAPHICS-PARITY.md).  Our AppKit imports 84 CoreGraphics functions; our CoreGraphics defines 72 of them (missing: `CGColorCreateSRGB`, `CGColorSpaceCopyName`, `CGContextSetShouldAntialias`, `CGContextSetTextMatrix`, `CGContextSetTextPosition`, `CGDataProviderCreateWithCFData`, `CGPathCreateMutableCopyByTransformingPath` and the five `CGPDF*` calls); it has no `CGContextSetFlatness` yet (the AppKit calls it from `fill`, `stroke`, `addClip`).
* A real window: `decompiled/test/window_hello.m` (titled window, a view that draws an oval, rectangles, a frame and a line) runs on the FreeBSD VM against a window server of its own (private socket, `WindowServer -t`, `AppKit/tools/vm-window-hello.sh`; nothing system-wide changed, everything stopped afterwards) and the screenshot of the screen shows the window: `appkit-window-hello-pearos.png` (title bar, shadow, rounded corners from the window server, the content from our drawing calls).  This is our AppKit and the cache's CoreGraphics; **our CoreGraphics is not under it on pearOS yet** (the cache's CoreGraphics cannot be replaced by an inserted library there; it needs the cache-less world).
* Not done: the Mac VM (the reims one) was not started (11 GB of memory available but the VM takes 16 GB; the macOS runners did the work, with long queues); a window of the same program drawn by Apple's AppKit next to ours (the screenshot compare) needs the Mac VM or a runner with a screen.

Fraction: the drawing calls a custom view needs are now 18 functions and methods (8 C functions, 7 `NSBezierPath`, 1 `NSView`, 2 `NSColor`), all compared pixel for pixel in the probe (10 scenes); of the 29,214 method names of the classes ours and Apple's share this adds 10; `NSView` and `NSWindow` remain at a few percent of their method names (layout, tracking areas, layers, animation, the display machinery `setNeedsDisplayInRect:`, `displayIfNeeded`, backing stores, are not there).  Text drawing (`NSString drawInRect`, `NSFont`) and images (`-[NSImage drawInRect:]`) are not in this probe.

## 4. Ours in place of Apple's

* **Not achieved on the Mac.**  The Mac VM was not used: only 5 GB of memory were free (rule: 10 GB) and a Mac VM of another agent was running; macOS CI took its place.
* Tried on the runner: `DYLD_INSERT_LIBRARIES=libtextstorage.dylib` in a program that links the real AppKit.  The Objective-C runtime reports `Class NSTextStorage is implemented in both .../UIFoundation and .../libtextstorage.dylib` and **keeps Apple's** (the image of the class stays UIFoundation, run 49492653754, step "Ours in place of Apple's").  So the class from the cache cannot be overridden by inserting a library; a replacement means replacing the whole UIFoundation image (SIP is off on the Mac VM) together with `NSLayoutManager` and `NSFont`, because Apple's layout manager calls about 20 private selectors of the text storage that ours does not have.
* On pearOS itself `/open/AppKit` takes `UIFoundation` from the cache (`open/stubs-tbd/UIFoundation.tbd`); `NSTextStorage` of ours is therefore not loaded there yet.

## 5. Next steps (in this order)

Round 2 list (2026-12-16): (a) the probe with text and images (`drawInRect`, `NSFont` metrics against CoreText), (b) `NSButton`, `NSTextField` cells drawn into the same bitmap against Apple's (appearance differs: only the metrics at first), (c) `setNeedsDisplayInRect:` / `displayIfNeeded` / `lockFocus` and `cacheDisplayInRect:toBitmapImageRep:` so the probe can use the public path, (d) `CGContextSetFlatness` and the missing 12 CoreGraphics functions in the CoreGraphics repository, then the probe with our CoreGraphics at 10 of 10, (e) the Mac VM run with our AppKit loaded in place (`DYLD_INSERT_LIBRARIES` cannot replace a cache class; replace `/System/Library/Frameworks/AppKit.framework` on an overlay of the VM) when 16 GB are free.

Older list:

0. `NSShadow`, `NSGlyphInfo`, `NSFontDescriptor` and the colour classes with the same probe (they need `NSColor` / CoreText).
1. `NSLayoutManager` + `NSTextContainer` + `NSFont` into UIFoundation with the same probe method; then the one image replaces the cache's on the Mac VM.
2. The 95 C functions and private constants that programs import (`NSAccessibility*` helpers, `NSRectClip`, `NSDrawNinePartImage`, alert sheet functions).
3. Run the probes on the Mac VM too (needs 10 GB free) to compare against 26.7.2 instead of the runner's 26.x.
