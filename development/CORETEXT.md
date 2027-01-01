# CoreText of our own

Repository [CoreText](https://github.com/pearOS-bsd/CoreText) (first implementation 2026-12-29).  Not used by the image:
pearOS still runs Apple's CoreText from the Mac cache disk.

## What programs import

`CoreText/tools/imports-rank.py` on macOS 26.7.2: 486 CoreText symbols are imported by 28 applications and 118
frameworks.  Most imported: `CTLineCreateWithAttributedString`, `CTLineDraw`, `CTFontCreateUIFontForLanguage`,
`kCTFontAttributeName`, `kCTForegroundColorAttributeName`, `CTFontCreateWithFontDescriptor`, `CTFontGetDescent`,
`CTLineGetTypographicBounds`.  Ours exports 384 of the 486: 418 of the 427 imports of the applications, 1712 of the
1827 imports of the frameworks.

## Built on

HarfBuzz 15.2.0 (MIT, unmodified in `upstream/harfbuzz`) for shaping, metrics, names and outlines; `libicucore` for
bidi and line breaking; only the public CoreGraphics API for drawing.  Glyphs go through `CGContextShowGlyphsAtPositions`
with a CGFont made from the font's tables, so on Apple's CoreGraphics text has Apple's smoothing and weight; where no
CGFont can be made the outlines are filled.  Colour glyphs (sbix, CBDT, COLR) are painted through HarfBuzz's paint
interface.  Ours CoreGraphics draws no glyphs yet: it needs `CGContextShowGlyphsAtPositions` first.

## Comparison with Apple's

`test/ct_test.c` is built against both libraries and reads the same font files; CI `coretext-diff` (arm64 and x86_64
runners): font 364/380 lines, line 1411/1423, rtl 400/456, frame 134/134, system 361/364, extra 143/144, asking
132/132, objects 15/15, justify 176/176, glyphinfo 68/68.  The pearOS live system was not run again for these counts
(the last run there, dv26, gave the counts of the round before, except extra: that image has no `AppleColorEmoji`).

Behaviour of Apple's measured and reproduced:

| question | what Apple does |
|---|---|
| advance of a glyph in a run | the distance to the next glyph's position (kerning and mark offsets included) |
| caret offset in a kerned pair | half way between the end of the previous glyph's own advance and this glyph |
| tab, newline | the space glyph; a newline has no advance |
| truncated line | cut out of the original line's glyphs, no reshaping; the token's glyphs carry the first removed index and the removed range; white space next to the token is dropped; middle truncation gives each side half of the room |
| frame line height | ascent, descent and leading each rounded to whole points |
| line ending inside a word | keeps the paragraph's shaping (kerning with the letter after the break) |
| framesetter and break modes | truncating modes cut each paragraph with an ellipsis; clipping keeps the whole paragraph in one line; character wrapping does not let white space hang |
| justification | spaces first take half an em each (a space before another space: a whole em), beyond that letters open too, up to 37/128 em; shrinking uses 11/256 em per space and at most 11/128 em per letter; only the text after the last tab moves |
| variable font advances | `HVAR` deltas are not rounded to font units |
| end and middle truncation | the room includes the width of the trailing white space |
| empty line | a position asks back `kCFNotFound`, image bounds are zero |
| `NSGlyphInfo` in layout | used only when the whole attributed segment equals its base string |
| text styles | 24 styles with their own size, weight and line height, the same for every content size category on macOS |
| outsets of a line | the same figures for every font not listed by name, chosen by weight |
| Apple Color Emoji | pictures 1.25 times the size below 17 points, half plus 12 up to 24, and lower than the baseline; advances in whole points below 26 |
| run status | a private bit (16) when OpenType positioning moved a glyph off the pen |
| right-to-left carets | half of a kern on each side, measured from the pen, not from the glyph |
| variable font loaded from a URL | listed as its named instances, in `fvar` order |
| truncation that asks for its token | asks for the range a cut with no token removes (the whole line if nothing would stay), and once more if the token makes it remove another range; the block and the C callback return a `CTRunRef` with +1 |
| the same with no callback | an ellipsis in the font at the cut |
| glyph info made from a glyph | no glyph name, collection and CID 0 |
| collection attributes | only what `CTFontCollectionSetAttributes` set, not the options of the constructor |
| name id 2 in another language | translated from a table of CoreText's own (not done in ours) |

## Missing

Kashida justification (Arabic); glyph boxes of moved variable glyphs (half a font unit); vertical text,
ruby, glyph info by name or character collection, font download and `fontd`; 102 imported symbols (glyph storage and typesetter internals that AppKit
uses, line decorations, attribute overrides, localised sample strings and supported languages, QuickDraw and platform
fonts, Urdu sequences); Apple's fallback preference lists (ours is a short list by script); line heights of Apple's
own fonts listed by name.

![Apple's CoreText (left) and ours (right) on macOS, the same fonts](img/coretext-apple-vs-ours.png)

![Colour emoji: Apple (left) and ours (right)](img/coretext-emoji.png)

## Round 4 (2027-01-01): varied glyph boxes, cut lines

| question | what macOS 26.7.2 does |
|---|---|
| bounding box of a glyph in a varied font | from the varied, unrounded points: a simple glyph is widened to whole font units, a composite one is rounded to the nearest |
| truncating an empty line | `NULL` |
| right-to-left kern at a cut | stays with the kept glyph: it moves and its run narrows, its advance does not change |
| status of the truncation token | right-to-left as the run it stands by; never for a middle cut |

Differential counts: font 380/380, line 1415/1423, rtl 425/456.  Carets work on clusters: an index at a combining mark
reads as the next character (0 when none follows, measured), right-to-left runs mirror the edges, and a position picks
the cluster under it.  Open: Arabic kashida justification (Apple inserts tatweel glyphs), the string range of some cut
lines, Hebrew bounds by 0.08 point, `fontd`.  The last change was not run on pearOS.


