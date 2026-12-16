# CoreGraphics and CoreText: parity with Apple's (2026-12-15)

Goal of the owner: ours must be able to take the place of Apple's CoreGraphics and CoreText on the Mac VM without anybody noticing.  This page records the first measured slice.  Code: `pearOS-bsd/CoreGraphics` branch `feature/cg-slice-geometry-bitmap` (not merged), `pearOS-bsd/CoreText` branch `feature/ct-notes` (inventory only).

## Method
1. **Inventory** (`CoreGraphics/tools/inventory.py`, runs on a macOS runner): 727 public functions in the SDK's CoreGraphics headers (CGContext 127, CGPath 46, CGColorSpace 40, CGImage 38, CGEvent 40, CGPDF* about 100, CGDirectDisplay 54 ...).  Our programs call 69 distinct CG symbols (`NO-MAC-INVENTORY.md`); counted in the sources, the most used are `CGRectMake` 523, `CGPointMake` 167, `CGContextSetRGBFillColor` 66, `CGContextFillRect` 57, `CGColorCreateGenericRGB` 53, `CGColorSpaceCreateDeviceRGB` 48, `CGBitmapContextCreate` 41, `CGContextAddLineToPoint` 38, `CGContextStrokePath` 37, `CGContextFillPath` 30.  CoreText: 31 distinct functions, 74 call sites (`CoreText/tools/usage.txt`).
2. **Implementation**: written from the observed behaviour (the Onyx2D/Cocotron sources in `CoreGraphics/upstream` are MIT, were read, not used: they speak `O2*` Objective-C, our slice is C with CoreFoundation objects).
3. **Differential test** (`CoreGraphics/test/slice_test.c`, workflow `cg-diff.yml`): same program against Apple's CoreGraphics, against ours, and against Apple's process with ours interposed (`DYLD_INSERT_LIBRARIES`, `__DATA,__interpose`); a call counter found with `dlsym` proves the override loaded.
4. **Taking the place**: only the interposer, on a macOS runner.  The Mac VM was not used (lock held by another run, 5 GB free).

## Result
134 of 727 functions (18.4 %): CGGeometry 24 of 30, CGAffineTransform 14 of 16, CGColor 13 of 22, CGColorSpace 10 of 40 (no ICC), CGPath 26 of 46, CGBitmapContext 7 of 13, CGContext 40 of 127.  Test output 6,695 lines: 6,187 identical (92.4 %), 6,350 within 1e-12.  The FreeBSD VM (x86_64) gives the same pixels as the Mac runner.  Missing: images, PDF, gradients, shadings, layers, text, dashes, clipping to paths, displays, events, colour management.  Strokes are approximate (116 of 160 test rows equal).  CoreText: nothing implemented; waiting for the owner's font decision (Apple's fonts may not be shipped, a free font changes the metrics).

## Round 2 (2026-12-16): images, resampling, dashes
Code: `CoreGraphics` branch `feature/cg-slice-geometry-bitmap` (`src/CGImage.c`, image part of `src/CGBitmapContext.c`); tests: sections `images` and `dashes` of `test/slice_test.c` (about 2,400 more lines of output, 9,107 lines in all).

New functions (about 45): `CGDataProvider` (CreateWithData, CreateWithCFData, CopyData, Retain, Release, GetTypeID), `CGImage` (Create, getters, ImageInRect, Retain/Release/GetTypeID), `CGBitmapContextCreateImage`, `CGBitmapContextGet{ColorSpace,BitmapInfo,AlphaInfo}`, `CGContextDrawImage`, `CGContextSet/GetInterpolationQuality`, `CGContextSetLineDash`.  Together with round 1 that is about 180 of 727 public functions named, of which the image drawing, resampling at quality "none/default/low" and dashes are fitted, the rest simple.  CoreText: nothing new (blocked by the font decision, see the CoreText README).

