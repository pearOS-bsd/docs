# Our own windows and texts: no Apple nib, storyboard or loctable at run time (2026-12-19)

Owner decision 2026-12-18 ("extrase si refacute"): the apps must not depend on Apple's nib / storyboard / loctable files at run time.  What a nib describes is extracted **as data** (geometry, controls, classes, texts as shown, fonts, key equivalents, picture names), measured on macOS 26.7.2 by walking the live view tree, and rebuilt as our own: a layout file kept in the app (`apps/<app>/layout/*.json`, BSD-2-Clause, a fact about a layout, not Apple's nib) built into windows by `apps/common/PearLayout.h`; the English texts are our own `Resources/en.lproj/*.strings` written from the observed wording.  Nothing of Apple is copied: pictures are SF Symbol names, no nib, no image.  Dev switch `PEAR_APPLE_RESOURCES=1` loads Apple's nib / loctable for comparison; the default is off.  No code was decompiled: the nib is decoded by AppKit itself on the Mac VM.

## Tools (`apps/layouttool`, apps main)

| tool | job |
|---|---|
| `layouttool walk BUNDLE OUTDIR [NIB...]` | loads each nib with a dummy File's Owner, shows the windows invisibly (alpha 0) so that auto layout runs, writes the live tree: class, frame, designed frame (before layout), texts, fonts, alignment, target / action names, key equivalents, buttons' type, images by name (the symbol AppKit reports), segments, matrices, boxes, stack views, bindings, constraints, tool tips, accessibility labels |
| `layouttool/finish.py` | raw walk to the committed `layout/*.json` (ids by content, drops bookkeeping, SF Symbol per picture, designer's frame where Apple's code positions a row) |
| `layouttool build` | builds a layout file with PearLayout and dumps it (round trip) |
| `layouttool strings-from` + `gen-keys.py` + `gen-strings.py` | the English text of the keys an app's source uses, written to `Resources/en.lproj/<Table>.strings` |
| `common/PearLayout.h` | `PearLayoutLoad(name)`, `PearLayoutWindow(file, id, target)`, `PearLayoutObject(file, id, target)` (buttons, labels, fields, secure fields, image views, progress, pop-ups, segmented controls, matrices, boxes, stack views), `PearDumpTree(window)` (env `PEAR_DUMP_TREE=FILE`) |
| `common/PearApple.h` | `PearAppleResources()`: env `PEAR_APPLE_RESOURCES=1`; `SystemNib.h` (`PearSystemNib`) and `SystemBundle.h` (`PearBundleString`) read Apple's nib / loctable only then; `PearBundleString` reads the app's own table first |
| `layouttool/compare-tree.py` | our window (default) against the window of Apple's nib (`PEAR_APPLE_RESOURCES=1`), every view within a tolerance (1 point) |

Mac VM procedure: `macvm-turn` session (one job per turn, TCC granted in the prelude, `tccd.system` kicked), the sources sent by tar, a step per request: build, `walk`, run each app twice with `PEAR_DUMP_TREE`, screenshots, compare on the laptop.

## Inventory: what each app read from Apple at run time (before this work) and what it reads now

Sizes are those of the files in the bundle on macOS 26.7.2 (KB), only the files the app touches.

