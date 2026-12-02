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
