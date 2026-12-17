# Grapher (apps/grapher, branch feature/grapher)

Our `Grapher.app` (`com.apple.grapher`, 2.8).  Objective-C, ARC, public AppKit.  Build: `sh grapher/build.sh OUTDIR` (macOS, CI workflow `grapher`).  Compared with Apple's on the Mac VM (macOS 26.7.2, vGPU) on 2026-12-17.

## What the original is (measured)

* Launch opens the "New Graph" window (472 x 351): tabs "2D Graph" / "3D Graph", a list of templates (2D: Default, Margins, Classic, Polar, Lin-Log, Log-Log, Polar Log, White), a live preview, Cancel / Choose.  Menu bar while it is open: Grapher, File, Edit, Examples, Window, Help (Format appears with a graph window).  Menu titles and shortcuts were taken from the original's MainMenu nib (parsed with our own NIBArchive reader) and confirmed with System Events (diff of both dumps in `~/.pear/tmp/batch/out2b`).
* Documents are `.gcx` files (bundle `CFBundleDocumentTypes`), written with the old NSArchiver (typedstream) of private classes.  Templates in `Layouts2D.data` are typedstream as well.  We did not decode them.
* I could not make the original open a graph document through the accessibility interface (the Choose click did not take effect), so the layout of its graph window and its equation entry were NOT observed.

## What ours does

* New Graph window of the same layout with the 2D templates Default, Margins, Classic, Polar, Lin-Log, Log-Log and White (each a real grid style, the preview is the real view); Polar Log is left out (its grid is not written); the 3D tab is present and its list is empty, Choose does nothing for 3D.
* A graph window (640 x 512, our own size) with a field where `y=f(x)` is typed: the expression evaluator is ours (+ - * / ^, implicit multiplication, functions sin cos tan asin acos atan sinh cosh tanh exp ln log sqrt abs floor ceil sgn, constants pi and e, |x|).  The curve is drawn live; drag and scroll pan, pinch zooms.  Lin-Log and Log-Log use real log scales.
* The menu bar and the key equivalents as the original's; the Format menu is only present while a graph window is key; no automatic window tabs.

## Not done (disabled in the menus, not faked)

* Open, Save, Save As, Save All, Revert, Export, Open Recent (a disabled "Clear Menu"), the `.gcx` format in both directions, Print, Copy As TIFF/PDF/EPS, Duplicate, the Examples menu (empty, as the original's is before examples are installed), Font/Text items, Settings.
* 3D graphs; parametric, polar, implicit, vector-field and differential-equation definitions; the equation palette, inspector, number formats, arrows and line styles windows (all items of the original's Window menu beyond Minimize/Zoom/Bring All to Front are missing; I did not read the full Window menu of the original with a graph open).
* Layout of the graph window and the equation entry compared with the original: not possible (see above).

## Verified

* CI builds on macOS (success for the first draft; later commits not yet seen when this was written) and clang on the Mac VM: builds, launches, shows New Graph, Choose opens the graph window with a clipped polar grid and the curve (pictures `grapher-chooser.png`, `grapher-graph.png`; the polar chooser picture predates a fix that clips the preview and removes the doubled labels, not re-run).
