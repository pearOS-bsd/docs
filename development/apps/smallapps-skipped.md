# Small applications not written (2026-12-17)

* **Game Center** (`com.apple.gamecenter`, `LSUIElement`): the executable is an application delegate with only `applicationWillFinishLaunching:` and a link to the private GameCenterFoundation; no window or menu shown on the Mac VM.  Nothing visible to copy.
* **Batteries** (`com.apple.Batteries`, hidden): a SwiftUI / UIKit (Mac Catalyst) application linked to the iOS support frameworks; on the Mac VM it opens a 1024 x 705 window with nothing in it.  Not AppKit and no behaviour to reproduce (we have no complete open SwiftUI/UIKit).
* **DiskImageMounter**: done by another agent (apps `feature/diskimagemounter`).
