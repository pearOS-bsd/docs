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

## Symbol glyphs of our own and the licence model (2026-12-04, owner decision)

The glyph catalogues of Apple (`CoreGlyphs.car` = the SF Symbols, `DesktopServicesPriv.car`, and the `.car` files of the public CoreUI repo) are Apple artwork.
The owner decided to replace the glyphs that the image ships by a set of our own, close to Apple's look but not copies.

**Where it lives.**  `github.com/pearOS-bsd/glyphs` (public, **GPL-3.0**): the shapes come from [Mayonnaise](https://github.com/egely1337/mayonnaise)
(GPL-3.0, C++20 UI library; vector icons on a 20x20 grid in `src/widgets/icons.cpp`, commit `9eccbfe2`; it ships no Apple assets), plus our own drawings where Mayonnaise has no
shape.  The repository is an attributed derived work (upstream copyright and attribution kept, `NOTICE`, `upstream/mayonnaise/PROVENANCE.md`, an SPDX line in every file),
source open.  It is the second place where GPL material lives, next to `metal2vulkan` (same model, `metal2vulkan/PEAROS.md`).

**What the image ships.**  Only DATA generated from it: the file `CoreGlyphs.car`, the licence text (`/usr/share/doc/pearos/GLYPHS-LICENSE.txt`, with the pointer to the source repository) and nothing else.
The BSD-2-Clause repositories do not contain and do not link any of that code; Apple's `CoreUI` (a different process image, loaded from the Mac cache disk) reads the data file.
Never copy anything from Apple's glyphs: the symbol NAMES (`chevron.right`, `square.grid.2x2` ... what AppKit, the Finder and the Control Center request) are API and are the keys; the pictures are ours.

**Switch.**  Since 2026-12-05 (owner decision: "we use our own glyphs, and we put them in the repo where the Apple ones are now, so we remove the Apple ones") our glyphs are the DEFAULT of `sh iso/build.sh`:
the image gets our catalogue at `/usr/share/pearos/glyphs/CoreGlyphs.car` and our pictures at `/usr/share/pearos/icons/CoreTypes/*.icns` (section "Pictures of our own" below);
`etc/rc.d/wsbsd_macdeps` links them in place of Apple's `Assets.car` of the CoreGlyphs bundle and of the same-named icns of the Mac's CoreTypes bundle at boot.  `GLYPHS=apple` is an opt-out for debugging only
(it installs Apple's legacy catalogues for the GNUstep file panels from a build tree that has them: no repository does any more).  `GLYPHS_CAR=/path/CoreGlyphs.car` and `GLYPHS_ICONS=/dir` take files that are already built.
The same generated `CoreGlyphs.car` is also stored in the CoreUI repository at `assets/CoreGlyphs.car` (the place where Apple's file used to be copied to), with `assets/LICENSE-DATA.md`: **a GPL-3.0 data file inside a BSD-2-Clause repository** (owner's choice); the code of CoreUI stays BSD-2-Clause.

**How the catalogue is made (what `CoreUI` reads).**  `CoreGlyphs.car` of macOS 26 is a BOM store (`CARHEADER`, `KEYFORMAT` = 16 attribute ids, `FACETKEYS`: symbol name -> element 85, part 181, identifier, set 5,
`RENDITIONS`: one `ISTC` record per weight and size).  Per symbol the vector renditions are part 59, layout 1017, an SVG document (the template of the SF Symbols: `viewBox`, `matrix(0.00634765 ...)`, one `<path>` per layer,
a knockout layer `opacity:0.0; -sfsymbols-clear-behind:true` for the glyph cut out of a filled enclosure) in a `RAWD` block (version 0 = stored, 1 = LZFSE), plus the info records 1004 / 1006 / 1018 (metrics: descent of the ink below the baseline,
left margin, ...) / 1019.  Key attribute 26 = weight (1 ultralight, 4 regular, 9 black), 27 = glyph size (1, and 2 / 3 = medium / large with the same weight 4).  Trees are kept in byte order of the key; the writer is `glyphs/bom.py`, `glyphs/car.py`.
**What CoreUI is picky about (found by loading our file with the system's CoreUI on the build VM, `glyphs/tools/symtest.m`, 2026-12-04).**  (1) BOM tree pages: a page of a tree with fixed-size keys (RENDITIONS, key size 32) is `block_size + n * key_size`
bytes long and keeps the n keys INLINE, starting at `16 + 8n` (after the (value block, key block) pair table and 4 bytes): the page search reads the keys there, not through the key blocks; a tree with variable keys (FACETKEYS) has plain 4096 byte pages.
(2) `BITMAPKEYS` is a tree whose key slot holds the 32-bit identifier itself (no key block, flag byte 1) and whose value is 80 bytes of lookup info per symbol; without it `namedVectorGlyphWithName:` answers nil.  (3) The key order is plain byte order.
(4) `namedVectorGlyphWithName:...appearanceName:` with `NSAppearanceNameDarkAqua` finds nothing in the system's own catalogue either (it has no dark variants): pass Aqua or nil (AppKit's `imageWithSystemSymbolName:` does).  (5) The RAWD block may be an
LZFSE stream made of one uncompressed block (`bvx-` n bytes `bvx$`).  With these the system CoreUI loads `CoreGlyphs.car` of ours and rasterizes the SVG renditions (build VM, `symtest own.car chevron.right 32 2 7`).

(The Private catalogue `CoreGlyphsPrivate` stores the same names as `BVG ` containers, a nibble stream: `CoreUI/bvg.c` reads it; our catalogue uses the SVG form, which is simpler and is what CoreGlyphs itself uses.)

**Which names.**  `glyphs/names.txt` ranks what the apps ask for (`tools/survey.py` over `apps/`: finder-cocoa, dock-cocoa, controlcenter-cocoa, topbar, spotlight, notificationcenter, preview, textedit, terminal),
`glyphs/appkit-names.txt` lists what AppKit maps its standard `NSImageName` values to.  137 names from the apps plus 24 from AppKit; the catalogue covers all of them (`python3 names.py` says 0 missing).  Top of the list: `grid` 13, `clock` 9,
`airdrop` 8, `wifi` 8, `sun.min` 7, `play`, `keyboard`, `waveform`, `bluetooth`, `alarm`, `stopwatch`, `timer`, `display`, `speaker`, `square.grid.2x2` 5 (Control Center), then the Finder's toolbar and menus
(`chevron.left/right`, `square.grid.2x2`, `list.bullet`, `rectangle.split.3x1`, `square.and.arrow.up`, `tag`, `gearshape`, `sidebar.left` ...) and the sidebar (`clock`, `folder.badge.person.crop`, `appstore`, `menubar.dock.rectangle`, `doc`, `arrow.down.circle`, `icloud`, `house`, `internaldrive`, `airdrop`, `trash`, `circle.fill`).
The Dock draws no symbols of its own (one use, in its Settings pane): its tiles are application icons.

**What is not replaced yet.**  See "Pictures of our own" below: the Mac's CoreTypes Assets.car (type backgrounds such as `txt-fill`), the device pictures (Macs, iPhones, displays) and the Sidebar template icns are still read from the user's Mac cache disk;
`CoreGlyphsPrivate` (App Store / AirDrop private names are drawn here under their names).

## Pictures of our own (2026-12-05)

**Who needs which Apple file (traced in the code, 2026-12-05).**

| picture | read by | from where on the image |
|---|---|---|
| folder, open folder, special folders (Desktop, Documents, Downloads, Home, Library, Movies, Music, Pictures, Public, Applications, Sites, Users, System ...), generic document, generic application, Unknown, network, URL, alias badge | Cocoa Finder (desktop and windows) and every `NSWorkspace iconForFile:` through `iconservicesagent` (`IconServices/agent/main.m`: `UTTypeIconFile` of CoreTypes' Info.plist, `GenericDocumentIcon.icns` page) | `CoreTypes.bundle/Contents/Resources/*.icns`, from the Mac cache disk (macdeps `system-resources.sh`) |
| Trash (empty / full), Downloads folder in the Dock | Dock (`apps/dock-cocoa/DockView.m`, `ISIcnsIcon` of `TrashIcon.icns`, `DownloadsFolder.icns`) | same |
| text / archive page backgrounds (`txt-fill`, `ArchiveBackground`) | IconServices agent `ComposeDocument` through CUICatalog | `CoreTypes.bundle/.../Assets.car`, Mac cache disk |
| symbols (sidebar, toolbar, menus, Control Center) | AppKit `imageWithSystemSymbolName:`, `CCSymbolImage` | `CoreGlyphs.bundle/.../Assets.car` = OURS (default since 2026-12-05) |
| window buttons, menu materials, colours | the real AppKit / CoreUI | `SystemAppearance.bundle/.../Aqua.car, DarkAqua.car`, Mac cache disk (never from a repository) |
| legacy GNUstep file panels (`AppKit/back-wsd/WsdFilePanel.m`), `SDK/src/WorkspaceIcons.m` | the old GNUstep stack | `/usr/local/share/wsbsd/coreui/{DesktopServicesPriv,CoreTypes,CoreGlyphs}.car` (only `GLYPHS=apple` installs Apple's); they draw a fallback when a file is missing |

**What was drawn.**  `pearOS-bsd/glyphs` (now the artwork repository, GPL-3.0) has `artwork/` + `gen_icons.py`: 32 pictures under the same file names as CoreTypes.bundle (`GenericFolderIcon`, `OpenFolderIcon`, `GenericDocumentIcon`,
`GenericApplicationIcon`, `TrashIcon`, `FullTrashIcon`, `UnknownFSObjectIcon`, `GenericNetworkIcon`, `GenericURLIcon`, `AliasBadgeIcon`, `DownloadsFolder`, `DesktopFolderIcon`, `DocumentsFolderIcon`, `HomeFolderIcon`, `LibraryFolderIcon`,
`MovieFolderIcon`, `MusicFolderIcon`, `PicturesFolderIcon`, `PublicFolderIcon`, `ApplicationsFolderIcon`, `SitesFolderIcon`, `UsersFolderIcon`, `SystemFolderIcon` ...).  The format IconServices reads for them is `icns`
(PNG renditions 16 ... 1024 px; the container is public, `artwork/icns.py` is our writer; nothing is copied from the system's files).  The ink sits where the system's pictures put it (measured: folder 18..1012 x 126..918 of 1024,
page 128..896 x 2..994), so the page composition of the agent (page + type background + glyph) finds the page where it expects it.  The shapes are our drawings; the symbols on the special folders are our glyphs.
**Wiring**: `iso/build.sh` makes the icns with `gen_icons.py` (needs py-cairo + py-numpy on the build machine, installed by `pkg` if missing) into `/usr/share/pearos/icons/CoreTypes/`; `wsbsd_macdeps` links each over the file of the same name in
the tmpfs copy of `CoreTypes.bundle/Contents/Resources` at boot.  All other icns files and the Assets.car of that bundle still come from the user's Mac.

**Tested on the GPU VM (2026-12-05, ISO 16 `dp.iso`, our `CoreGlyphs.car` + our icns linked over the Mac's by hand exactly as `wsbsd_macdeps` does, `iconservicesagent` of IconServices 336a11b nullfs-mounted).**
The desktop (folders, text, csv, zip pages), the Finder windows (icon, list, column, gallery views: Folder1/Folder2, text pages), the sidebar and toolbar symbols, and the Dock (Downloads folder, Trash) show our pictures; the menus are unchanged.
Pixel difference of the Finder scenes, before (Mac's pictures and glyphs) -> after (ours), % of pixels that differ by more than 24 levels, masked clock/FPS corner; the run-to-run noise of two identical captures is 0.00 - 0.08 %:
desktop 0.88, icon view 1.76, list 1.45, column 1.25, gallery 1.59.  (Captures: `apps/finder-cocoa/test/ref/capture-pear.sh`, ONLY="01-desktop 02-window-icon ...".)
Found on the way: (1) a type that declares its own icon file (Trash `com.apple.trash-empty`, Downloads) was drawn by the framework's compiled-in picture, so the icns replacement did not show in the Dock: IconServices agent 336a11b now shows the declared file first
(needs the next ISO); (2) after restarting `iconservicesd`/the agent the Finder must be restarted too (its XPC connection is dead, no icons); (3) `capture-pear.sh` reboots the VM whenever its first probe fails (a VM left in the Dark theme by the last run does that), which throws a hand deployment away:
set `theme light`, deploy, restart agent + Dock + Finder (in that order), then capture.
Still the Mac's: the text/archive page backgrounds (`txt-fill`, `ArchiveBackground`, CoreTypes `Assets.car`), PDF has no glyph on its page (blank page, as before), Mac/iPhone/display pictures and the Sidebar template icns: they come from the user's Mac cache disk.

**Apple files removed from the repositories (2026-12-05, `git rm`; history still has them, rewriting it needs the owner's explicit OK).**  CoreUI: `assets/Aqua.car`, `assets/DarkAqua.car`, `assets/DesktopServicesPriv.car`,
`assets/CoreTypes-Info.plist`, `assets/name_aliases.strings`, `assets/test/*` (bvg and Deepmap samples cut from Apple's catalogues) and all of `catalogs/` (70 extracted `.car` files).  `CoreUI/test_car.c` now tests the reader against our own
`assets/CoreGlyphs.car`; the checks against Aqua.car / DarkAqua.car run only when `CAR_TEST_AQUA_DIR` points at files from a Mac.

## Dock icons that stay flat squares or a "?" (ISO 25, 2026-12-10)

Symptom (ISO 25 boot test, `boot25/after-login-1.png`, before any e2e run): the Dock tiles of Messages, Maps, FaceTime and Phone were flat coloured squares without glyph, the Preview tile (started later) the
generic "?" document.  ISO 24 drew them right.  Not a code regression of the ISO 24 -> 25 changes: WindowServer/SkyLight only changed the alpha of render windows (`wswins` of the bad boot shows alpha 1.00 for
every Dock window), and 12 fresh boots of the same ISO 25 (`dv4.iso`, same cache disk, also with the host page cache dropped, a VNC picture at login, a CPU stress of 16 busy loops) gave identical, correct Docks.

Cause, caught on the GPU VM in the first boot made with the host disk busy (two `dd oflag=direct` writers, page cache dropped; this is what the laptop looked like right after the ISO build):
`iconservicesagent` died during the boot (`/var/log/messages`: `darwinator: iconservicesagent[N] ... wl sync ... error 4 (entry 0)`, then `exited on signal 4`: the workloop wait returned EINTR for a real pending
signal and libdispatch aborted; what sent the signal is not known), launchd started a new agent, and every request that the dead one had in flight failed.  The client library answers a failed
`getCGImageForImageDescriptor:completion:` with a **placeholder image** (the generic "?" document) as if it were the icon; the Dock took it for the icon and kept it for good.  After the Dock was restarted the same
agent drew everything right.  (The flat squares of ISO 25 are the same class, a placeholder that the client made for a failed request; they were not reproduced as such.)

Reproduced at will: `rm store.index; pkill -x Dock; sleep 4; pkill -9 iconservicesagent` on the VM: every tile is "?" and stays so; no agent is started again although the Dock asks every 4 s, because the
IconServices connection of that process is dead for good (`ISIconManager` keeps it; this is the "restart the Finder after the agent" note of section "Who needs which Apple file" and the wedge of the IconServices README).

Fix (apps `dock-cocoa`, branch glass/dockicons): `DockIcons.m` asks with `getImageForImageDescriptor:completion:` (an `IFImage`; on failure it gives nil, and the placeholder flag is checked too) so the Dock's existing retry
takes over; `DockIconsFailed()` ends the Dock with a failure status when 20 s pass with failures and no answer (launchd's KeepAlive `SuccessfulExit false` starts a new Dock, whose first request makes launchd start a new
agent), at most 3 times per boot (`/tmp/dock-icon-restarts`).  Checked on the VM with the kill above: the Dock restarted itself and all tiles came right.

Open: why the agent got a signal during that boot (darwinator workloop emulation, `syscalls_event.c` `darwin_wl_sync`); the Finder has the same weakness (its desktop and sidebar icons) and no restart rule yet; a request that
died with the agent can still hit an app other than the Dock the same way.

Again on ISO 36 (2026-12-17, one boot of the e2e VM, `~/.pear/glass/tabfix/pics/full-p-now.png`): Messages, Maps, FaceTime and Phone flat squares (one or two colours; Maps a blue shape) and a "?" tile, kept for good, although the agent had NOT died
(same pid since the boot).  The tiles were real images served from `store.index` (`IFCacheImage`, `placeholder 0`), so the Dock's placeholder rule did not see them: the recipe (`generateImageReturningRecordIdentifiers:`) had drawn only the asset catalog's
background, the glyph layers did not load that once, and the agent stored the picture.  Evidence: moving `store.index` away and restarting the agent and the Dock gave the right icons at once (same ISO, same fonts and glyph catalogue), so no file of the
image is wrong; the poisoned index had 17 Dock entries all with the Launch Services sequence 913, the same as a good one.  Not caused by the ISO 34 -> 36 content: the tree diff of the two ISOs (7z listing) has no changed IconServices, CoreUI, Dock or
app-resource file (changed: darwinator.ko, launchd, wsbridge, WindowServer, lsd, usernoted, powerd, SystemUIServer, glyphs catalogue, wsbsd_macdeps (Fonts -R), the assistant apps), and 8 fresh boots of the ISO 36 (the e2e harness's own `vmboot.sh`, key
after 200 s, also with 16 busy loops, page cache dropped with two direct writers, lsd stopped / killed with the requests in flight) all had a right Dock: the failure is a rare race.  Not reproduced; `lsd` of ISO 36 dies at the session start in about half
of the boots (SIGABRT or SIGBUS, restarted by launchd, ControlCenter / WindowManager die at the same second with SIGILL at the same address) with a right Dock, so that is a separate defect, not the cause here.
Fix (IconServices `agent/main.m`, main 6be0902): an `ISBundleIcon` whose recipe image has fewer than 40 distinct colours at 64 x 64 (the Dock's real icons have 74 to 838) is asked for twice more (0.4 s apart), then replaced by the bundle's own icns (a whole
icon: Maps' `AppIcon.icns` is the full compass icon); the flat square is kept only when there is nothing else.  `/tmp/iconservicesagent.flat-test` makes the first three checks of the agent answer "flat" (test aid; with it the Finder tile came from its icns).
Checked on a private ISO 36 VM: all 17 Dock bundle icons pass (74 to 838 colours), the forced path logs `asking again (1)`, `(2)`, `still flat: the bundle's icns`.

e2e on the fixed Dock (fresh ISO 25 boot, Dock over the ISO's by nullfs, `one.sh`): s01 15/15, s02 6/7 (Cmd-A), s03-s09 all pass (s08 7/7), s10 1/3, s11 5/5, s12 4/6, s13 3/4, s36 18/23.  The
Finder died in s10 on that boot (a first Finder had also died at start: `HIServices RegisterApplication` abort in `/tmp/finder-crash.txt`), and s10 gives the same 1/3 with the ISO's own Dock on the same boot (two runs
each), so these failures are not from the Dock change; the later ones (s12, s13, s36) follow the dead Finder.  Not compared with a second fresh boot of the stock ISO.

