# CoreGraphics and CoreText: parity with Apple's

The goal is that ours can replace Apple's with no visible difference. Nothing replaces Apple's yet.

## Status

* `CoreGraphics` (`src/`, C with CoreFoundation objects): about 220 of the 727 public functions, plus 33 of the
  `CGEvent` data model. Geometry, affine transforms, colour and colour spaces (no ICC), paths, 8-bit bitmap contexts,
  fill, stroke, clipping, images and resampling, dashes, linear and radial gradients, `CGFunction`, `CGDataConsumer`.
* Missing: PDF, shadings, layers, text drawing, displays, colour management, everything in `CGEvent` that needs the
  window server (post, taps, serialisation, HID state).
* The last full comparison with Apple's output (macOS 15 x86_64 runner): 23,933 of 25,091 lines equal (95.4 %), more
  after later fixes that have no runner output yet.
* `CoreText`: first implementation, see [CORETEXT.md](CORETEXT.md).

## Method

1. Inventory: `tools/inventory.py` on a macOS runner.
2. Implementation from observed behaviour. The MIT Onyx2D/Cocotron sources in `upstream/` were read, not used.
3. Differential test `test/slice_test.c` (workflow `cg-diff.yml`): against Apple's library, against ours, and against
   Apple's process with ours interposed (`__DATA,__interpose`; a call counter proves the override loaded).

The arm64 output of Apple differs from the Intel output (fused multiply-add), and glibc's `sin`/`cos` differ in the last
bit from Apple's, so only conclusions from plain arithmetic are safe on a local build.

## Measured facts

### Geometry and transforms

| question | what Apple does |
|---|---|
| `CGAffineTransformInvert` | multiplies by `1/det`, `det` with a fused multiply-add, translation `-(tx*a' + ty*c')`; returns the input when `det == 0` |
| `CGAffineTransformTranslate` | `t.tx + tx*a + ty*c` (fused), not a concat |
| `CGRectApplyAffineTransform` | box of the four corners, also for identity; an infinite rect stays infinite |
| `CGRectInset` | negative result gives `CGRectNull` |
| `CGRectIntersectsRect` | touching rects do not intersect, an empty rect inside another does |
| `CGRectContainsRect` | edges against the standardised first rect |
| `CGRectDivide` | a negative amount gives an empty slice |

### Paths

| question | what Apple does |
|---|---|
| add line without a current point | ignored; a second move replaces the first; after close a line needs no new move |
| ellipse, rounded rect | kappa 0.5522847498; ellipse starts at (maxX, midY), 4 curves |
| `CGPathAddArc` | quarter turns from the start angle, remainder last; counter-clockwise adds 2 pi when the sweep is negative, clockwise subtracts when positive; zero sweep adds the start point only; with a matrix and a tiny angle our result differs by 1e-12 (open) |
| bounding box of a lone rect or ellipse | the rect itself |
| `CGPathGetPathBoundingBox` of a cubic | derivative roots by the stable quadratic formula, value by Horner in the power basis |
| `CGPathIsRect` | an outline without close is never a rect |
| `CGPathAddArcToPoint` | radius 0 adds a line and a degenerate curve; negative radius mirrors; right angles exact |

### Pixels

| question | what Apple does |
|---|---|
| rectangle coverage | edges rounded to 1/256; coverage `floor(cx*cy/255)` with `cx = floor(255*overlap_x)`; alpha `round(A*cov)`, colour `floor(c*alpha)`; gray uses the exact area with rounding |
| polygon fill | exact area per pixel from vertices rounded to 1/256, alpha `floor(area*256)` capped at 255; a lone axis-aligned rect takes the rectangle route |
| row size | multiple of 32 bytes |
| source-over, 8 bits | `sa = round(A*255)`, `sc = round(c*A*255)`, `out = sc + (d*(255-sa)+127)/255`; NoneSkip formats store alpha in the skip byte |
| RGB to gray | luminance row of the D50 sRGB matrix (0.2225, 0.7169, 0.0606) in linear light |
| colour spaces | device spaces answer their `kCGColorSpaceDevice*` name; an unknown or device name gives NULL from `CreateWithName`; Generic RGB into a DeviceRGB bitmap is colour managed |
| clip with an empty path | the clip does not change |
| path clip | 8-bit coverage mask, nested clips multiply |
| `CGContextGetClipBoundingBox` | control-point box of the clip path, in user space |
| dashes | pieces cut along the flattened path; lines of 1 pixel or less show no cap |
| miter limit | default 10 |

### Images

