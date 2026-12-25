# Icons of files and applications

## The chain on the Mac

`-[NSWorkspace iconForFile:]` or `ISTypeIcon initWithType:` (IconServices) asks `iconservicesagent`
(`generateImageWithRequest:`). `-[ISGenerationRequest generateImageReturningRecordIdentifiers:]` takes the
recipe of the type: Launch Services (served by `lsd` as `com.apple.lsd.mapdb`) gives the type's `UTTypeIcons`
along the conformance chain (for example `public.data`: `ISmacosDocumentRecipe1016`; `public.text`:
`UTTypeIconBackgroundName txt-fill`; CSV: `ISSymbolName tablecells`), and the recipe draws from CoreTypes'
`Assets.car` and icns files.

## On pearOS

* `LaunchServices/lsd/types.m` registers `CoreTypes.bundle` as Apple's lsd does (layout in
  `research/docs/LAUNCHSERVICES-WIRE.md` 5.14): about 1900 types with their tags and conformance. `apps.m` and
  `claims.m` add application types and claims. `lsd --write FILE` builds the database for tests. It is rebuilt
  at each start.
* `IconServices/agent/main.m` lets the framework's recipe draw, walks the conformance chain for the fallback,
  and composes documents (`ComposeDocument`: page icns, the type's background image, the recipe's glyph) because
  the recipe by itself draws only the glyph. It steps aside when the recipe draws a page (over 30 % of the
  square). The reason inside IconRendering is not known.
* A type that declares its own icon file (Trash, Downloads) gets that file first.
* An application icon drawn with fewer than 40 colours at 64 x 64 (a recipe that lost its glyph layers) is asked
  again twice and then replaced by the bundle's icns. Real Dock icons have 74 to 838. Test aid:
  `/tmp/iconservicesagent.flat-test`.

Test: `IconServices/test/istype FILE` prints type, conformance and icon; `test/iscar`, `test/isgen`.

## Where the pictures come from

| Picture | Read by | Source on the image |
|---|---|---|
| folders, document, application, Unknown, network, URL, alias, Trash, Downloads | agent, Dock (`DockView.m`, `ISIcnsIcon`) | `CoreTypes.bundle/.../*.icns`; 32 of them are replaced by ours |
| document page backgrounds (`txt-fill`, `ArchiveBackground`), device and sidebar pictures | agent, Finder | the user's Mac (`CoreTypes.bundle`, mounted from the cache disk) |
| SF Symbols | AppKit, Control Center, through `CoreGlyphs.bundle` | our `CoreGlyphs.car` by default |
| window controls, materials, colours | AppKit, CoreUI | `SystemAppearance.bundle`, the user's Mac |

`CoreGlyphsPrivate` still comes from the Mac. No Apple asset catalog is in a current repository tree (old git
history has some; rewriting it needs the owner's approval). `CoreUI/test_car.c` tests against our catalog, and
against Aqua when `CAR_TEST_AQUA_DIR` points at files from a Mac.

## Our artwork

`pearOS-bsd/glyphs` (GPL-3.0, from [Mayonnaise](https://github.com/egely1337/mayonnaise) and our own drawings;
`upstream/mayonnaise/PROVENANCE.md`). The image gets only the data: `CoreGlyphs.car`, the icns files and the
licence text in `/usr/share/doc/pearos/GLYPHS-LICENSE.txt`. The BSD-2-Clause code does not contain or link the
GPL code. A generated `CoreGlyphs.car` is also stored in `CoreUI/assets/` as a GPL-3.0 data file.

Symbol names are API and are the keys; the drawings are ours. `names.txt` and `appkit-names.txt` list what the
applications ask for; `python3 names.py` reports missing names.

`iso/build.sh` uses them by default (`GLYPHS=own`): `/usr/share/pearos/glyphs/CoreGlyphs.car` and
`/usr/share/pearos/icons/CoreTypes/*.icns`, linked over the Mac's files at boot. `GLYPHS=apple` is for
debugging; `GLYPHS_CAR` and `GLYPHS_ICONS` take built files. `gen_icons.py` needs py-cairo and py-numpy.

### The catalog format CoreUI reads

`CoreGlyphs.car` is a BOM store (`CARHEADER`, `KEYFORMAT` with 16 attributes, `FACETKEYS`, `RENDITIONS` with one
`ISTC` record per weight and size). Vector renditions are part 59, layout 1017: an SF Symbols template SVG in a
`RAWD` block (0 stored, 1 LZFSE), plus records 1004, 1006, 1018 (metrics) and 1019. Key attribute 26 is weight
(1, 4, 9), 27 is size (1, 2, 3). Writer: `glyphs/bom.py`, `car.py`.

CoreUI requires:

1. a tree page with fixed size keys is `block_size + n * key_size` long and holds the keys inline at `16 + 8n`;
2. `BITMAPKEYS` is a tree whose key slot is the 32 bit identifier, with an 80 byte value per symbol;
3. keys in plain byte order;
4. pass Aqua or nil as appearance (there are no dark variants);
5. an LZFSE block may be one uncompressed block (`bvx-` ... `bvx$`).

`glyphs/tools/symtest.m` loads a catalog with the system's CoreUI.

## Failures and limits

* A failed request answers with a placeholder image, and an IconServices connection to a dead agent does not
  recover. The Dock handles this (`DOCK-REPLACEMENT.md`); the Finder does not and must be restarted after the
  agent. Restart order by hand: agent, Dock, Finder.
* Why `iconservicesagent` can die with an EINTR from a workloop wait at boot is not known.
* Writing a gray + alpha CGImage from CoreUI straight to PNG with ImageIO crashes; draw it into an RGBA bitmap
  first.
* Kind strings: on a Mac `BindingEvaluation::getKindStringFromState` returns the localized `CFBundleTypeName` of
  the claiming application ("Plain Text Document"), else the type's description. It needs claims with localized
  names and the applications' `InfoPlist` tables (`macdeps/app-resources.sh`). Not verified on pearOS.
* PDF pages have no glyph.
