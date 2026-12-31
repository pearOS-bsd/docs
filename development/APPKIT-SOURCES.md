# AppKit: which source covers what the target applications use

Measured 2026-12-29 against TextEdit, Preview, Stickies and Finder of macOS 26.7.2 (x86_64 slices). Measurement
only, nothing was ported.

**Name and body coverage is not behaviour.** "Real body" means the method exists and is neither empty, a constant
return, nor a "not implemented" report. Nothing here says it does what Apple's method does.

## Sources

| source | version | form | licence |
|---|---|---|---|
| ours: `AppKit/decompiled/src`, `UIFoundation/src` | `9ce6602`, `b3d78b2` | source | BSD-2-Clause |
| Reef `AppKit` (`reef-frameworks/upstream`) | `original-f3c1807` | Mach-O binary with full symbols | BSD-3-Clause |
| [darling-cocotron](https://github.com/darlinghq/darling-cocotron) | `a461a11` (2026-12) | source | mixed MIT and GPL-3, per file |
| darling-cocotron, end of 2025 | `29720ec` | source | mixed, non-GPL files counted |
| [GNUstep gui](https://github.com/gnustep/libs-gui) | `3a700c8` | source | LGPL (read only, not in the union) |

## How it was counted

* **Demand** comes from every Mach-O file and nib in the four bundles. Classes are the imported classes, the Swift
  `So` types and the classes named in nibs, plus their superclasses. A (class, method) pair is a method that Apple's
  class implements and whose selector appears in the application's `__objc_methname`.
* Apple's classes, methods and superclasses come from the runtime with AppKit and UIFoundation loaded (`dump.m`).
* A source provides a pair when the class, or a superclass of it, implements the selector.
* Source trees are parsed (methods, `@property` synthesis, top level functions and data). Reef is read with
  `llvm-nm` and `llvm-objdump`.
* "cocotron non-GPL" drops every file with a GPL or LGPL header. It still counts files with no licence header.

Limits. A selector name does not say which class the application sends it to, so the pairs overstate what is
needed. Private classes that AppKit creates by itself are not in the demand. Code that the applications reach
through private frameworks (Finder through DesktopServices and others) is not counted. The body classification is a
heuristic. The "Swift symbols" count is 2 (both TextEdit, both in ours).

## Demand

| app | classes | (class, method) | C functions and constants |
|---|---|---|---|
| Stickies | 67 | 666 | 15 |
| TextEdit | 83 | 1,134 | 63 |
| Preview | 143 | 3,823 | 92 |
| Finder | 183 | 5,663 | 226 |
| all four | 203 | 6,790 | 324 |

## Coverage

"Union" is ours + Reef + cocotron non-GPL, the sources that can go into the tree with only their notices.

Classes present:

| app | cocotron | cocotron non-GPL | ours | Reef | GNUstep | union |
|---|---|---|---|---|---|---|
| Stickies | 93 % | 85 % | 72 % | 93 % | 96 % | 96 % |
| TextEdit | 86 % | 78 % | 76 % | 95 % | 94 % | 98 % |
| Preview | 91 % | 76 % | 79 % | 94 % | 92 % | 96 % |
| Finder | 84 % | 68 % | 71 % | 84 % | 81 % | 87 % |
| all four | 83 % | 67 % | 71 % | 84 % | 78 % | 88 % |

(class, method) pairs with a real body:

| app | cocotron | cocotron non-GPL | non-GPL, end of 2025 | ours | Reef | GNUstep | union |
|---|---|---|---|---|---|---|---|
| Stickies | 75 % | 72 % | 67 % | 43 % | 75 % | 77 % | 85 % |
| TextEdit | 65 % | 63 % | 59 % | 40 % | 70 % | 69 % | 81 % |
| Preview | 67 % | 63 % | 50 % | 30 % | 66 % | 61 % | 74 % |
| Finder | 60 % | 55 % | 43 % | 25 % | 62 % | 55 % | 70 % |
| all four | 60 % | 55 % | 43 % | 25 % | 62 % | 54 % | 70 % |

Pairs over all four: ours + cocotron non-GPL 61 %, ours + Reef 63 %, the union 70 %.

C functions and constants (not stubs):

| app | cocotron non-GPL | ours | Reef | GNUstep | union |
|---|---|---|---|---|---|
| Stickies | 67 % | 100 % | 100 % | 87 % | 100 % |
| TextEdit | 21 % | 100 % | 63 % | 87 % | 100 % |
| Preview | 74 % | 92 % | 90 % | 62 % | 98 % |
| Finder | 75 % | 92 % | 81 % | 58 % | 96 % |
| all four | 65 % | 93 % | 78 % | 62 % | 97 % |

Whole AppKit and UIFoundation of the Mac (2,728 classes, 68,613 methods on them):

| source | Apple classes | Apple methods with a real body |
|---|---|---|
| cocotron | 370 (14 %) | 6,769 (10 %) |
| cocotron non-GPL | 253 (9 %) | 5,863 (9 %) |
| ours | 254 (9 %) | 3,307 (5 %) |
| Reef | 283 (10 %) | 6,510 (9 %) |
| GNUstep | 260 (10 %) | 5,883 (9 %) |
| union | 376 (14 %) | 8,723 (13 %) |

## What nobody has

2,031 of the 6,790 pairs have no real body in the union. Demanded classes absent from the union:

`NSBannerView`, `NSBrowserColumnViewController`, `NSGlassView`, `NSImmediateActionGestureRecognizer`,
`NSLabelView`, `NSLabelViewCell`, `NSMenuItemCell` (cocotron has it in a GPL file), `NSNavBannerView`,
`NSNavSharedServerController`, `NSRemoteFinderOpenPanel`, `NSRemoteFinderSavePanel`, `NSRemoteOpenPanel`,
`NSRemoteSavePanel`, `NSScreenBackgroundView`, `NSServicesImportFromDevicePasteboardInfo`, `NSTextFinder`,
`NSTitlebarSeparatorView`, `NSTouchDevice`, `_NSAppleMenu`, `_NSBrowserColumnView`,
`_NSBrowserTableColumnViewController`, `_NSCollectionViewCore`, `_NSQuickActionProvider`,
`_NSQuickActionValidator`, `_NSWindowDesktopIconRectInfo`.

The largest gaps (needed, union has): `NSRemoteSavePanel` 96/16, `NSWindow` 300/231, `NSCell` 177/111,
`NSTextView` 267/202, `NSMenuItem` 127/70, `NSView` 263/207, `NSResponder` 87/33, `NSTableView` 190/136,
`NSMenu` 114/64, `NSCollectionView` 138/91. Per class numbers: `tools/appkit-sources/classes.tsv`.

## Licences of darling-cocotron

The repository `LICENSE` is MIT, but the headers differ. Files by header:

| directory | MIT | GPL-3 | copyright line only | no header |
|---|---|---|---|---|
| AppKit | 553 | 234 | 118 | 150 |
| CoreGraphics | 90 | 95 | 25 | 63 |
| Onyx2D | 133 | 10 | 7 | 59 |
| QuartzCore | 0 | 78 | 4 | 61 |
| CoreData | 27 | 25 | 3 | 39 |

Check the header of each file before taking it. Many MIT files now use the `NS_EXTRA` macros (instance layout of
the old 32 bit ABI), whose headers are GPL-3 (`QuartzCore/LegacyIvarLayout.h`, darling-foundation
`NSLegacyIvarAccess.h`). On the 64 bit ABI they expand to plain ivar access, so our own header of a few lines
replaces them. 100 AppKit `.m` files use them, 72 of them MIT. Files with no header stay out until their licence is established
(see [UPSTREAM-INTEGRATION.md](UPSTREAM-INTEGRATION.md)).

## Compile trial

Four classes that the applications need and ours lacks, compiled with `clang -fsyntax-only` for x86_64 against the
macOS 26 SDK (`trial.py`). "Ours" means our header replaces cocotron's wherever we have one.

| class | cocotron headers | our headers | what fails with ours |
|---|---|---|---|
| `NSSegmentItem` | 0 errors | 3 | constant `NSCenterTextAlignment` not declared |
| `NSMenuItemCell` | 0 | 2 | a type, and the superclass ivar `_controlView` |
| `NSGlassEffectView` | 0 | 3 | `APPKIT_EXPORT`, protocol `NSAnimatablePropertyContainer` |
| `NSSplitViewItemAccessoryViewController` | 0 | 3 | `NSLayoutConstraint` |

The layouts fit with small changes. The one structural problem is direct access to a superclass ivar by name.
`NSMenuItemCell` and the GPL legacy ivar headers were used only to measure. Not tested: linking, running, and
private selectors that a cocotron subclass expects from its cocotron superclass.

## Foundation and CoreGraphics (points 13 and 14)

darling-cocotron has no Foundation. Darling's is [darling-foundation](https://github.com/darlinghq/darling-foundation)
(`dbdd9ed`), LGPL-2.1 as a whole. Imports of the four applications, names only:

| Foundation (85 classes, 82 functions and constants) | classes | functions and constants |
|---|---|---|
| darling-foundation | 76 | 79 |
| darling-foundation, files without an LGPL header | 55 | 47 |
| ours (`Foundation`) | 50 | 38 (plus 31 stubs) |
| Reef Foundation and CoreFoundation | 82 | 79 |

| CoreGraphics (282 functions and constants) | defined |
|---|---|
| cocotron CoreGraphics and Onyx2D | 259 (plus 7 stubs) |
| cocotron non-GPL | 227 (plus 3 stubs) |
| Reef | 229 |
| ours (`CoreGraphics`) | 193 |

The CoreGraphics of cocotron is its own renderer (Onyx2D). Ours is compared with Apple's output line by line, which
cocotron's is not ([COREGRAPHICS-PARITY.md](COREGRAPHICS-PARITY.md)).

## PureDarwin

Added 2026-12-29: [PureDarwin](https://github.com/PureDarwin/PureDarwin) `b2385bf`, `src/Frameworks`. Its AppKit,
CoreGraphics, Onyx2D and QuartzCore are Cocotron as carried by ravynOS, completed by PureDarwin. Same method and
demand as above. "MIT/BSD" keeps only MIT files and files offered as "MPL-2.0 OR BSD-2-Clause".

(class, method) pairs with a real body:

| app | ours | cocotron non-GPL | PureDarwin | PureDarwin MIT/BSD | ours + cocotron | ours + PureDarwin MIT/BSD | ours + both | ours + both + Reef |
|---|---|---|---|---|---|---|---|---|
| Stickies | 43 % | 72 % | 71 % | 69 % | 78 % | 75 % | 81 % | 85 % |
| TextEdit | 40 % | 63 % | 65 % | 63 % | 72 % | 71 % | 76 % | 82 % |
| Preview | 30 % | 63 % | 62 % | 60 % | 68 % | 64 % | 70 % | 75 % |
| Finder | 25 % | 55 % | 56 % | 54 % | 60 % | 58 % | 64 % | 71 % |
| all four | 25 % | 55 % | 56 % | 54 % | 61 % | 58 % | 64 % | 71 % |

Classes present and C functions and constants (PureDarwin MIT/BSD against cocotron non-GPL):

| app | classes | cocotron | functions and constants | cocotron |
|---|---|---|---|---|
| Stickies | 90 % | 85 % | 100 % | 67 % |
| TextEdit | 89 % | 78 % | 92 % | 21 % |
| Preview | 86 % | 76 % | 77 % | 74 % |
| Finder | 77 % | 68 % | 56 % | 75 % |
| all four | 76 % | 67 % | 65 % | 65 % |

Licences by file header (`.h .m .c`):

| framework | MIT | MPL-2.0 OR BSD-2 | MPL-2.0 only | Apache-2.0 | copyright line only | no header |
|---|---|---|---|---|---|---|
| AppKit | 450 | 106 | 20 | 0 | 16 | 61 |
| Foundation | 3 | 47 | 207 | 0 | 0 | 8 |
| CoreFoundation | 0 | 7 | 5 | 188 | 10 | 7 |
| CoreGraphics | 52 | 4 | 2 | 0 | 0 | 9 |
| CoreText | 6 | 24 | 0 | 0 | 0 | 0 |
| QuartzCore | 12 | 21 | 0 | 0 | 0 | 52 |
| Onyx2D | 132 | 6 | 0 | 0 | 1 | 59 |

No GPL or LGPL header in these directories. `NOTICE` names Cocotron (MIT) through ravynOS as the base of AppKit,
CoreGraphics, Onyx2D, CoreText and CoreData, and says the licence of a file is the one stated in the file.

Foundation and CoreGraphics by names (all licences): PureDarwin Foundation with CoreFoundation has 79 of 85
classes and 67 of 82 functions and constants (7 stubs), but most of that Foundation is MPL-2.0 only. CoreGraphics
with Onyx2D defines 213 of 282 (7 stubs).

Verdict: for AppKit it is as good as cocotron in method bodies and better in classes and constants, with no GPL
files. The two differ: together with ours they give 64 % against 61 % (cocotron) and 58 % (PureDarwin). Use both,
PureDarwin first where both have a class. With Reef it adds 1 point to the old union (70 % to 71 %).

## Recommendation

1. Keep our AppKit as the tree. Its constants, C functions, text storage, paragraph styles and view drawing are the
   only parts compared with Apple's.
2. Fill the missing classes and methods from **PureDarwin's and darling-cocotron's MIT/BSD files first**. It is source, it compiles, and
   it needs a few lines of change per class. This replaces step 3 of the earlier plan (decompile Reef for the
   skeleton): Reef covers about as much, but is a binary.
3. Decompile Reef only for what cocotron non-GPL lacks and Reef has (the union is 9 points above ours + cocotron).
4. Take behaviour, and the 2,031 pairs nobody has, from Apple's AppKit, in the order Stickies, TextEdit, Preview,
   Finder.
5. Do not take AppKit code from GNUstep. It adds nothing that the licence makes easier.
6. Foundation: the best source by names is Reef or darling-foundation (LGPL). CoreGraphics: keep ours. Cocotron
   non-GPL is a reference for the 36 names it has that ours lacks.

## Ours on 2026-12-30

Same method and demand, after the nib loading, bindings and Format menu work: ours has a real body for 1,875 of the
6,790 pairs (28 %, was 25 %): Stickies 47 %, TextEdit 44 %, Preview 32 %, Finder 28 %.

What that work changed, checked with programs that run against Apple's AppKit and against ours:

- `test/nib_probe.m` on TextEdit's four compiled nibs: check boxes, radio buttons, text fields, pop-ups, tab views and
  bindings are read as Apple reads them. Left different: the two encoding pop-ups (Apple has a separator item more) and
  one empty pop-up (Apple selects index 0, ours -1).
- `test/font_probe.m`: the Format menu actions (font traits, size, underline, alignment) give the same attributes.
- On a VM: TextEdit's Settings window shows and writes its preferences, Stickies shows its sample notes and its own
  window buttons, Bold and Underline work from the keyboard.

Later the same day: Auto Layout, the find bar, rulers and printing. Real body for 1,936 of the 6,790 pairs (29 %):
Stickies 48 %, TextEdit 45 %, Preview 33 %, Finder 28 %. Programs run against Apple's AppKit (macOS 26) and ours:

- `test/constraint_probe.m` (anchors, visual format, fitting size, content sizes by control size): equal.
- `test/find_probe.m`, `test/ruler_probe.m`: equal except the clip view frame (ours is made shorter, Apple insets it).
- `test/print_probe.m` (printing to a PDF file, pagination): equal on macOS and run on pearOS with the same output.
- On a VM: TextEdit's Settings window is laid out by its constraints, the find bar finds, the ruler shows and its
  markers drag, a TextEdit page is printed to PDF (with the save panel bypassed, see below).

Open: paragraph alignment and indents move the caret but the drawn text stays at the left (text drawing path); the print
and save panels did not appear on the test image (the panel service did not start there); no printers, no vertical
ruler, ruler accessory has the alignment buttons only. Emoji are boxes on images without the fonts repository's
`Apple Color Emoji.ttc` (not an AppKit matter).

## Reproducing

`dump.m`, `apps.py` and `collect.sh` run on a Mac (copy them to `~/akm`). Then on Linux:
`python3 measure.py MACDIR SRCROOT REEF_APPKIT PEAROS_REPOS OUT`. `SRCROOT` holds `cocotron`, `cocotron2025` and
`gnustep-gui`. For PureDarwin set `PUREDARWIN` (checkout) and `PD_LICENCES` (output file), run
`pdlic.py AppKit Foundation CoreFoundation CoreGraphics CoreText QuartzCore Onyx2D`, then `measure-puredarwin.py`
with the arguments of `measure.py`. `fnd.py`, `cgcopy.py`, `lic.py` and `trial.py` use the same directory layout.

## pears, tried 2026-12-31

[pears](https://github.com/Deadly-Signal/pears) `931a831`, MIT, every file with an SPDX line. No Apple header,
comment or resource was seen in the files read; class names, ivar lists and signatures come from the Objective-C
metadata of macOS 26 AppKit. By names it has a real body for 51 % of the pairs of the four applications (ours 29 %,
both 57 %). Names say little: three classes were compiled into our AppKit unchanged and run with
`test/stack_probe.m`.

| class | as it is | taken |
|---|---|---|
| `NSStackView` | wrong constants in its header (distribution gravity areas 0, Apple -1; spacing 0, Apple 8) and calls `NSView` methods we lack | membership code; the layout was rewritten. Equal to macOS 26.7.2 except one rounding by 1 pt (equal centering, vertical) and the x of a hidden view |
| `NSMenuItemCell` | calls `-[NSCell initTextCell:]`, which we lack | shape only, numbers from Apple |
| `NSSegmentedControl` | keeps its segments itself and never asks its cell (`NSSegmentedCell` is a second, separate store); does not compile with our headers | no |

Also checked: the two probes give the same lines on pearOS (dv26 image, our AppKit on `/open`), and TextEdit and
Stickies start and behave as with the previous build.

Verdict: **not wholesale, per method at most**. Read a class as a list of what to implement and a first draft;
measure every behaviour against Apple's before it goes in. Files taken are in `upstream/pears/` of AppKit.

### patches/appkit of pearOS-XNU-Edition

Most are written for its own theme, window server or an older state of our tree. Checked against Apple with
`test/fixes_probe.m`, these name a real defect; they were fixed in our own code (no patch text copied): flipped clip
view (0058), `addSubview:positioned:relativeTo:` (0086), menu autoenabling, delegate and `removeAllItems` (0007,
0009), scroll view `drawsBackground` (0012), accessibility label (0013), dragged types (0014), window `screen:`
initializer (0010), `sidebarWithViewController:` (0030, that method only), `readFromFileWrapper:` (0109), shift and
composed-character selection (0112). Not needed: 0050 (plain `-init` of a control already has a cell). Plausible and
not checked: 0037 (TextKit 1 glyph and character indexes), 0110 (text hit testing with nested and scrolled views),
0038 (view based table rows), 0042 (corner resize). Not for us: the light theme, reference gradients and traffic
light geometry patches.