| question | what Apple does |
|---|---|
| `CGImageCreate` | pixel size is exactly bpc x (components + one alpha or skip); alpha infos above 6 and alpha-only give NULL; 16 bpc only for one component; 5 bpc 16 bpp NoneSkipFirst accepted (info bit 0x10000); 1, 2, 4 bpc gray accepted; short rows and NULL colour space give NULL |
| `CGBitmapContextCreateImage` | a copy of the pixels |
| `CGContextDrawImage` | rect standardised first, so negative sizes do not mirror |
| resampling (all qualities but none) | two taps, position rounded to 1/8; the nearer pixel moves towards the farther by `|diff| >> n` (n = 4 3 2 1 for 1/8 to 1/2); edge pixel outside; vertical pass first from the bottom; 16.16 fixed point, truncated; reductions above 2x take the nearest pixel |
| quality none | nearest pixel (floor); medium reductions are box averages |
| default interpolation quality | 0 |
| draw into NoneSkip | skip byte 0xff at context alpha 1, copied when both have the same bitmap info |
| gray destination | luminance of the straight colour, premultiplied again |

### Gradients

* The axis is cut into `K` cells; the pixel gets the colour of its cell centre, `j = floor(t*K - 0.002)`, colour at
  `(j+0.5)/K`. Outside [0,1] with extend options the exact end colour.
* Linear: `K = 16*ceil((L+2)/16) - 2`, `L` = device length of the axis. Radial: the same with `L` = distance of the
  centres + `|r1 - r0|`.
* Dither: a fixed 16 x 16 matrix (a permutation of 1..256), `byte = floor(v*255 + (rank - 0.5)/256)`. Indexed by buffer
  row and device x; on a vertical axis the column is `popcount(x) + (x >= 8)`; for a plain circle (start point on the end
  centre) the column is `(x - ox + 1) >> 1`. The matrix starts at the top left of the painted region (context cut by
  clip, and by the half planes of the axis ends when not extended; the union of the circles for a radial gradient).
* Context alpha: dither with the gradient's alpha, then multiply all channels by the context alpha and round.

## Known differences

* Curve flattening is not Apple's: ellipse edges differ by up to 4 % coverage; some curve fills differ.
* Stroke outlines: Apple builds one polygon, ours overlaps pieces (miter tips, dash ends, closed dashed corners,
  overlapping strokes).
* Interpolated image colours differ by 1 in about 2 of 32 values; fractional picture edges by 1; sheared pictures; high
  quality reductions.
* Gradients: a few pixels on a cell boundary; `K` above length 4000; blend modes.
* Rounded rect element count, `ContainsPoint` on open paths, relative arcs.
* `CGDataProviderGetInfo` and `CGAffineTransformDecompose` are not implemented.
* The `CGEvent` field defaults and scroll fields are not compared with Apple's output yet.

## Round 6 (2026-12-29): SkyLight re-exports, 69 more functions

Status: 319 of 727 public functions (43.9 %).  Merged to `main` of the CoreGraphics repository; `cg-diff.yml` green on
macos-latest (arm64) and macos-15-intel: 25,676 and 25,703 of 28,337 lines equal (static); the event lines are most of
the difference.  On the macOS 26.7.2 VM without the events section: 25,343 of 26,658.  Nothing on pearOS uses the
library yet.

**CoreGraphics does not contain the display and event code.**  `dyld_info -exports` of Apple's library (macOS 26.7.2)
shows 190 of the 727 public functions as re-exports of SkyLight (`_CGMainDisplayID (_SLMainDisplayID from SkyLight)`;
SkyLight is linked "upward").  They are SkyLight's job (list: `docs/reexports.tsv` in the repository).  CoreGraphics' own
functions are 537; 277 of them exist here.

Measured in this round:

* `CGRectMakeWithDictionaryRepresentation` and the point and size forms read X, Y, Width, Height one by one and stop at
  the first missing key, leaving what was read.  A value that is not a number raises an exception.
* `CGColorGetConstantColor`: white, black and clear are in `kCGColorSpaceGenericGrayGamma2_2`.
* With anti-aliasing off, every pixel the shape touches is painted.
* `CGColorSpaceCreateWithName` returns the device spaces too (ours refused them before).
* A layer's context reports an identity CTM even when the parent context was scaled.
* Inside Apple's library these crash or hang, so the test does not ask them: `CGEventSourceCreate` /
  `CGEventSourceFlagsState` with an invalid state ID (deadlock in SkyLight), `CGDataConsumerCreate` with NULL callbacks,
  the last release of a consumer without `putBytes`.

