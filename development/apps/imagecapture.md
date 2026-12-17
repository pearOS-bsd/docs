# Image Capture (apps/imagecapture, branch feature/imagecapture)

Our `Image Capture.app` (`com.apple.Image_Capture` 8.0 / 1106).  The original is a storyboard application over ImageCaptureCore, ICADevices and Quartz (IKDeviceBrowserView).

Observed on the Mac VM with no camera or scanner: window `Image Capture` 800 x 480 at 123,186, a glass sidebar 240 wide with the sections `DEVICES` and `SHARED` (each with a count badge, 0), the text `No camera or scanner selected.` on the right; menus Image Capture, Edit, View, Window, Help (no File).  Ours: the same window size (800 x 480), sections, text and menu titles; devices come from `ICDeviceBrowser` (local and remote, cameras and scanners: the four keys of the original's browser view); selecting one shows its name.

Differences seen side by side: the original's sidebar floats inset with rounded corners and its title sits right of the sidebar; ours is a flat grey sidebar (it did not turn into glass on the Mac VM although it is a visual effect view) with the title bar over it.  The badge look is approximate.  The menus' items and shortcuts are not read from the original (only the titles of its menu bar), so Edit / View / Window items are the standard ones.

Not done: everything a selected device does (pictures, download, scan, overview, the post-process application control, Settings).  No camera exists on the VM, so none of it could be compared.

Build: `sh build.sh OUT` (links ImageCaptureCore); `--selftest`.  Pictures: `imagecapture-window*.png`, `imagecapture-apple-window-full.png`.
