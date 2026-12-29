# ImageIO

Point 11 of [LIST-18.md](LIST-18.md), ImageIO part.  Code: https://github.com/pearOS-bsd/ImageIO (README: build, tests, table of results, licences).

## Measured (macOS 26.7.2, 25G332)

- 6522 exports: 6127 string constants, 327 functions, 68 data.  `ImageIO/docs/symbols.tsv`.
- 25 of 188 programs and 233 of 2530 frameworks import it: 631 symbols, 110 of them functions, no data symbol.  `ImageIO/docs/imports.tsv`.
- Apple's codecs are inside the framework (libPng, libJPEG, libTIFF, libGIF, libJP2, libRadiance, AppleJPEG).

## State, 2026-12-29

Ours builds with Apple's install name over libjpeg-turbo, libpng, libtiff and giflib.  Differential tests run the same programs with both frameworks on macOS and, by hand, under darwinator on FreeBSD 14.5: same numbers on both.  Not installed by the image.

## Next

1. `CGImageCreateCopyWithParameters` (about a dozen arguments): Apple's `sips` needs it to convert and resize.
2. The other imported functions that are stubs (of the 110 in `imports.tsv`), most used first.
3. Exif in TIFF, XMP embedding, CMYK output, thumbnails.
4. HEIC, WebP, ICO, JPEG 2000, auxiliary data.
5. Image switch (`wsbsd_imageio`) only after 1 and 2.