Most imported functions still missing (89 programs and 528 frameworks of the Mac, `tools/imports-rank.py`), own code
only: `CGContextSetShadowWithColor`, `CGColorCreateCopyByMatchingToColorSpace` (needs colour management), the PDF
functions (`CGPDFDocument*`, `CGPDFPage*`, `CGPDFContext*`; candidate source: the PDF code of Onyx2D, MIT),
`CGContextDrawShading` / `CGShading*`, `CGContextReplacePathWithStrokedPath` / `CGPathCreateCopyByStrokingPath`,
ICC colour spaces, patterns.

## Round 8 (2026-12-29): PDF, patterns, colour spaces

458 of 727 functions.  macOS 26.7.2 x86_64: 31,857 of 34,262 lines equal; FreeBSD 14.5 builds and runs the portable
test.  arm64 not checked (runner queue).

Measured rules:

* **PDF reading.** Page boxes are returned as written; an invalid box array falls back to the parent; rotation is
  returned as written.  The drawing transform uses box intersected with the media box, never scales up, and for an
  empty box keeps the linear part with `tx`, `ty` NaN.  `CGContextDrawPDFPage` does not clip to the crop box.  A file
  without a trailer does not open.  Dictionaries count null and dangling entries.
* **Content scanner.** Only PDF operators are delivered (never `BX`, `EX`); unknown ones leave their operands; a known
  operator without a callback drops as many as it takes; a failed typed pop still consumes.
* **PDF writing.** The box keys are `MediaBox`, `CropBox`, ...; the other `kCGPDFContext*` keys spell their own names.
* **Patterns.** Cells live in the context's base space (the CTM does not move them), are not cut to their bounds, and a
  translucent pattern composites as one group.  Open: Apple resamples a single rendered cell for scaled tilings.
* **Colour spaces.** Property lists are a number for most named spaces (sRGB 15, Display P3 7, ...), a name for the
  generic and device ones, the ICC data for a space without a name.  Indexed colour components run 0..1 over the table.
  Lab components are not clamped to the range.  Profiles equal to a built-in space take its name.

## Round 7 (2026-12-29): shadows, shadings, stroked paths, colour matching

On the macOS 26.7.2 VM, all sections without events: 28,359 of 29,974 lines equal (static = interposed).

Measured rules:

* **Shadows.** Offset and blur are in base space (the CTM does not scale them); the offset is rounded to whole pixels.
  The blur is a separable Gaussian of radius `r = ceil(blur)` (none below 0.5), `sigma = r/2`, sampled, normalised and
  rounded once. Source alpha `sa = round(shadow alpha * object alpha * context alpha * 255)`, pixel
  `floor(coverage * sa / 255)`. `CGContextSetShadow` is black at alpha 1/3. `ClearRect` with a shadow clears by the
  blurred shape, ignoring the shadow colour. A transparency layer casts one shadow. `DrawPath` with fill and stroke
  casts two: the stroke's shadow falls over the fill. Gradients and images cast shadows.
* **Shadings** are sampled like gradients: the `CGFunction` is asked for 0, the `K` cell centres and 1
  (`K` as for gradients), mapped from [0,1] to its domain. A gradient not extended excludes `t = 1`.
* **Stroked outlines.** An open subpath is one contour (left side, end cap, other side backwards, start cap), a closed
  one is two; inner corners go straight from one offset edge to the next; miter = edge end, tip, next start; round join
  = one cubic; round cap = two quarter cubics; a zero-length subpath is a circle or a square turned 45 degrees. A simple
  curve's offset is the cubic with the same end directions through the offset of its middle.
* **Colour.** `DeviceRGB` behaves as sRGB, `DeviceGray` and `GenericGrayGamma2_2` use the sRGB curve on luminance,
  `GenericRGB`/`GenericGray` gamma 461/256, Adobe RGB 563/256, ITU 2020 gamma 2.4; PCS is D50 XYZ. A calibrated fill or
  stroke colour is matched to the destination.

Still different: blurred shadow corners by 1; gradient dithering inside a shadow pass by up to 2; curve outlines are cut
at other places than Apple's; matching differs in the 3rd decimal near zero, Lab destinations more (Apple uses tables);
CMYK (no profile).

Next: PDF (document model and page boxes first, then the content interpreter; candidate source Onyx2D, MIT), ICC colour
spaces (lcms2, MIT), patterns, curve flattening and stroke rasterisation as Apple's.

## Round 9 (2026-12-30): text

