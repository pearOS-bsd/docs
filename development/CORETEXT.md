# CoreText of our own

Repository [CoreText](https://github.com/pearOS-bsd/CoreText) (first implementation 2026-12-29).  Not used by the image:
pearOS still runs Apple's CoreText from the Mac cache disk.

## What programs import

`CoreText/tools/imports-rank.py` on macOS 26.7.2: 486 CoreText symbols are imported by 28 applications and 118
frameworks.  Most imported: `CTLineCreateWithAttributedString`, `CTLineDraw`, `CTFontCreateUIFontForLanguage`,
`kCTFontAttributeName`, `kCTForegroundColorAttributeName`, `CTFontCreateWithFontDescriptor`, `CTFontGetDescent`,
`CTLineGetTypographicBounds`.  Ours exports 299 of the 486: 374 of the 427 imports of the applications, 1574 of the
1827 imports of the frameworks.

## Built on

HarfBuzz 15.2.0 (MIT, unmodified in `upstream/harfbuzz`) for shaping, metrics, names and outlines; `libicucore` for
bidi and line breaking; only the public CoreGraphics API for drawing (outlines filled as paths), so it works over
Apple's CoreGraphics and can work over ours.

## Comparison with Apple's

`test/ct_test.c` is built against both libraries and reads the same font files; CI `coretext-diff` (arm64 and x86_64
runners, the same counts on both): font 363/380 lines, line 1173/1425, rtl 297/456, frame 134/134, system 344/364.
The same binaries on the pearOS live system (dv26, Mac cache disk, Apple's CoreText beside ours) give the same
counts, and our rendering there is byte for byte the one on macOS.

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
| justification | spaces take the extra width (in a row of spaces 2:1); without spaces the letters do |
| variable font loaded from a URL | listed as its named instances, in `fvar` order |

## Missing

Kashida justification (Arabic), the exact letter-spacing rule of very stretched justified lines, colour glyphs (emoji
are not drawn), vertical text, ruby, glyph info, font download and `fontd`, private functions the system imports
(language-aware outsets, exuberated line height), Apple's fallback preference lists (ours is a short list by script),
Apple's font smoothing (same glyphs and positions, thinner strokes on screen).

![Apple's CoreText (left) and ours (right) on macOS, the same fonts](img/coretext-apple-vs-ours.png)
