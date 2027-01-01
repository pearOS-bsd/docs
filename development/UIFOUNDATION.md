# UIFoundation: our own text system

Repository `pearOS-bsd/UIFoundation`.  Goal (point 16 of [LIST-18.md](LIST-18.md)): the desktop without Apple's
UIFoundation.  `open/build-appkit.sh` (on a Mac) and `open/build-appkit-bsd.sh` (on FreeBSD, the one the image uses)
build it as `/open/UIFoundation` and re-export it from `/open/AppKit`; `UIFOUNDATION=mac` takes the cache's instead
(`iso/build.sh` passes the variable through; no image has been built with it yet).

## Demand

Measured 2026-12-31 on macOS 26.7.2 with `UIFoundation/tools/demand.py` (imports and selector names of every Mach-O
in 26 applications, 10 desktop programs and Apple's AppKit).  UIFoundation has 155 classes with 4,031 methods.

| imported by the applications and desktop programs | programs |
|---|---|
| `NSFont` | 30 |
| `NSParagraphStyle`, `NSMutableParagraphStyle` | 21, 19 |
| `NSLayoutManager`, `NSTextContainer` | 15, 14 |
| `NSShadow`, `NSTextAttachment`, `NSTextStorage`, `NSFontDescriptor` | 12, 10, 9, 7 |
| `NSTextLayoutManager`, `NSTextContentStorage`, `NSTextTab`, `NSTextRange` | 4 or fewer |
| data symbols (attribute names, document attributes, font weights) | 81 symbols; `NSFontAttributeName` in 27 |

Apple's AppKit imports 147 UIFoundation symbols, 40 of them classes (also `NSTypesetter`, `NSTextSelection`,
`NSStringDrawingTextStorage`, `_NSAttributeRun`, `UINibDecoder`): that is the size of the job of running Apple's AppKit
over ours.  Selector names by class (most first): `NSFont` 58, `NSLayoutManager` 61, `NSTextContainer` 30,
`NSAttributedString` 27 (RTF, drawing, measuring), `NSTextAttachment` 21, `NSString` 16 (drawing, measuring).  A
selector name does not say which class it is sent to, so these overstate.

## Done, compared with Apple's by the same program (`tools/mac-diff.sh`, CI `compare`)

* 273 exported constants, printed by `test/constprobe.m` from Apple's image and from ours.
* `NSFont`, `NSFontDescriptor`: the objects are CTFont and CTFontDescriptor, classes `NSCTFont : UIFont : NSFont` and
  `NSCTFontDescriptor : UIFontDescriptor : NSFontDescriptor`, registered with `_CFRuntimeBridgeClasses` (as observed
  with `object_getClass` on a `CTFontRef`).  335 lines of `test/font_probe.m` are equal.  A system font's `fontName`
  comes from its `NSCTFontUIUsageAttribute`; a requested weight takes the first usage that is not lighter.
  Not equal and left out of the probe: the extra archive keys of the title bar font and of
  `userFixedPitchFontOfSize:0` (`NSFontUsesAppearanceFontSize`, text style descriptor).  Not compared: text style fonts
  (`preferredFontForTextStyle:`), `UIFont`'s own methods, `NSFontCollection`.
* String drawing and measuring (`NSStringDrawing.m`, `UIFTypesetter.m`): 652 lines of `test/stringdraw_probe.m`,
  sizes and pixel hashes.  Line metrics decompiled from `-[__NSFontExtraData initWithFont:]` and
  `_NSMeasureDefaultLineHeight`: ascender and descender rounded apart; a font without leading whose accented capitals
  leave its box gets 20 % more above; the system font up to 21 pt rounds the descender up without font leading.
* TextKit 1 (`NSLayoutManager` with `NSTextContainer`): 197 lines of `test/layout_probe.m` (line fragments, glyph
  positions, hit testing, pixels).  Contiguous layout only; no temporary attributes, custom typesetter or delegate
  calls.
* `NSShadow`, attachments in layout and drawing, RTF reading and writing: 107 lines of `test/rich_probe.m`; the RTF
  written is byte for byte Apple's for the probe's cases.  No HTML or office formats.
* TextKit 2 (`NSTextContentStorage`, `NSTextLayoutManager`, layout and line fragments, segments, selections and caret
  navigation, viewport controller): 239 lines of `test/textkit2_probe.m`, drawing hashes included.  Rendering
  attributes (drawing only; a rendering underline is not drawn, the background is the box of the font) with the
  validator, and layout on demand: fragments are kept while their paragraph is unchanged, an enumeration lays out only
  with `EnsuresLayout` and then keeps the places of the others, `ensureLayout...` moves them.  Equal in those sections
  of `test/incremental_probe.m`.
* Exclusion paths (TextKit 1 and 2): `-[NSTextContainer lineFragmentRectForProposedRect:...]` cuts the band of a line
  with CoreText's private `CTFramesetterCreateCGRectArray` / `CTFramesetterFindRectPosition`, as Apple's (decompiled);
  parts of 14 points or less are not used (measured).  530 lines of `test/exclusion_probe.m`.
* Tables (TextKit 1): column widths by the rule of `-[NSTextTableBlock...]` layout helper (decompiled), row spans,
  vertical alignment, block rectangles, backgrounds and borders: 391 lines of `test/table_probe.m`.  Nested tables are
  not laid out; a point in the padding above a cell answers differently from Apple's.
