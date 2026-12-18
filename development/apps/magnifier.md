# Magnifier (apps/magnifier)

Original: /System/Applications/Utilities/Magnifier.app, com.apple.Magnifier 1.0 (1). Measured on the Mac VM (vGPU, no camera, 2026-12-18).

## Measured
* Window 900 x 450 at (190,155), title "Untitled"; sidebar with a "Live" tile and a round capture button; inspector toggle at the right of the toolbar; content: camera glyph with "No cameras found".
* Menus: Magnifier, File, Edit, View (tabs, Reader, zoom, pan, capture, items), Camera, Image (brightness, contrast, 8 colour filters, defaults), Window, Help. Document type com.apple.magnifier.document.

## Ours
Same window, sidebar, toolbar and menus (MenuSpecData.h from the dump). Cameras come from AVFoundation, looked up off the main thread; none means "No cameras found".

## Not written
Capture, brightness/contrast and filters, detection mode, documents (items disabled). The live-camera path is not verified (the VM has no camera).