`CGFont`, the glyph drawing calls, text in PDF files.  Measured on macOS 26.7.2 (x86_64) with a TrueType font of our
own (`CoreGraphics/test/fonts/pcgtest.ttf`, no instructions) and the Mac's fonts:

* **Coverage** is linear exact area, no gamma.
* **Font smoothing** is the glyph outline swept by the rectangle [-dx, +dx] x [0, dy] (dy upwards, dy = 2 dx), grown in
  proportion to the em in device pixels and capped at dx 0.3, dy 0.6.  The amount depends on the fill colour only (its
  sRGB-encoded relative luminance L, 0..255): top edge in 1/255 px per px of em: L < 99.5: 2.97; < 164.5: 4.33;
  < 207.5: 5.45; < 240.5: 6.76; else 8.03.  It applies on transparent bitmaps too.  Off with
  `ShouldSmoothFonts(false)`, `AllowsFontSmoothing(false)` or anti-aliasing off.
* **Origins** are rounded down (up being the text's up) to 1/n pixel, per axis: n_x = min(5, ceil(100 / (3 em))),
  n_y = min(5, ceil(25 / (3 em))).  `ShouldSubpixelQuantizeFonts(false)` turns it off; `ShouldSubpixelPositionFonts`
  changes nothing by default.
* **Variation axes:** the `kCGFontVariationAxis*` keys are strings equal to their own names; the variation dictionaries
  use the axis display names.
* **PDF.** A PDF context keeps glyphs as text (Type0, Identity-H, a subset with the original glyph numbers, ToUnicode).
  Apple draws the file and PDFKit extracts the strings.  Pages drawn here from Apple's file: 86 % of the inked pixels
  within 8 levels of Apple's own drawing.

Also this round:

* **Patterns.** With constant-spacing tiling (or a step that is already whole) macOS snaps step and origin to whole
  pixels and scales the cell to the step; with no-distortion tiling and a fractional step, or a rotation, it draws each
  cell where it falls.
* **ICC tables.** `mft1`/`mft2` through `A2B1`/`B2A1`, multilinear; CMYK through the system's Generic CMYK profile.

Open: heights of Mac system fonts snap to whole pixels at many sizes up to 18 (Menlo 13: 9.48 to 9; 16: 11.66 to 12;
17: 12.39 to 13), always exact from 19; FreeType's TrueType interpreter does not give the same numbers (Menlo 17: 12,
Helvetica 13: 10), so it was not brought in.  Stroke and fill together lack Apple's missing bottom row.  `StemV` is 0.
Test `text`: 1,894 of 2,465 lines equal; the glyph shapes of the own font are equal or one level off.

## Round 10 (2027-01-01): headroom, tiling, tagged PDF and the other calls programs import

524 of 727 public functions.  Functions taken in the order of `tools/imports-rank.py` (programs first).

Measured on macOS 26.7.2 (x86_64), some read from Apple's code with Zword:

* **Content headroom.** A standard range space answers 1; the `*ContentHeadroom` creators refuse it (a colour takes 0
  or 1).  Extended range answers 0 (unknown) until set; PQ and HLG answer 1000/203.  A value is 0 or at least 1.
  Extended gray accepts a value and keeps answering 0 (its colours 1).  The EDR target of a context is set only on an
  extended, PQ or HLG context; values between 0 and 1 become 1, negative ones 0.
* **Tiled image.** The rectangle is one tile; on an upright context tiles start on a whole device pixel; a negative size
  is standardised.
* **Masking colours.** An image (not a mask); refused for images with alpha.
* **Transform components.** `rotation = atan2(b, a)`, `sx` from the larger of sine and cosine, `sy = d cos - c sin`;
  a negative `sy` turns both scales and takes pi from the rotation, but the shear is divided by the old `sy`.
* **Outline points** are inside, for `CGPathContainsPoint` and `CGContextPathContainsPoint`, with either fill rule.
* **PostScript converter.** macOS converts nothing: begin and end document callbacks, success, no output.
* **Tagged PDF.** Every tag writes `/P << /MCID n >> BDC` (numbered from 1); the tree is StructTreeRoot, an implicit
  `Document`, then the tags; leaves carry `/Pg`, `/K n`, `/Lang`, `/Alt`, `/ActualText`, `/T`.  `CGPDFTagTypeGetName`
  answers the name with its slash.
* Open: conic gradient values differ by 1 or 2 (Apple dithers and answers alpha 254).

## Round 11 (2027-01-01): PDF outline and metadata, colour conversion info

Measured on macOS 26.7.2, sections `pdfoutline` and `colorconversion` of the differential test.

