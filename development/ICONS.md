# Icons of files on pearOS (Finder desktop, NSWorkspace, Dock)

Date: 2026-12-02.  Machine: the GPU test VM (the pearOS ISO), tool `IconServices/test/istype`.

## The chain on the Mac
`-[NSWorkspace iconForFile:]` / the Finder's `ISTypeIcon initWithType:` (IconServices) -> `iconservicesagent` (`generateImageWithRequest:`) ->
`-[ISGenerationRequest generateImageReturningRecordIdentifiers:]` -> the recipe of the type: LaunchServices (`UTType`, the Launch Services database
served by `lsd` as `com.apple.lsd.mapdb`) gives the type's icon dictionary (`UTTypeIcons` of the declaration in `CoreTypes.bundle/Contents/Info.plist`, e.g.
`public.data`: `_ISIconRecipe ISmacosDocumentRecipe1016`, `public.text`: `UTTypeIconBackgroundName txt-fill`, `public.comma-separated-values-text`:
`ISDocumentIconConfiguration ISSymbolName tablecells`, `public.zip-archive`: `ISSymbolTreatment`, `UTTypeIconBackgroundName ArchiveBackground`, `UTTypeIconText *`)
walking the conformance chain, and the recipe draws the document (CoreTypes' `Assets.car` and the icns files in `Contents/Resources`).
A file's type comes from the same database: `ExtensionBinding["txt"]` -> Type record -> `public.plain-text`.

## What failed on pearOS (root cause)
The Launch Services database that our `lsd` writes had **no Type records** (`LaunchServices/README.md`: "Claims, types and services are not written yet").  So for every Mac
program on pearOS (measured with `istype`, as a user with the desktop's bootstrap):

* `NSURLTypeIdentifierKey` of `Notes.txt` is nil; the type of the extension `txt` is the dynamic type `dyn.ah62d4rv4ge81k8dy`;
* `UTTypeCopyDescription` is nil; `UTTypeConformsTo(public.plain-text, public.text)` is false (only the identity holds);
* `ISTypeIcon` of a dynamic type gives no image at all (the Finder showed labels only); of `public.plain-text` it gives an empty rounded square (the framework's
  recipe without the type's icon dictionary); the agent's own fallback only looked at the exact type's `UTTypeIconFile` (CoreTypes has none for text, PDF, csv, zip, sh),
  hence the "generic white page" of earlier builds.

CoreTypes.bundle itself IS on the cache disk (`/System/Library/CoreServices/CoreTypes.bundle`, Info.plist with 761 exported + 440 imported declarations, `Contents/Library/CoreTypes-00NN.bundle`,
266 icns files and `Assets.car`): macdeps already fetches it (`system-resources.sh`); nothing is missing there.

## Fix (lowest layer: LaunchServices)
`LaunchServices/lsd/types.m` registers CoreTypes.bundle the way the Mac's lsd does (`_LSRegisterTypeDeclarationsCommon` -> `__UTTypeAddWithDeclarationDictionary` -> `__UTTypeAdd`,
`__LSBindableActivate`, `__UTUpdateActiveTypeForIdentifier`, decompiled from LaunchServices 26.7.2; layout in `research/docs/LAUNCHSERVICES-WIRE.md` 5.14): about 1900 Type records, their
tag bindings (extension, MIME, OSType, pasteboard, device model, Bluetooth), `UTIBinding[uti]` and `UTIBinding[parent] += type|3` for the conformance chain, and the Bundle's `types` array.
`lsd --write FILE` builds the database into a file (no Mach service) for tests.
The agent (`IconServices/agent/main.m`) now lets the framework's recipe draw a type icon (folders keep the file CoreTypes declares), and its fallback walks the conformance chain
(`public.plain-text` -> `public.text` -> `public.data` -> `GenericDocumentIcon.icns`) instead of stopping at the exact type.

## Result on the VM (2026-12-02, test builds of lsd and the agent swapped in for the system's by hand; `IconServices/test/istype`)
| file | type (was) | type (now) | ISTypeIcon 128 pt |
|---|---|---|---|
| `Notes.txt` | nil (`dyn.ah62d4rv4ge81k8dy`) | `public.plain-text` | the generic document page (folded corner) |
| `Report.pdf` | nil | `com.adobe.pdf` | page with the PDF glyph (`doc.richtext`) |
| `budget.csv` | nil | `public.comma-separated-values-text` | page with the table glyph (`tablecells`) |
| `Archive.zip`, `script.sh` | nil | `public.zip-archive`, `public.shell-script` | the generic page |
| a folder | `public.folder` | `public.folder` | the blue folder (`GenericFolderIcon.icns`, unchanged) |

`UTTypeConformsTo(public.plain-text, public.text / public.data / public.content)` is true now, `UTTypeCopyDescription` answers ("text", "PDF document", "Zip archive"), `NSWorkspace iconForFile:`
returns the same pictures.  Every Mac program on pearOS gets the types, not only the Finder.

Second run (agent with `ComposeDocument`, icon index cleared, 20:35): `ISTypeIcon public.plain-text` 128 pt = the page with the text lines of CoreTypes' `txt-fill` (63 % of the visible pixels white instead of 82 %,
agent log `background txt-fill/image_1120: 1120x1120`, `composed document icon`).  Not verified after that run: PDF / CSV / zip / script with the new composition (the test process died in `NSWorkspace iconForFile:` before the other files; the
first run, before `ComposeDocument`, gave page + glyph for PDF and CSV), and the Finder desktop itself (the VM sat at the login window; the Finder's icons come from the same `ISTypeIcon` requests).

## What still differs from the Mac, and why
* The recipe draws only the glyph; the page and the fills do not come out (the reason inside IconRendering / CoreImage is not found yet; `test/isgen` shows the glyph alone for CSV and PDF and nothing for text).
  CoreUI itself works on CoreTypes' `Assets.car` (`test/iscar`, 441 names): `txt-fill/image_1120` is the text lines of a document (the "Here's to the crazy ones" text, 8-bit gray + alpha and a 16-bit
  extended-gray twin, on a 1120 x 1120 canvas), `ArchiveBackground_16/image_1120` the archive fill.  So the agent composes the Tahoe document the way the recipe would: page (`GenericDocumentIcon.icns`) + the type's
  background image (found up the conformance chain from `UTTypeIcons/UTTypeIconBackgroundName`) + the recipe's glyph (`ComposeDocument` in `IconServices/agent/main.m`); it steps aside when the recipe draws its
  own page (more than 30 % of the square).
* Found on the way: writing a CGImage that CoreUI returned for those gray renditions straight to a PNG with ImageIO (`CGImageDestination`) dies in `_CFRelease.cold.2` (CF's HALT, SIGILL); drawing it into an RGBA
  bitmap first works (`test/iscar`, `ISCAR_RGBA=1`).  An ImageIO / CoreGraphics bug for gray + alpha images on pearOS, for whoever writes thumbnails or Quick Look pictures.
* **Kind strings, the real rule (REA, `LaunchServices` 26.7.2, `BindingEvaluation::getKindStringFromState`, 2026-12-04).**  The kind of a file is NOT the type's description first: for an ordinary
  file the function runs the binding evaluator (the claim of the application that opens the file), and if that claim is not a wildcard and has a LocalizedString (`claim + 0x14` = the localized
  `CFBundleTypeName` of the document type) it returns it ("Plain Text Document" = TextEdit's name for `public.plain-text`, whose `CFBundleTypeName` is the key `NSStringPboardType` that TextEdit's
  `InfoPlist` table localizes; "CSV Document" likewise another application's claim); only without such a claim it returns the type's own localized description (`__UTGetLocalizedDescription`:
  "text", "comma-separated values", "PNG image" from `CoreTypes.bundle/Contents/Resources/InfoPlist.loctable`, which is what pearOS answers today).  Fixed strings are used for the
  special types (application, volume, folder, package, alias, unix executable).  Two missing pieces on pearOS, both outside the Finder: (1) `lsd` writes no Claim records
  (`LAUNCHSERVICES-WIRE.md` 5.14: Claim = 44 bytes, `w4` = Bundle id, `w10` = what is claimed; the name's LocalizedString at +0x14 is not decoded for writing), (2) the cache disk has
  none of the applications' localization tables (TextEdit's `Contents/Resources` there holds only `Assets.car` and the icon): `macdeps/app-resources.sh` now also brings each application's
  `InfoPlist.loctable` / `en.lproj/InfoPlist.strings` (needs the Mac VM, which was stopped: run it, then `mcopy` into `cache.img`).  Not done, needs the Mac VM to confirm the claim data
  (`lsregister -dump` of TextEdit's claims, `NSURLLocalizedTypeDescriptionKey` for txt/csv/png).
* The kind strings of declarations without a `UTTypeDescription` of their own (`public.plain-text`: "text", the Mac's Finder says "Plain Text Document") come from the Mac's other declaring bundles (apps register
  their own types too); lsd registers only CoreTypes.bundle and its `Contents/Library/*.bundle` so far.  Declarations of applications (`UTExportedTypeDeclarations` of TextEdit, Preview ...) are the next step in `lsd/types.m`.
* Quick Look of the Cocoa Finder (`FCPanels.m`) is a window with the file's icon at 512 pt (or the picture); a real preview of PDF and text needs QuickLookUI / QuickLookThumbnailing, not available yet.
* On the Mac VM the real Finder draws blank white pages for `.txt` / `.csv` (its icon cache there): the target is the Tahoe look, which the Cocoa Finder shows on the Mac with Apple's own agent (`~/.pear/finder-reference/cocoa-01-desktop.png`).

## Text file icons and the build note (2026-12-04)
ISO 13 draws the text and CSV files on the desktop with the page and its text lines / table glyph (`pear-01-desktop.png`); the real Mac VM's picture has blank white pages there (its own icon cache, see above): the pearOS icons are the Tahoe ones, the
difference in the comparison stays.  `CoreTypes.bundle` (Info.plist, loctable, Assets.car, icns) and `CoreGlyphs.bundle` are already on the image: they are on the Mac cache disk, which the image mounts on `/System/Volumes` and links
into `/System/Library/CoreServices` (checked on the GPU VM: `CoreGlyphs.bundle/Contents/Resources/*` and `CoreTypes.bundle/.../Assets.car` are symlinks into `/System/Volumes/System/...`).  The build message
`NOTE: CoreTypes.car missing` of `iso/build.sh` is about the legacy wsbsd copy for the GNUstep file panels and is reworded (iso 9275d3d); nothing from Apple is, or needs to be, in the repositories.

## What the main agent has to do
* Nothing in macdeps: CoreTypes.bundle (Info.plist, `Contents/Library/*.bundle`, `Resources`, `Assets.car`) is already on the cache disk and is read by lsd at run time.
* The ISO build picks the new lsd (`LaunchServices/build-bsd.sh` builds `lsd/types.m`) and the new agent (`IconServices/build-bsd.sh`) by itself.  After a boot with them: `istype /Users/<user>/Desktop/<file>` as root prints
  type, conformance and icon; the Finder's desktop shows the pages after the first icon requests (the agent answers a few per second on this VM).
* The database is rebuilt at every lsd start (about 2 s on the VM for 1929 types and 228 applications).
