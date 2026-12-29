# ImageIO

Point 11 of [LIST-18.md](LIST-18.md), ImageIO part.  Code: https://github.com/pearOS-bsd/ImageIO (README: build, tests, table of results, licences).

## Measured (macOS 26.7.2, 25G332)

- 6522 exports: 6127 string constants, 327 functions, 68 data.  `ImageIO/docs/symbols.tsv`.
- 25 of 188 programs and 233 of 2530 frameworks import it: 631 symbols, 110 of them functions, no data symbol.  `ImageIO/docs/imports.tsv`.
- Apple's codecs are inside the framework (libPng, libJPEG, libTIFF, libGIF, libJP2, libRadiance, AppleJPEG).

## State, 2026-12-29 (round 2)

Ours builds with Apple's install name over libjpeg-turbo, libpng, libtiff and giflib.  Differential tests run the same programs with both frameworks on macOS and, by hand, under darwinator on FreeBSD 14.5: same numbers on both (table in the ImageIO README).  Apple's `sips` converts, resizes, crops, pads, rotates and flips through ours.

Evidence, macOS 26.7.2:

- `CGImageCreateCopyWithParameters`: signature from the C++ name of the function it forwards to (Zword), argument meaning by logging what `sips` passes: `(image, fill, CGAffineTransform, width, height, bpc, bpp, bpr, space, bitmapInfo, interpolate, intent, quality, bool)`.
- AppleJPEG upsamples chroma inside each 8x8 block (differences to libjpeg-turbo sit exactly on block edges).
- `kCGImageDestinationLossyCompressionQuality`: none = 0.75, 4:2:0 below 1.0, 4:4:4 at 1.0.
- Thumbnails equal CoreGraphics high quality up to a reduction by 2; the method beyond that is not known.

## Round 3 (2026-12-29): HEIC, WebP, ICO

- HEIC: own reader of the HEIF boxes, libde265 1.0.15 (LGPL, unmodified, `upstream/`, a dylib of its own) for HEVC.  Properties, orientation, colour spaces and grids answer as macOS 26.7.2; pixels within 2 of 255, the desktop pictures included.  Chroma upsampling was measured with pictures Apple encoded from our drawings (rule in the ImageIO README).
- WebP (libwebp 1.5.0) and ICO (own): pixels equal Apple's.
- `CGImageSourceCreateWithFile`, `CGImageSourceCreateIOSurfaceAtIndex`, `CGGetImageIOVersion`.
- Same numbers under darwinator on FreeBSD as on macOS.

## The image keeps Apple's ImageIO

No switch in iso: ours as a default would still lose PDF, RAW, PSD, JPEG 2000, KTX/ATX, EXR, HDR, TGA and AVIF reading, HEIC writing, and 48 imported private functions would answer 0.  Add `wsbsd_imageio` once those are done.

## Next

1. PDF pages (through CGPDFDocument), PSD, TGA, JPEG 2000, KTX; 10-bit HEIC; HEIC writing (needs an HEVC encoder).
2. The 48 imported stubs (`CGImageCreateThumb`, `CreateCopyWithAlphaInfo`, Exif/XMP helpers).
3. Animated GIF writing, thumbnails past a reduction by 2, metadata to Exif on write, auxiliary data.