| question | what Apple does |
|---|---|
| outline items | `/Title` plus `/Dest [page /XYZ null null null]`, `/Dest [page /FitR x0 y0 x1 y1]` with a rectangle, or a URI action; a page that does not exist becomes a `null` object; root `/Count` is minus the number of top items |
| outline item without a title or a destination | `CGPDFContextSetOutline` crashes (ours leaves the item out) |
| `CGPDFDocumentGetOutline` | `Children`, `Title`, `Destination` (a page number or a `CFURL`); an empty outline has an empty list; no `/Outlines` gives `NULL` |
| document metadata | the bytes as given, in a Flate stream `/Type /Metadata /Subtype /XML` named by the catalog |
| `CGColorConversionInfoCreate` | `NULL` for no source, the same space twice, a pattern or a device space; a missing destination still gives an object |
| `ConvertData` | RGB ends only (a gray or CMYK end returns false, a gray space in the middle of a list works); premultiplied colour is divided out and clamped to 0..1 first; skipped bytes are written as 0 |

Not done: `CGColorConversionInfoCreateForToneMapping`, `CGPDFContextSetIDTree`, `SetParentTree`,
`SetPageTagStructureTree`.

## Round 12 (2027-01-01): CGPath boolean operations and normalizing

Section `boolean` of the differential test, macOS 26.7.2.  Apple's CoreGraphics clips with ClipperLib 6.4.2 (Boost
licence) on an integer grid and rebuilds the curves itself; ours does the same (`upstream/clipper` unmodified,
`src/clipper` with the changes).

| question | what Apple does |
|---|---|
| grid | integers, scale 1063256064 / max(width, height), centred on the union of the control point boxes |
| curves | forward differences into segments; every point carries two (subpath, parameter) pairs |
| result | the parameter ranges of the source are found again and each curve piece is cut by blossoming; collinear lines are joined |
| ClipperLib | `PreserveCollinear`; the Z callback runs for every crossing; a dropped duplicate point hands its pairs on |
| arithmetic | arm64 fuses multiply-add, x86_64 does not |

Evidence (x86_64 addresses of the shared cache): `pathCreateCopyByClippingWithPath` 0x7ff8099aaeb8, `clip`
0x7ff8099aa8da, `clipper_transform_for_bounds` 0x7ff8099aa435, `clipper_paths_for_subpath_range` 0x7ff809b83e90,
`state_at_point` 0x7ff809b849b6, `recreate_path_from_clipper` 0x7ff809b84c42, `append_range_to_path` 0x7ff809b81eac,
`CGPathOutputFiltering add_line_to_point` 0x7ff809b81982, `ClipperLib::AddOutPt` 0x7ff80995b488.

Differences left: rounding noise near 1e-16 for paths built with `CGPathCreateWithRoundedRect` (listed in the known
differences).  Not done: the line operations (`CGPathCreateCopyOfLineBy...`), `CGPathCreateSeparateComponents`,
`CGPathCreateCopyByFlattening`.

Run on pearOS (dv26 image, 2027-01-01): the Mac's `test_ours` binary, all sections, gives the Mac's lines except
where the test needs files the image lacks: `/System/Library/ColorSync/Profiles` (`cs.icc*`, CMYK), the Mac's fonts
(`tx.*`), and a writable `/tmp` for the provider lines (full in that run).


## Round 13 (2027-01-01): path line operations, blend modes, calls without a header

Status: 543 of 727 public functions.  Measured on macOS 26.7.2 (x86_64), differential test.

| piece | state |
|---|---|
| `CGPathCreateCopyOfLineByIntersectingPath`, `...SubtractingPath`, `CopyByFlattening`, `CreateSeparateComponents` | section `pathlines` 9178 of 9182 lines equal; left: a curve that only touches the mask's edge (Apple emits one more tiny curve) |
| blend modes | before this round only Normal and Copy were drawn.  Now all 28 in bitmap contexts (fills, paths, pictures, transparency layers).  Section `blend`: 1076 of 1176 fully covered pixels equal |
| context calls without a public header | `Get/SetCompositeOperation`, `GetType`, `GetAlpha`, smoothing and antialiasing getters, line dash getters, `CGFloatIsValid`, `CGBitmapGetAlignedBytesPerRow`, `CGColorSpaceEqualToColorSpace` |

Measured blend rules (premultiplied bytes, `d255(v) = (v + 127) / 255`):

