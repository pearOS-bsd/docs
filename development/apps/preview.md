# Preview (apps/preview-cocoa/mac)

Original: com.apple.Preview 11.0 (1113.5.3). Measured on the Mac VM (vGPU, 2026-12-18) with a PDF and a PNG open.

## Measured
* Window 960 x 655 at (4,34), toolbar, thumbnail sidebar (collapsed at first launch), title and subtitle, all 8 menus. Preferences seen: `PVPDFLastSidebarWidth` 205 and `NSToolbar Configuration CommonToolbar_v5.1`.

## Ours
Frame, title and subtitle, toolbar layout and menu titles match; a second duplicate window found on the first build is fixed, a single window opens now. The BSD build (`main.m`) is untouched: the Mac build lives in `apps/preview-cocoa/mac`.

## Written
Open, zoom, view modes, rotate, find, go to page, thumbnails, share, print, copy.

## Not written (items disabled)
Save/export, markup, forms, inspector, crop, redact, signatures, tabs, import, screenshots, soft proof. Document types: PDF and images only (the original declares 48).

## Not verified
Toolbar glyphs differ slightly. Menu items were checked by title and key only, not by clicking through them. Not run on pearOS (the BSD build runs there already).
