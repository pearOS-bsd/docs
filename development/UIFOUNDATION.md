# UIFoundation: our own text system

Repository `pearOS-bsd/UIFoundation`.  Goal (point 16 of [LIST-18.md](LIST-18.md)): the desktop without Apple's
UIFoundation.  Not used by the image yet: `/open/AppKit` still takes UIFoundation from the cache.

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
  positions, hit testing, pixels).  Contiguous layout only; no exclusion paths, temporary attributes, custom
  typesetter or delegate calls.
* `NSShadow`, attachments in layout and drawing, RTF reading and writing: 107 lines of `test/rich_probe.m`; the RTF
  written is byte for byte Apple's for the probe's cases.  No RTFD, tables, lists, HTML or office formats.
* Earlier: `NSTextStorage`, paragraph styles, tabs, lists, table classes ([APPKIT-SAME-AS-APPLE.md](APPKIT-SAME-AS-APPLE.md)).

Known differences, not in the probes: how much a truncated line is tightened; underlines do not skip descenders; no
`minimumScaleFactor` shrinking, `NSStringDrawingUsesDeviceMetrics` or superscript in layout; an attachment's image is
drawn only if it answers `CGImageForProposedRect:context:hints:`.

## On pearOS

2027-01-01: the probe programs built on the Mac (they link our `libUIFoundation.dylib`), run on a FreeBSD VM with
`darwinator.ko` over the macOS 26.7.2 cache.

* With the cache's CoreFoundation: constants and RTF/shadow/attachment output as on the Mac; fonts, string drawing and
  layout differ from the Mac only as Apple's own classes do on that VM (the fonts installed there), except 8 lines of
  `maximumAdvancement` and 6 of the RTF header and font family.
* With our CoreFoundation (`DYLD_FRAMEWORK_PATH`, parity CI artifact built for Apple's Foundation): constants equal;
  string drawing differs in 11 lines, layout in none; the font probe printed the same 335 lines when it finished, but
  it and the RTF probe often stop waiting in `mach_msg` (no daemons run on that VM; the cause is not established).
* The `darwinator.ko` of `/boot/modules` on the lab disk loops in `getfsstat64`; the newer one in `/root/darwinator`
  works.

## Next, by demand

TextKit 2 (`NSTextLayoutManager`, `NSTextContentStorage`), RTFD, the `UIFont` side of the fonts, the hang with our
CoreFoundation, then linking `/open/AppKit` against this library instead of the cache's.
