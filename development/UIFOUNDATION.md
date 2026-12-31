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
* Earlier: `NSTextStorage`, paragraph styles, tabs, lists, table classes ([APPKIT-SAME-AS-APPLE.md](APPKIT-SAME-AS-APPLE.md)).

Not run on pearOS: the fonts and constants.  Our CoreFoundation only has a stub for `_CFRuntimeBridgeClasses`, so
`NSFont` needs it first.

## Next, by demand

String drawing and measuring (`NSString`, `NSAttributedString`), `NSTextContainer` and `NSLayoutManager` (TextKit 1),
`NSShadow`, `NSTextAttachment`, RTF reading and writing, then TextKit 2.