* Porter and Duff and plus lighter: one `d255(s*fa + d*fb)` per channel, not two rounded products.
* Separable modes: `floor((s*(255-da) + d*(255-sa) + X + 127) / 255)`, `X = sa*da*B`, limited to the result's alpha.
* Colour dodge and burn do not limit `B` to 0..1 before mixing; only the result's alpha limits the pixel.
* Soft light is `cb^2 + 2*cs*cb*(1-cb)` for every source, not the PDF formula.
* Composite operations number as `NSCompositingOperation`; `SetBlendMode` maps onto them.

Open in drawing: colour dodge and burn at their edges; hue, saturation, colour and luminosity by 1 or 2 steps; partly
covered pixels by 1 step in every mode (Normal too); shadows ignore the blend mode; gray contexts with an alpha byte
cannot be created.

Looked at and not changed: pattern tiling (69 of 80 equal) differs by the image resampler's rounding, not the tile
placement; CMYK differs by 1 step in the output stage of the profile conversion; conic gradients differ everywhere
(Apple paints alpha 254 with its own dither and smooths the seam) and need its rasteriser read first.

Still imported by programs and missing (public): `CGColorSpaceCreateWithPlatformColorSpace`,
`CGContextDrawImageApplyingToneMapping`, `CGPathCreateCopyByDashingPath`, `CGColorConversionInfoCreateForToneMapping`,
`CGConvertColorDataWithFormat`, `CGFontCreateWithPlatformFont`, `CGGradientGetContentHeadroom`,
`CGPDFContextSetIDTree`, `CGPDFContextSetParentTree`; about 60 without a header remain.  Not run on pearOS this round.

## Round 14 (2027-01-01): compositing, partly covered pixels, shadows with blend modes

Sections `blend` of the differential test (28 modes, RGBA, gray, gray with alpha; full, half, quarter and 0.75 x 0.75
coverage; shadows sharp and blurred), macOS 26.7.2.  All of it is integer arithmetic in Apple's code; ours does the
same (`src/CGBlend.c`, `blend_px`).

| question | what Apple does (x86_64) |
|---|---|
| rounding, RGB | Normal and Copy with coverage: `(A + (A>>8) + B + (B>>8) + 2) >> 8`; opaque black rounds with 1 and takes the coverage as its alpha term |
| rounding, other modes | the source is first scaled, `p - round(p * (255 - cov) / 255)`, then the integer mode function |
| rounding, gray and gray with alpha | every division rounds down |
| coverage | rectangles: 255ths; rectangle lists (`CGContextFillRects`) and `CGContextStrokeRect`: 256ths, as paths |
| gray with alpha, quirks | burn, exclusion, plus darker and plus lighter take the low byte of source x coverage; destination over on full pixels weighs the source by its own alpha and wraps around; hue, saturation and colour keep the backdrop gray, with an alpha not divided by 255 |
| shadows | the blurred alpha is the coverage of the shadow colour, composited with the object's blend mode; with a shadow set, shadow and object are drawn through the coverage routines even at full coverage |

Evidence (addresses of the shared cache): `CGSColorMaskCopyARGB8888` 0x7ff8097a81fe, `argb32_mark_constcolormask`
0x7ff80993b7b8, `argb32_mark_constmask` 0x7ff8097eb76b (jump table 0x7ff8097ec97c), `W8_mark_constmask`
0x7ff8097d6df5, `GRAYa8_mark_constmask` 0x7ff80980b299 (jump table 0x7ff80980cbb8), gray non-separable functions
0x7ff809989a1c to 0x7ff809989f78.