| app | nib / storyboard | loctable strings | pictures | now |
|---|---|---|---|---|
| bluetoothuiserver | JustWorks 14, NumericComparison 15, InsecureDevice 12, Passkey 26 (67) | none used | BluetoothIcon.png 657, Bluetooth.tiff 17 (via the nibs) | `layout/BluetoothUIServer.json` 6 windows; SF Symbol; nothing read |
| captivenetworkassistant | CNAWindowController 12 | Localizable 133 (20 keys) | lock image (AppKit) | `layout/CNAWindowController.json`; `Resources/en.lproj` 20 keys |
| universalaccessauthwarn | SecurityWarning 22 | Localizable 60 (9 keys) | NSSecurity (AppKit), UniversalAccessPref.icns 1203 (badge, via the nib) | `layout/SecurityWarning.json` 1 window + 4 items; 9 keys; SF Symbols |
| netauthagent | AuthDialog 20, VolumePassword 12 | Localizable 292 (42 keys) | AFPClient.icns 46 (alert icon + nib) | `layout/NetAuthAgent.json` 2 windows; 42 keys; the alert icon is Apple artwork read only when the bundle is there |
| bluetoothsetupassistant | MainWindowController (3 windows + 1 item) | not used | AppIcon.icns 870 (nib) | `layout/BluetoothSetupAssistant.json` 3 windows + 1 item; SF Symbol |
| applediagnostics | none | Localizable 64 (4 keys) | AppIcon / Assets.car 1874 | 4 keys in `Resources/en.lproj`; icon unchanged (Apple artwork, dev disk) |
| enhancedlogging | none | Localizable 235 (6 keys) | Assets.car 1626 | 6 keys; icon unchanged |
| stagemanageronboarding | none | Localizable 19 (4 keys) | StageManager_{LT,DK}.ca packages (~20) | 4 keys; the CALayer packages are Apple artwork, read only when present (fallback symbol) |
| workoutalert | none | WorkoutAlertMac 9 (3 keys) | Assets.car 20 (icon) | 3 keys; icon unchanged |
| screencaptureui | none loaded | Localizable 94 (38 keys) | Assets.car 520 | 38 keys |
| addprinter | none loaded | Localizable 195 (3 keys) | Printer.icns | 3 keys |
| weather menu | none | Localizable 9 (1 key) | AppIcon 52 | 1 key |
| kerberosmenuextra | none | Localizable 24 (3 keys) | black / greyKeyTemplate.tiff 9 | 3 keys; the key pictures are Apple artwork read when present |
| problemreporter | none loaded | Localizable 108 (7 keys) | CoreTypes AlertCautionBadgeIcon.icns | 7 keys; badge icon unchanged |
| unmountassistantagent | none loaded | Localizable 214 (13 keys) | none | 13 keys |
| wifiagent | none loaded | Localizable 400 (3 keys) | none | 3 keys |
| passwords/menu, automatorstub, widgetkitsimulator, coreservicesuiagent | none | none | icon of a system app / caution badge | unchanged: Apple artwork, dev disk only, symbol fallback |
| hanjatool, setupassistant, ksa, continuitycaptureonboarding, cinematicframingonboarding, pearscriptutility, loginwindow | none | none at run time (English texts already in the source) | none | unchanged |
| finder-cocoa, controlcenter-cocoa (CoreGlyphs.car), textedit-mac (AppKit's NSTextRulerAccessory.nib) | framework / platform resources | none | symbol art | out of scope here: platform, not an app's own window |

## Result on the Mac VM (our window against the Apple nib window, view frames in window coordinates)

| window | differences > 1 point |
|---|---|
| BluetoothUIServer justworks, compare, passkey, keyboard, pair, insecure | 0 (6 windows) |
| universalAccessAuthWarn accessibility (149 high), remotedesktop (197 high) | 0 |
| NetAuthAgent volume | 0 |
| BluetoothSetupAssistant main | 1: the inner box's content view (ours 482 x 363 at (207, 52), nib 484 x 365 at (206, 51)); the nib's placeholder title is cleared on purpose |
| Captive Network Assistant | 2: the web view's top edge (ours 40 above the bottom, the nib run 37 because the nib mode reads the unlaid-out bar height) |
| NetAuthAgent auth | 10 by construction: Apple's nib leaves the state-dependent rows unresolved at y = 0 without Apple's code (auto layout); ours uses the designer's frames |

## What still reads Apple resources, and why

* Dev comparison only: `PEAR_APPLE_RESOURCES=1`.
* Pictures that are Apple's artwork (app icons, `Assets.car`, the Stage Manager CALayer packages, key templates, caution badge): read when the bundle is on the dev disk, each with a fallback; not extracted (rule: no Apple image in a repository).
* Other apps' icons (widgetkitsimulator, passwords menu): the icon of a different app is the user's data on the machine.
* Platform resources of frameworks (CoreGlyphs.car, AppKit's ruler nib): part of the framework layer, not of an app.
* Not done: the nibs of apps that only list them (screencaptureui, addprinter, problemreporter, unmountassistantagent: they draw their own windows from measured frames already); the auto layout constraints are recorded in the raw walks but our builder uses absolute frames (the dynamic rows of the five apps are written as code: address centring, label widths, the security warning's column).
* Texts: only the keys the app's source uses were extracted; Apple's tables are read only with the dev switch.