### More facts measured on Apple's (for APPLE-DECISIONS.md)
| question | what Apple does | evidence |
|---|---|---|
| `CGImageCreate` validity | pixel size must be exactly bpc x (components + one alpha or skip component); alpha infos above 6 (and "alpha only") give NULL; 16 bits per component only for one component (16-bit RGB gives NULL); 5 bpc with 16 bpp and NoneSkipFirst is accepted and reports the pixel-format bit 0x10000 in `CGImageGetBitmapInfo`; 1, 2, 4 bpc gray accepted; bytes per row below the row size give NULL; no NULL colour space | imgbad0-35 (36 of 36 equal) |
| `CGImageGetDecode`, intent, interpolate | decode array returned as given, NULL otherwise; interpolation flag and intent returned as given | img.dec |
| `CGBitmapContextCreateImage` | a copy of the pixels (later drawing in the context does not change the image); bitmap info, colour space, alpha info as the context's | ctximg* |
| `CGContextDrawImage` rect | the rect is standardised first (negative width or height does not mirror) | dfliph |
| resampling, every quality except "none" | two taps, the position between two source pixel centres rounded to 1/8; the nearer pixel moves towards the farther one by `|difference| >> n`, n = 4 3 2 1 for 1/8 1/4 3/8 1/2 away; sample outside the picture = edge pixel; vertical pass first, measured from the bottom of the picture; position stepped in 16.16 fixed point, truncated (a tie at 2.5x falls below the middle); reductions above 2x take the nearest pixel (floor) | kern.imp, kern.step, kern2 (4800 of 4800 values) |
| quality "none" | nearest pixel (floor of the position) | kern.*.q1 |
| quality medium (4) | reductions are exact box averages, high (3) is a slightly wider kernel (not implemented) | kern.imp.w10 q3/q4 |
| default interpolation quality | `CGContextGetInterpolationQuality` answers 0 (default), set values read back, restored by `RestoreGState` | iq.* |
| draw into an opaque-format (NoneSkip) context | skip byte becomes 0xff when the context alpha is 1, except when picture and context have the same bitmap info: then the skip byte is copied; with alpha < 1 it is the composited alpha | draw.d1to1.*.d2-d4, ctximg2 |
| gray destination | luminance of the straight colour, premultiplied again | graydest |
| dashes | pieces cut along the flattened path; lines 1 pixel wide or thinner show no cap whatever the cap style | dash.* |

### Result of the round (macos-latest, last run)
macos-latest: 8,419 of 9,107 lines identical (92.4 %), 8,592 (94.3 %) within 1e-12; static and interposed equal; 172 of 727 functions named (23.7 %).  Details in `CoreGraphics/README.md`.

### Open
* Colour interpolation: for pixel values that are not 0 or 255 about 2 of 32 values differ by 1 (Apple keeps more bits than 8; the 8-bit shift model is exact for impulses, a rounded model is better for colours; neither fits both).  Fitting needs a probe with two arbitrary values per tap.
* Partial coverage at picture edges (fractional rect) differs by 1 in some channels; sheared and rotated pictures: edge rule unknown.
* High and medium quality reductions, reductions above 2x at high quality (Apple answers nothing at 4x).
* Closed paths with dashes: the corner pixels differ (same reason as strokes: Apple builds one outline, ours overlaps pieces); dashes with caps on lines wider than 1 pixel differ at the ends.
* `CGDataProviderGetInfo` is not implemented: Apple's answer is a pointer that is neither the user info nor NULL.
* CoreText: waits for the font decision.

## Round 3 (2026-12-16): path clipping, path state, gradients (started)
Code: `CoreGraphics` branch `feature/cg-slice-geometry-bitmap` (`src/CGBitmapContext.c`, new `src/CGGradient.c`); tests: sections `clips`, `gradients`, `gradprobe`, `ditherprobe` of `test/slice_test.c`.

New functions (about 17): `CGContextClip`, `CGContextEOClip`, `CGContextClipToRects`, `CGContextGetClipBoundingBox`, `CGContextIsPathEmpty`, `CGContextGetPathCurrentPoint`, `CGContextGetPathBoundingBox`, `CGContextCopyPath`, `CGContextDrawPath`, `CGContextFillRects`, `CGContextStrokeRectWithWidth`, `CGContextSetStrokeColorWithColor`, `CGGradientCreateWithColorComponents`, `CGGradientRetain/Release/GetTypeID`, `CGContextDrawLinearGradient` (first model, not fitted). A rotated `CGContextClipToRect` now works too (it was ignored before).

