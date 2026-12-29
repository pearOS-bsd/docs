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

## The image keeps Apple's ImageIO

No switch in iso: ours as a default would lose formats the desktop uses (HEIC: 13 of the Mac's desktop pictures; RAW, WebP, PDF, ICO) and 51 imported private functions would answer 0.  Add `wsbsd_imageio` once those are done.

## Next

1. HEIC (needs an HEVC decoder), WebP, ICO, PDF pages, JPEG 2000.
2. The 51 imported stubs (`CGImageCreateThumb`, `CreateCopyWithAlphaInfo`, `CGImageSourceCreateWithFile`, Exif/XMP helpers).
3. Animated GIF writing, thumbnails past a reduction by 2, metadata to Exif on write, auxiliary data.