* RTF and RTFD with lists (one nested level probed) and tables, attachments in files and wrappers, the ranges of blocks
  and lists, the non-contiguous layout questions: 240 lines of `test/rtfd_probe.m`.  Layout itself is always whole:
  with non-contiguous layout allowed only the answers about what is laid out follow Apple's.
* Selection navigation (`destinationSelectionForTextSelection:...`, granularities, points with modifiers, the column
  kept by up and down): the left-to-right section of `test/incremental_probe.m` is equal (2027-01-01).
* Not done: navigation in right-to-left and mixed text (Apple moves visually, by bidi runs); real non-contiguous layout
  (Apple estimates what is not laid out as one 14 point line for every 64 glyphs, last section of the probe).  The probe
  is therefore not in the default list of `tools/mac-diff.sh`.
* Earlier: `NSTextStorage`, paragraph styles, tabs, lists, table classes ([APPKIT-SAME-AS-APPLE.md](APPKIT-SAME-AS-APPLE.md)).

Known differences, not in the probes: how much a truncated line is tightened; underlines do not skip descenders; no
`minimumScaleFactor` shrinking, `NSStringDrawingUsesDeviceMetrics` or superscript in layout; an attachment's image is
drawn only if it answers `CGImageForProposedRect:context:hints:`.

## On pearOS

2027-01-01, round 3: the probe programs built on the Mac, run on a booted pearOS (test image dv26, current `darwinator.ko`, macOS 26.7.2 cache).
Ours and Apple's classes give the same output (0 differing lines of font, string drawing, layout and RTF), with the cache's CoreFoundation and with
ours (`DYLD_FRAMEWORK_PATH`).  What differs from the Mac on that machine differs for Apple's classes too (installed fonts; the frameworks' resource
files are not on the disk).

Found and fixed on the way:

* **Hang in `mach_msg` with our CoreFoundation and no `cfprefsd`** (CoreFoundation 2c8554e): the XPC error handler of the preferences connection took
  the lock that `load()` holds over a synchronous send, so the send was never failed.  The pasteboard had the same pattern.  The same program: 2 of 16
  probe runs hung before, none of 80 after.
* **Hebrew and Arabic with our CoreFoundation** (the 11 string drawing lines; 23 on the Mac): CoreText calls
  `CFAttributedStringGetStatisticalWritingDirections`, which was a stub.  Now: first strong character of each line (an embedding or override counts,
  isolates are skipped), as measured; parity test in `spi3.c`.  Apple's language-aware rules are behind feature flags that are off and are not
  implemented; only the measured cases are compared.
* **RTF**: the font class is looked up by family name (`NSRTFFontFamilyMappings.plist` of the system and five names of its own), and the `cocoartf`
  number is `+[NSRTFWriter cocoaVersion]`'s (both decompiled).

To test a replacement CoreFoundation on the image, mount an empty tmpfs over `/System/Library/Frameworks` and `PrivateFrameworks`: with
`DYLD_FRAMEWORK_PATH` dyld looks at the disk, where the ELF frameworks of GNUstep sit at the Mac's paths, and stops.

### With `/open/AppKit` linked against ours

2027-01-01, round 4: `open/build-appkit.sh` builds `src/` as `/open/UIFoundation`, re-exports it from `/open/AppKit` and
leaves out of AppKit the classes it has; `open-patch.py` points programs that link UIFoundation to it.  Built on the Mac,
run on a booted pearOS (dv26), Apple's probe programs against ours on the same machine: font, string drawing, layout and
TextKit 2 equal; `hello` and `win` from `tests/open-programs` show their windows and text on the running WindowServer
with our library mapped.  `/open` is read-only on the image: the test mounted a tmpfs over it.

Round 6 (2027-01-01), the same pair built on FreeBSD: font, string drawing, layout, rich text and TextKit 2 give 0
differing lines against Apple's classes on the same machine.  The two window programs were not run again.

* **Colour table in RTF** (`cssrgb` on macOS): `-[NSColor CGColor]` of the open AppKit returned device RGB for every
  colour.  It now keeps the colour's own space.
* **SIGBUS of Apple's RTFD probe**: not our library.  Apple's `-[NSTextAttachment _textAttachmentCell]` creates
  `NSApplication`, which asserts because the test hides the system frameworks; the exception unwinds through
  `_dispatch_client_callout`, whose personality slot in the x86_64 shared cache holds an unslid, non-canonical value.
  macOS 26.7.2 crashes there too (SIGSEGV).  pearOS reports SIGBUS because FreeBSD turns the general protection fault
  into SIGBUS and darwinator does not translate it: a small difference from XNU, not changed.

Building on FreeBSD against the headers of ravynOS needs care (CI `appkit-bsd` in `open` checks it): a function that the
headers declare and macOS does not export (`NSLocationInRange`) is a call to address 0 with `-undefined
dynamic_lookup`; their inline geometry functions differ from Apple's and are turned into declarations, except
`CGRectMake`, `CGPointMake` and `CGSizeMake`, which CoreGraphics does not export.

## Next, by demand

The `UIFont` side of the fonts, the remainder of the classes Apple's AppKit imports
(`NSTypesetter`, `NSStringDrawingTextStorage`, `_NSAttributeRun`, `UINibDecoder`), the gaps listed above, then an image build with ours.