| question | what Apple does | evidence |
|---|---|---|
| clip with an empty path | the clip does not change (not "clip everything") | clip.v7 |
| path clip mask | 8-bit coverage per pixel; the fill is scaled by it; nested clips multiply; save/restore keeps them | clip.v*, clipgray |
| `CGContextGetClipBoundingBox` | the control-point box of the clipping path (a curve's box includes its control points), intersected with the previous box and the context; `CGRectNull` when empty; in user space of the current CTM | clip.v8/v10/v11, cliprect.bbox* |
| path queries | IsPathEmpty, current point, bounding box (control-point box) and CopyPath are in user space; no path gives CGRectNull / (0,0) / an empty path | pathq.* all equal |
| `ClipToRects` | union of the rectangles | cliprects |
| gradient pixels (value) | dithered with a fixed 16 x 16 threshold matrix (a permutation of 1..256, the same for all channels, indexed by device pixel x and buffer row y, both mod 16): byte = floor(value x 255 + (rank - 0.5) / 256). Read off 256 fractional steps of a constant colour; reproduced 4096 of 4096 rows of the probe, and slow ramps (one byte level over 256 pixels) 4093 of 4096 pixels with t = (x + 0.5) / length | dq.j*, gs.slow256 |
| gradient pixels (full-range ramp) | EXPLAINED in round 4: see the table in "Round 4" below; the "position jitter" was a lookup table of cells. |

Results (macos-15-intel, x86_64, run 49821926376, static = interposed): 14,386 of 15,411 output lines identical (93.3 %), 14,550 within 1e-12.  Clip pixel rows 235 of 240 (the rest are curve edges), clip bounding boxes 22 of 24 (the rest differ by one ulp), path state queries all equal, constant-colour gradients (dither matrix) all equal, `DrawPath` 31 of 50 rows (ellipse edges and overlapping strokes), linear gradients 93 of 360 rows (full-range ramps unexplained), arm64 run queued (the macOS runner queue was 10 to 25 minutes, several jobs were never acquired; the workflow now also runs on `macos-15-intel`, which took 30 to 50 seconds when it ran).
The probes `ditherprobe` (16 x 32 pixels, 32 fractional steps, three channels) are there to read the 16 x 16 threshold matrix off Apple's output.

### Open (round 3)
* Gradient: full-range ramps are off by up to one level (see the table); radial gradients, shading, `CGContextDrawShading` are missing; alpha stops and gray destinations are not fitted (probes `gp.palpha`, `gp.p256g` are in the output).
* Curves: ellipse edges differ by up to 4 % coverage (flattening is not Apple's; uniform splits of 2 to 12 per quarter do not fit better than tolerance 0.06).
* Overlapping strokes (a rectangle and an ellipse stroked in one path): Apple's overlap is partly transparent where ours is full.

## Round 4 (2026-12-16): gradient lookup table (explains the full-range ramps)
Code: `CoreGraphics` branch `feature/cg-slice-geometry-bitmap`, `CGContextDrawLinearGradient` in `src/CGBitmapContext.c`; tests: sections `gradprobe4` (ramps of 14 widths and geometries), `gradprobe5` (25 gradient lengths 3 to 4000), `ditherprobe3` (vertical, reversed and diagonal constant colour).

Method: with a horizontal ramp every column has one value for all 16 rows, and the 16 x 16 dither matrix (round 3) turns the 16 rows into an interval for that value (width 0.01 to 0.2 levels). No interval was ever empty, which confirms the matrix. The intervals were then fitted against models of the position mapping; the first model (exact position, +-0.4 pixel "jitter") was wrong.

| question | what Apple does | evidence |
|---|---|---|
| gradient colour per pixel | not the exact colour at t: the axis is cut into K equal cells and the pixel gets the colour at the centre of its cell, `j = floor(t*K - 0.002)`, colour at `(j+0.5)/K`; K = `16*ceil((L+2)/16) - 2`, L = device-space length of start to end (CTM applied; scale 2 and length 32 gives the K of length 64) | g4.w32..w512 (cost 0 for 12 of 14), g5.L3..L4000 (22 of 25 exact), gp.p64/p256/p256o |
| outside the axis (extend options) | the exact end colour, not the end cell | g4.w64o, w64r |
| `p256o` (start 0.5, end 255.5) | same K rule with L = 255 gives K = 270, as measured | gp.p256o |
| mid-colour, alpha, gray destination | `palpha`, `p256g`, `phalf`, `pq`, `m64`, `m256` all equal once the table is used | gp.*, g4.m* |
| dither rank 256 | the matrix holds 256 once; it was stored in an `unsigned char` (0) in round 3: fixed | g4.w32.row9 |

More facts from the same data (`ditherprobe3`, `grad.*`):

| question | what Apple does | evidence |
|---|---|---|
| dither on a vertical axis (device dx = 0) | reads another column of the matrix: column index = popcount(x) + (x >= 8) for x = 0..15 (only the first six columns are used); the row index is the buffer row | dr.v.* (256 of 256 pixels), g4.w64v, gs.slow256v all equal |
| dither on reversed and diagonal axes | the ordinary matrix [row][column] | dr.r.*, dr.d.* (253 of 253 pixels read) |
| origin of the dither matrix | the top left corner (floor) of the painted region: the context rectangle, cut by the clip box and, when the start or end is not extended, by the half planes at the ends of the axis. A diagonal axis (4,1)-(12,5) without extension starts the matrix one pixel to the left (column index x - 1) | grad.g0..g3.l3.o0 (24 of 24 rows) |
| context alpha | the gradient pixel is dithered with the gradient's own alpha, then every channel and the alpha are multiplied by the context alpha and rounded: alpha 0.5 gives 128 everywhere, not 127/128 | grad.clipctm (6 of 6 rows) |
| axis of a diagonal gradient | cell index is floor of the projection times K as for a horizontal one | grad.g*.l3 |

Result (x86_64 runner macos-15-intel output of run 49834486374 against ours run locally, static): 21,162 of 22,243 output lines identical (95.1 %).  All gradient probes are equal (`grad.*` 367 of 367, `dr.*`, `dq.*`, `dp.*`, `gs.*`, `g5.*` 100 %) except `g4.w512` (6 of 16 rows) and `gp.p1000` (2 rows): one pixel each where u = t*K sits within 0.002 of a cell boundary and Apple's float arithmetic goes the other way (tried float32 products and incremental accumulation: no better).  Before round 4: linear gradients 93 of 360 rows.  The arm64 Apple output differs from the Intel Apple output in 265 of these lines (fused multiply-add), ours equals the arm64 output in the same number as the Intel one.

Open in this round: radial gradients and shading; `K` beyond length 4000 (22 of 25 lengths fitted exactly, the rest only constrained by a 64 pixel window); whether the dither origin follows a clip other than a rectangle; reversed vertical axis; gradient with `CGContextSetBlendMode`.

## Round 5 (2026-12-16 evening): radial gradient fitted, more paths and contexts, CoreText data objects
Code: `CoreGraphics` branch `feature/cg-slice-geometry-bitmap` (`src/CGBitmapContext.c`, `src/CGPath.c`; test sections `gradprobe7`, `paths2`, `ctx2`), `CoreText` branch `feature/ct-notes` (`src/CTParagraphStyle.c`, `test/ct_test.c`, workflow `ct-diff.yml`).

### Radial gradients (probe `gradprobe6`, Apple output of run 49844746188, macos-15-intel)
Fitted with a small Python model on the 12 probe shapes (768 pixel rows); ours now equals Apple's in 756 of 768 rows (the other 12 rows: 4 each in `off`, `off0`, `big`, one or two pixels where a cell boundary is within float noise, as for linear gradients).

| question | what Apple does | evidence |
|---|---|---|
| colour per pixel | same lookup table as the linear gradient: s of the circle through the pixel centre, `j = floor(s*K - 0.002)`, colour at `(j+0.5)/K`; the exact end colours outside [0,1] (extend options) | g6.* : 0 of 2472 pixels with a wrong cell in `conc` |
| table size K | `K = 16*ceil((L+2)/16) - 2` with `L` = distance of the centres + the larger radius, in device pixels (scale 2 doubles L). Seen: L 6 -> 14, 28 -> 30, 36 -> 46, 200 -> 206. The alternatives "radius difference" and "end radius" fit the same 12 shapes except `off` (K 46): only `distance + max(r0, r1)` fits all | g6.off (4092 of 4096 pixels at K 46), g6.big |
| dither matrix | the same 16 x 16 matrix as linear gradients, row = buffer row; column = pixel x, EXCEPT when the start is a point on the end centre (a plain circle): then the column is `(x - ox + 1) >> 1` (read off the 16 x 32 period of the data, 100 % consistent) | g6.conc, big, sm, sc (all pixels) |
| dither origin | the top left of the painted region: the whole context when an extend option is set, else the box of the union of both circles (floor) | conc0 (4,4), ring0 (8,8), off0 (20,12): all pixels |

Still open for radial: the two uncertainties are probed in `gradprobe7` (21 shapes: radii with the larger one first and last, one extend option only, cones with a start radius, a scaled CTM, far apart centres); results in the next round.

### Paths and contexts added (first model, not yet compared: CI queue)
`CGPathAddRects`, `CGPathAddRelativeArc`, `CGPathAddArcToPoint`, `CGPathCreateCopyByTransformingPath`, `CGPathCreateMutableCopyByTransformingPath`, `CGPathIsRect`, `CGPathContainsPoint`; `CGContextAddLines/AddRects/AddArcToPoint`, `Convert{Point,Size,Rect}To{Device,User}Space`, `GetUserSpaceToDeviceSpaceTransform`, `SetFillColor/SetStrokeColor` (components), `SetFill/StrokeColorSpace`, `Flush`, `Synchronize`, text matrix, text position, text drawing mode, character spacing, font size (state only: no text is drawn). The model for `ArcToPoint` is the textbook tangent arc; `IsRect` and `ContainsPoint` are guessed from the headers; every one of them is a group in the test output (`q.*`, `x2.*`) to be compared with Apple's before it is believed.

### CoreText: the first two classes
`CTParagraphStyle` (Create, CreateCopy, GetValueForSpecifier, GetTypeID) and `CTTextTab` (Create, GetAlignment, GetLocation, GetOptions, GetTypeID) as real CF objects. They need no font files, so the font decision does not block them. Defaults are guesses (alignment natural, writing direction natural, rest 0) until the first run of `ct-diff.yml` against Apple's shows the real ones.

## Facts found by measuring Apple's (for APPLE-DECISIONS.md)
| question | what Apple does | evidence |
|---|---|---|
| `CGAffineTransformInvert` | multiplies by `1/det` (not divides), `det` with a fused multiply-add, translation as `-(tx*a' + ty*c')`; returns the input when `det == 0`; a 1e-160 scale gives inf/nan | outputs of the test, x7/x8/x5 |
| `CGAffineTransformTranslate` | direct formula `t.tx + tx*a + ty*c` (fused), not a concat | x5 |
| `CGRectApplyAffineTransform` | always the box of the four corners (also for identity: negative sizes standardised, 1e-300 widths vanish); infinite rect stays infinite | x0.r3, x0.r8, x#.inf |
| `CGRectInset` | negative result width/height gives `CGRectNull` | r#.inset.big |
| `CGRectIntersectsRect` | touching rects do not intersect, an empty rect inside another does | r0.r2 |
| `CGRectContainsRect` | edge comparison against the standardised first rect | r3.r3 |
| `CGRectDivide` | a negative amount gives an empty slice | divneg |
| rectangle coverage | edges rounded to 1/256 pixel; pixel coverage = floor(cx*cy/255) with cx = floor(255*overlap_x), cy likewise; partial coverage: alpha = round(A*cov8), colour = floor(c*alpha); gray uses the exact area with rounding | frac, covx, covy, covxy (all equal) |
| polygon fill | exact area accumulated per pixel from vertices rounded to 1/256, alpha = floor(area*256) capped at 255 (half covered = 128); a lone axis-aligned rectangle path takes the rectangle route | pf0, pf1, pf7, pf9 |
| bitmap row size | multiple of 32 bytes (gray 4 pixels = 32) | bpr.* |
| 8-bit source-over | `sa = round(A*255)`, `sc = round(float(c)*float(A)*255)`, `out = sc + (d*(255-sa)+127)/255`; `NoneSkip` formats store the alpha in the skip byte like premultiplied ones | sweep (572/572) |
| DeviceRGB to DeviceGray | luminance row of the D50 sRGB matrix (0.2225, 0.7169, 0.0606) in linear light, sRGB curve both ways | grayconv (12/12) |
| `CGPathAddLineToPoint` etc. without a current point | ignored; a second `MoveTo` replaces the first; after `Close` a line is added without a new move | p.linefirst, p.movemove, p.afterclose |
| ellipse and rounded rect constants | kappa = 0.5522847498 (not the exact 0.5522847498307935); ellipse starts at (maxX, midY), 4 curves, anticlockwise in user space; centre = origin + size/2, edges = centre -/+ radius | p.ellipse |
| arcs | at most 90 degree pieces; quarter turns use kappa 0.5522847498 and exact unit vectors; counter-clockwise adds 2 pi when the sweep is negative, clockwise subtracts 2 pi when positive; a sweep of two turns gives eight curves; zero sweep adds only the start point; a clockwise full turn is a circle on an empty path and nothing after a current point | p.arc, p.arcm |
| bounding box of a lone rect/ellipse | the rect itself, not min/max of the points | p.rect9 |
| `CGColorSpaceGetName` | device spaces answer `kCGColorSpaceDeviceRGB` ...; `CGColorSpaceCreateWithName` of an unknown name or a device name gives NULL | cs.named |
| Generic RGB colour into a DeviceRGB bitmap | colour-managed (red becomes ff2600, grey 0.5 becomes 92) | genfill |
| `CFRuntimeClass` | CF keeps the pointer to the class record: it must stay alive (found by a crash) | |

## Open
* Stroke outline as one polygon like Apple's (ours overlaps pieces and over-counts coverage at sharp joins), thin and diagonal lines, dashes; curve flattening exactly as Apple's (fill with curves: 11 of 96 rows differ).
* Miter limit: switch points agree with Apple's for 7 apex angles; default limit is 10 (the default column behaves like limit 20).
* Colour management between Generic RGB, sRGB, Display P3 and the device spaces (needs the profiles; the Mac VM has them).
* `CGAffineTransformDecompose` (macOS 13): the first fit failed.
* Run the same test on the Mac VM (x86_64, no fused multiply-add) once the lock and memory allow: the arm64 results above use fused multiply-adds that Apple's x86_64 code does not.

## Round 3: first real Apple diff (macos-15-intel, run 49885357780)

First time Apple's output exists: apple.txt 25110 lines vs ours 25107 (x86_64 macOS 15 runner, static link of ours).
Result before fixes: 23933 of 25091 compared lines equal (95.4%), 24164 within 1e-12 relative.
Fixed from the diff (commit ea324aa in CoreGraphics):
- GetUserSpaceToDeviceSpaceTransform and all Convert*ToDeviceSpace/UserSpace use the full CTM including the row flip (Apple: d=-1, ty=height in a bitmap context).
- CGPathIsRect: an outline without close is never a rect.
- CGPathAddArcToPoint: radius 0 adds line plus degenerate curve; negative radius mirrors the arc; right angles are exact.
Still different (next): pf/pfellipse/pfrot fill rows, st3/st12/st13 stroke rows, miter rows, rrect element counts (rrect8 has 11 elements, ours 10), arcs (ULP and control points), relative arcs (control points), ContainsPoint on open paths (Apple closes implicitly differently), gradient radial groups (g#.r, cone), dash rows, clip.
macos-latest (arm64) job and the CoreText run were still queued at the end of the round.

## Round 4 (2026-12-16, evening)

State of the CI: the macOS runners were backed up all round (runs for ea324aa, 8ea3bb1, aaa4bff, 0666c5f still queued when this was written); no new Apple output arrived. Everything below was found with the Apple output of run 49885357780 (art1) and a local build of ours (no CF locally, so CF lines are not comparable).

Radial gradient table size (CoreGraphics commit "table size from distance + |r1 - r0|"): gradprobe7 (concentric rings 20/24, 10/15, in both directions) fits only `L = |centre distance| + |r1 - r0|` (K 14 for ring 20/24, 4 px wide). The earlier rule `distance + max(r0, r1)` agreed on gradprobe6 only because every start radius there was 0. Result on the Apple data: `g#.r#_#` rows 228/384 -> 384/384; all `g7.*` shapes now match except 1-LSB float-noise rows in `cone_d0` (32 rows of 64, one pixel each at 0xfc/0xfd) and `off1/off2` (4 rows each). Not yet confirmed on a runner.

Miter and dash rows (looked at, not changed): the miter differences do not depend on the limit (all 8 limits show the same rows); they are the tip pixels of the stroke outline (Apple's apex is slightly shorter) plus 1-LSB coverage differences along the edges (0x7f vs 0x80, 0xfe vs 0xff). Dash rows are the same kind (coverage at the cap joins). These need the stroke outline as one polygon like Apple's; deferred.

New: CGEvent and CGEventSource data model (`src/CGEvent.c`, 33 functions: source create/state/keyboard type/pixels per line/user data/suppression, event create/mouse/keyboard/scroll2/copy/source/type/flags/location/timestamp/integer and double fields/unicode string). Everything that needs the window server is NOT implemented: Post, taps, CreateData/FromData, GetUnflippedLocation, HID state queries (they answer "nothing down"). Field defaults and the scroll field set are guesses; the differential section `events` dumps every integer/double field 0..199 of fresh events of every kind, so the next Apple output gives the real table. It runs as its own CI step (not in `all`) so that a crash on a headless runner cannot lose the rest of the diff. The same commit fixed a latent bug: the object class table of the CF build had room for 6 classes but 7 existed (CGGradient overflowed `fins[]`); it now covers all 9.

CoreText (`feature/ct-notes`): CTRunDelegate (Create, GetRefCon, GetTypeID, dealloc callback on release) and CTRubyAnnotation (Create, CreateCopy, alignment, overhang, size factor, text per position) added with probes for invalid enums, versions and equality. Not compiled locally (needs the Apple headers): the macOS runner is the first compile. 9 + 10 = 19 CoreText functions of about 200; still 0 that need fonts.

Honest numbers: CoreGraphics real implementations about 220 + 33 (events, data model only) of 727 declarations; CoreText 19 of about 200.

### Round 4, later additions (found by fitting against Apple's output of run 49885357780)
| question | what Apple does | evidence |
|---|---|---|
| bounding box of a cubic (`CGPathGetPathBoundingBox`) | roots of the derivative by the stable quadratic formula (`q = -(B + sign(B) sqrt(D))/2`, roots `q/A` and `C/q`), value by Horner's rule in the power basis; Bernstein form and plain `(-B +- sqrt D)/2A` do not reproduce its low bits | p.mixed (0x1.f46b1348b68p-7) and p.xf0 (0x1.499ef89797754p+2) both fit; all `p.xf#`, `p.mixed`, `p.closed*` pathbbox rows now equal |
| `CGPathAddArc` pieces | quarter turns from the start angle, the remainder last (not equal division): an arc of 4.28 rad = 90, 90, 71 degrees; quarter pieces use kappa 0.5522847498 | p.arc9, p.arc10, p.arc15: control points equal in all untransformed cases (el rows 63 -> 68 of 92, arcm 77 -> 80 of 114) |
| `CGPathAddArc` with a matrix, small angle (0.001 rad) | differs from ours by about 1e-12 relative in the control points (Apple: `0x1.e80a3d70a75c4p+5`, ours `...76b5`); the formula `4/3 (1-cos(d/2))/sin(d/2)` reproduces it but breaks the untransformed arcs, so the transformed path of Apple is computed differently: open | arcm13 |

Caveat for local fits: the local build uses glibc `sin`/`cos`; Apple's libm differs in the last bit, so ULP-level lines can differ locally and on the runner. Only conclusions from arithmetic (no libm) are safe: the bounding box fits are.

Also added: CGFunction and CGDataConsumer (objects with release callbacks; 7 functions), section `objs`; its Apple-only part draws axial and radial shadings through a function (6 shapes, with the number of evaluate calls) so that the next round can fit how Apple samples the function before CGShading is written.

Local count of equal lines against Apple's output (no CF lines): ea324aa 23619 of 25046, now 23827 (+208).
