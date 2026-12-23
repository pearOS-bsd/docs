# Fonts without Apple's files

pearOS ships its own fonts ([pearOS-bsd/fonts](https://github.com/pearOS-bsd/fonts)): open fonts under the SIL OFL 1.1 (Inter, JetBrains Mono, Source Serif 4, Nunito, Noto Sans, Last
Resort), renamed to the **Bucharest** family.  Item 3 of the plan to drop the Mac cache disk (2026-12-23).

## How Apple's CoreText finds a system font
Evidence: macOS 26.7.2 (25G332), x86_64 dyld cache; `CoreText` and `libFontRegistry.dylib` decompiled with Ghidra; `tests/ctprobe.c` run on the Mac and on the lab VM under darwinator.

* A name asked for with `CTFontCreateWithName` goes to `TDescriptorSource::CopyFontDescriptorPerPostScriptName`, then to the font registry.
* Without `fontd` the registry answers from static data (`libXTFontStaticRegistryData.dylib` in the cache; log text "XTFontStaticRegistry is enabled as fontd is not available").  The
  data maps a name to `file path#PostScript name`.  It answers even when the directory is empty: the name, family and copyright reported come from the data.
* The glyphs come from the file at that path, **only if it holds that PostScript name** (a face, or a named instance of a variable font).  A file with our own names at Apple's path gives
  a 7-glyph built-in Last Resort font; the same font with PostScript name `.SFNS-Regular` at `/System/Library/Fonts/SFNS.ttf` loads (2,937 glyphs).
* The system font is variable: Bold is the named instance `.SFNS-Bold` (a `wght` value), not another file.
* Dot names asked for by name are replaced by `TimesNewRomanPSMT` (`TDescriptorSource::ShouldSubstituteInvisibleFontName`), on the Mac as on pearOS.
* Unknown names give `Helvetica`.  `SF Pro`, `SF Mono` and `New York` are unknown names on a Mac without Apple's developer fonts, so they give Helvetica there too.
* Fonts that are not in the static data are not listed and not found by name, wherever they are (tried: `/Library/Fonts`).
* `libFontRegistry` also reads extra PostScript and family names from `ATS.framework/Resources/FontMetadata/<file>.plist` (`MTD_Typeface_ID_*_Aliases`).  Not used: the directory is not on
  the Mac, the static data decides which path is opened, and the file would still need the name.  Not tried on a running system.

So the alias table is a set of files: Apple's file names and PostScript names, our glyphs (`scripts/build-compat.py`; the table is `ALIASES.md` of the fonts repository).  When pearOS has
its own CoreText or `fontd`, it must give the same answers for the same names.

## In the image
`iso/build.sh` (`FONTS=own`, default) runs `scripts/install.py`: `/System/Library/Fonts` (compatibility set), `/Library/Fonts` (Bucharest family under its own names),
`/usr/share/doc/pearos/fonts` (licences, changes).  With the cache disk, `rc.d/wsbsd_macdeps` copies the Mac's fonts over ours file by file; `wsbsd_fonts="own"` in rc.conf keeps ours.
That is the switch for comparing.

## The pear and the apple
The owner's wish: Option-Shift-K on pearOS types a pear.  A new element is added; nothing of the Mac's is replaced in the fonts.

| code point | what | glyph |
|---|---|---|
| **U+E9EA** | the pear of pearOS | the pearOS logo of the site, the owner's artwork (`artwork/pear-logo.svg`) |
| U+F8FF | what Mac documents use for Apple's logo | a plain apple, drawn by us: stem, leaf, no bite.  **Not** Apple's logo (their trademark) |

* Every Bucharest font has both, all weights, upright and italic, family and compatibility files (not `LastResort.otf`): `scripts/fruit.py` of the fonts repository; the pear has the same outline at every weight, and is slanted only where the italic slants its symbols (UI, UI Display, Universal, Rounded).  Reproducible
  (CI builds twice and compares).  Variable files carry `gvar` deltas, so weights in between are right too.
* Why U+E9EA: outside Apple's corporate private range (U+F860-U+F8FF) and outside plane 16 (SF Symbols); mapped by none of the upstream fonts; CI on a Mac runner checks
  that no font macOS lists maps it (`tests/ctpear.c scan`) and that none of Apple's keyboard layouts types it (`HIToolbox/keylayout/test/pear-free.sh`).
  A private code point has no meaning outside: on another system the pear shows as a missing glyph, as U+F8FF does outside Apple's.
* Keyboard: our ABC, US and Romanian layouts type U+E9EA with Option-Shift-K; German types it with Option-Shift on the key right of ü, where the Mac has U+F8FF.  This is the
  one intentional difference from Apple's layouts (`HIToolbox/keylayout/README.md`).  U+F8FF can no longer be typed with these layouts.

Verified (2026-12-23): CI of the fonts repository on a macOS 26 runner (no face of 9202 maps U+E9EA; all 92 family and 559 compatibility faces have both glyphs); CI of HIToolbox
(Apple's `UCKeyTranslate` on our layouts, only the pear differs; no layout of Apple types U+E9EA); lab VM, Apple's CoreText from the cache in a chroot holding our fonts:

![The apple and the pear in the Bucharest fonts, rendered by Apple's CoreText on pearOS](img/pear-apple-glyphs.png)

Not verified: in a booted image with a real keyboard (no ISO was built; how the window server picks a layout is not covered here).

## Line metrics
Set to the values the Mac reports (`METRICS.md` of the fonts repository).  Advance widths are the upstream design's: Bucharest UI text is about 4 % wider than SF Pro (556.97 against 535.50
points for the sample line at 18 pt), so tight layouts may truncate earlier.

## Verified
* CI of the fonts repository: upstream hashes, name rules, tables of the renamed fonts, and on a macOS runner Apple's CoreText reads all 92 family fonts and finds every face.
* Lab VM (Apple's CoreText from the cache, in a chroot whose `/System/Library/Fonts` holds only the compatibility set): names, all 28 UI font types, fallback for Arabic, Hebrew, Thai and
  Devanagari, and a rendered sample equal in content to the Mac's.

## Not done / not verified
* Not in a booted image (no ISO was built), so no desktop screenshot with these fonts; the `wsbsd_fonts` switch is tested as a shell function only.
* AppKit's `NSFont` system, monospaced, rounded and serif designs were not called from an AppKit program; only CoreText.
* No Chinese, Japanese, Korean, emoji or symbol fonts.
* Width, optical size (beyond Inter's 14...32) and grade variants of SF do not exist in the upstreams.
* The compatibility files carry Apple's and third parties' font names as PostScript names (`Helvetica`, `Menlo`, `TimesNewRomanPSMT` ...).  Whether to ship names that are trademarks is the
  owner's decision.
