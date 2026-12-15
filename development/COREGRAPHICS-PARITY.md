# CoreGraphics and CoreText: parity with Apple's (2026-12-15)

Goal of the owner: ours must be able to take the place of Apple's CoreGraphics and CoreText on the Mac VM without anybody noticing.  This page records the first measured slice.  Code: `pearOS-bsd/CoreGraphics` branch `feature/cg-slice-geometry-bitmap` (not merged), `pearOS-bsd/CoreText` branch `feature/ct-notes` (inventory only).

## Method
1. **Inventory** (`CoreGraphics/tools/inventory.py`, runs on a macOS runner): 727 public functions in the SDK's CoreGraphics headers (CGContext 127, CGPath 46, CGColorSpace 40, CGImage 38, CGEvent 40, CGPDF* about 100, CGDirectDisplay 54 ...).  Our programs call 69 distinct CG symbols (`NO-MAC-INVENTORY.md`); counted in the sources, the most used are `CGRectMake` 523, `CGPointMake` 167, `CGContextSetRGBFillColor` 66, `CGContextFillRect` 57, `CGColorCreateGenericRGB` 53, `CGColorSpaceCreateDeviceRGB` 48, `CGBitmapContextCreate` 41, `CGContextAddLineToPoint` 38, `CGContextStrokePath` 37, `CGContextFillPath` 30.  CoreText: 31 distinct functions, 74 call sites (`CoreText/tools/usage.txt`).
2. **Implementation**: written from the observed behaviour (the Onyx2D/Cocotron sources in `CoreGraphics/upstream` are MIT, were read, not used: they speak `O2*` Objective-C, our slice is C with CoreFoundation objects).
3. **Differential test** (`CoreGraphics/test/slice_test.c`, workflow `cg-diff.yml`): same program against Apple's CoreGraphics, against ours, and against Apple's process with ours interposed (`DYLD_INSERT_LIBRARIES`, `__DATA,__interpose`); a call counter found with `dlsym` proves the override loaded.
4. **Taking the place**: only the interposer, on a macOS runner.  The Mac VM was not used (lock held by another run, 5 GB free).

## Result
134 of 727 functions (18.4 %): CGGeometry 24 of 30, CGAffineTransform 14 of 16, CGColor 13 of 22, CGColorSpace 10 of 40 (no ICC), CGPath 26 of 46, CGBitmapContext 7 of 13, CGContext 40 of 127.  Test output 6,695 lines: 6,187 identical (92.4 %), 6,350 within 1e-12.  The FreeBSD VM (x86_64) gives the same pixels as the Mac runner.  Missing: images, PDF, gradients, shadings, layers, text, dashes, clipping to paths, displays, events, colour management.  Strokes are approximate (116 of 160 test rows equal).  CoreText: nothing implemented; waiting for the owner's font decision (Apple's fonts may not be shipped, a free font changes the metrics).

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