Result: on x86_64 every line of `blend` and of the sharp shadows matches.  Left: blurred shadows differ by one step in
places (Apple's blur arithmetic is not reproduced yet), one pixel of `clip.v2.m1`, and on arm64 Normal with partial
coverage rounds differently from x86_64 (ours follows x86_64).

Imports (same day): `CGPathCreateCopyByDashingPath`, `CGGradientGetContentHeadroom` (1 for a standard range space, 0
for an extended one) and `CGColorSpaceCreateWithPlatformColorSpace` (the ColorSync profile call with no options); 546
of 727.  Dashing, section `dashpaths`: lines match exactly (single precision, no close elements, every subpath starts
the pattern again, negative lengths by size, a dash of length zero is 2^-16 long and takes no room); cuts on curves
differ in the last digits because Apple's length approximation (`CG::dasher`) is not reproduced.  Still missing:
tone mapping (2), `CGConvertColorDataWithFormat`, `CGFontCreateWithPlatformFont`, the three PDF tag tree calls.

## Round 15 (2027-01-01): conic gradients, four more imports

Conic gradients (`CGContextDrawConicGradient`), macOS 26.7.2 x86_64.  Apple draws them as a conic shading
(`ripc_DrawShading`, `RGBA32_shade_conic_RGB`):

| step | what Apple does |
|---|---|
| table | the function is sampled into n steps of 16-bit premultiplied values (255 is 0xff00); n + 2 = the circle through the farthest corner of the painted pixels rounded up to 32, at least 288, at most 4096 (measured); the table stays with the gradient and a smaller drawing reuses it |
| angle | `atan2 / 2pi`; the lookup is one step ahead, linear with an 8-bit weight |
| seam | the last two steps blend from the last colour to the first |
| output | `((t0 * (255 - w) + t1 * w) >> 8) + d >> 8`, d from the 16 x 16 matrix of linear gradients, its origin at the corner of the painted region; so opaque colours come out with alpha 254 |

Result: the 9 x 9 pictures are equal; larger ones differ by one step in about 1 of 75 bytes (the table sizing and the
angle's last bits; the sizing code was not followed to its end).  CMYK and gray-with-alpha conic shaders were not read.

Imports (550 of 727): `CGConvertColorDataWithFormat` (all measured cases equal), `CGContextDrawImageApplyingToneMapping`
(standard range pictures: only the default method draws; HDR also the reference white method; Apple's own tone curves,
methods 3 and 5, are not implemented and answer false), `CGColorConversionInfoCreateForToneMapping` (an object only for
method 2, HDR to standard range, headroom above 1 to 1), `CGFontCreateWithPlatformFont` (NULL: there is no ATS).

Left as before: pattern and image tiling differ by the image resampler's rounding (one step), CMYK fills by one step of
the profile conversion, blurred shadows by one step, dash cuts on curves (`CG::dasher`), the PDF tag tree calls (they
need a real tagged document to observe; with a made-up dictionary Apple writes nothing).

pearOS (dv26): the differential test program of this round runs to its end and prints what it prints on the Mac except
the CMYK line; the text and colour space lines the Mac run also has were not produced there.

## Round 16 (2027-01-01): the framework, imports without a header, regions

`make framework` builds CoreGraphics.framework under Apple's install name (`DYLD_FRAMEWORK_PATH`).

* What is imported (macOS 26.7.2, all apps, programs of CoreServices, all frameworks): 2,027 names of CoreGraphics
  were not in our static library.  Of those programs import, 334 are re-exports of SkyLight (done by re-exporting:
  1,247 names, as Apple's does), about 117 are CoreGraphics' own (functions and constants), 60 are its Swift overlay.
* All imported names now exist (1,463 were stubs before the regions).  Constant strings have Apple's values (read
  on the Mac); stub functions answer 0 and are listed by `PCG_STUB_TRACE=1`.
* **CGRegion and CGSRegion** are written: the shape words are the ones of the Mac (`CGSGetRegionData`), rectangle
  rounding read from `_rect_to_bounds`, `CGRegionIsRect` takes a second argument for the rectangle, an offset empty
  region keeps its offset as its bounding box.  Differential section `region`: 2,147 lines equal.
* **NULL objects:** 132 getters answer as macOS (section `nulls`); before, ours crashed on most.
* `kCGSWindowDirtyRegion` is a variable SkyLight writes: data stubs must be writable.

Apps over the framework on the Mac VM (Apple's CoreText, CoreUI, AppKit from the cache), in the order found:
SkyLight's start (regions, fixed), CoreUI (`CGImageGetWidth(NULL)`, fixed), now: Calculator and Preview stop in the
menu bar layout (a NaN width) and TextEdit on an unrecognised selector.  The stubs they call, which are the next work:
`CGFontCreateWithParserFont`, `CGFontGetParserFont`, `CGFontCreateFontsWithURL`, `CGFontCreateWithPathAndName`,
`CGFontGetGlyphAdvancesForStyle`, `CGFontGetHMetrics` (Apple's CoreText hands CoreGraphics FontParser objects),
`CGColorSpaceGetIdentifier`, `CGColorTransformCreate`, `...ConvertComponentData`, `CGImageProviderCreate`,
`CGImageSetProperty`, `CGRegionForwardEnumeratorMake`, `...GetNextBounds`, `CGSBoundingShapeCreate`.

Our CoreText beside it does not load yet: UIFoundation's `NSATSGlyphStorage` is a subclass of a class of CoreText
that ours does not export, so libobjc stops.  CoreText needs the same import list and stubs.

Not tried on pearOS: the apps do not start on macOS yet.

CoreGraphics PR 9 merged, CI green on both architectures.  It also fixed the object base: the last classes read past
the tables of CF callbacks (a crash on arm64).

## Round 17 (2027-01-01): apps over both frameworks

Written from CoreGraphics and CoreText of macOS 26.7.2: `CGRegionForwardEnumeratorMake` / `GetNextBounds`,
`CGFontCreateWithParserFont`, `CGFontGetParserFont`, `CGFontGetHMetrics`, `CGFontGetGlyphAdvancesForStyle`,
`CGColorSpaceGetIdentifier`, `CGImageSet/GetProperty`, `CGSBoundingShapeCreate/Release`,
`CGAffineTransformIsRectilinear/IsSingular`, `CGRectApplyInverseAffineTransform`,
`CTFont(Descriptor)Get/SetClientObject`, `CTFontDescriptorCopyNameForSystemFontOfWeight`.
Differential sections `region` and `fontspi`: 3,702 of 3,704 lines equal.  The two others are unit advances of
hinted fonts (Helvetica, Times), which need a TrueType interpreter; listed in `tools/known-<arch>.txt`.

Facts found, needed by any replacement of a framework that lives in the shared cache:

* Apple's frameworks bind to exports through the cache's patch table, which `dyld_info -imports` does not show.  A
  missing export becomes the pointer `0xbad4007`.  Both frameworks now have every export of Apple's except Swift's
  (CoreGraphics +1,344, CoreText +292).  `DYLD_PRINT_BINDINGS=1` shows the patched slots.
* CoreText fonts and descriptors must be bridged (`_CFRuntimeBridgeClasses`) to UIFoundation's `NSCTFont` and
  `NSCTFontDescriptor`.  UIFoundation hangs its per-font object on the font with `CTFontSetClientObject`.

State of the three apps over both frameworks (Mac VM): none runs yet.

| app | stops at | what is missing |
|---|---|---|
| Calculator | SwiftUICore metadata (`0xbad4007`) | the Swift overlays of CoreGraphics (`Region`, `CGContext`, `CGPath` extensions) |
| TextEdit | Foundation `AttributeScope` (`0xbad4007`) | the Swift overlay of CoreText (`AttributeScopes.CoreTextAttributes`, `AdaptiveImageGlyph`) |
| Preview | AppKit trap in `-[NSViewBackingLayer display]` | `CGContextDelegateCreateFilter`, `CGContextGetDelegate` and the delegate callbacks |

Also still stubs that these apps call: `CGColorTransformCreate` / `ConvertComponentData`, `CGImageProviderCreate`
(CoreUI cannot make its deepmap2 pictures without it), `CGDisplayList*`, `CGRegionCreateByTransformingRegion`.
Not run on pearOS, because the apps do not run on the Mac yet.

## Round 18 (2027-01-02): the CoreGraphics Swift overlay

macOS 26 keeps the Swift overlay inside CoreGraphics.framework.  It is now in ours (`CoreGraphics/src/swift`): all 71
Swift names that programs of macOS 26.7.2 import (none before); about 330 of Apple's 966 Swift exports are still
missing (PDF object types, tone mapping, adaptive bitmap contexts, rendering buffer providers, property descriptors).
The same programs run with Apple's library and ours (`tools/swift-diff.sh`, in CI on the macOS 26 SDK).

Facts measured on macOS 26.7.2:

* `CoreGraphics.Region` is not a `CGRegion`: rectangles with `CGFloat` sides in bands.  Its data form is x0, x1, y0,
  y1 of each rectangle as doubles; coded it is a list of `{x: Range, y: Range}`; the index is (spanIndex,
  segmentIndex); `init(filling:rule:)` leaves out every polygon or subpath that is not made of horizontal and vertical
  edges; contours repeat their first point and come by (bottom y, x); `ContourOptions` are includeCornerIntersections
  = 1 and excludeHoles = 2.
* Nearly-equal functions: tolerance relative to the larger magnitude, absolute below 1; rectangles are standardized.
* `CGRectEqualToRect` standardizes both; `CGPathContainsPoint` applies the matrix to the point (ours inverted it);
  `CGPathAddArcToPoint` cuts the arc into quarter turns with the remainder last, as `CGPathAddArc`.

Still between our framework and Apple's place: `CGImageProvider`, `CGContextDelegate`, the CoreText Swift overlay
(CoreText repository), and the C names that are stubs (about 2,200 functions, 53 of them imported by programs
directly).  The apps of round 17 were not run again in this round.
