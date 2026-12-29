# Photos

Source: `apps/photos`. Bundle id `com.apple.Photos`, version 11.0. AppKit.

## The original

A 1200 x 699 window: 208 point sidebar (Library, Collections, Pinned, Albums, Utilities, Projects), a Years / Months / All Photos control and search. Empty, it shows "Welcome to Photos".

## Ours

Same window, sidebar, toolbar, menus and empty state. The library is `~/Pictures/Photos Library.photoslibrary` (`PHOTOS_LIBRARY` moves it): `database/Photos.sqlite` with tables named `ZASSET`, `ZGENERICALBUM`, `Z_28ASSETS`; `originals/<0-F>/<UUID>.<ext>`; `resources/derivatives/`. Import reads the EXIF date. Thumbnails, viewer, favourites, delete and search work.

The tables hold only the columns we fill, so Apple's Photos and ours probably cannot open each other's libraries (not tested).

Missing: memories, people, places, iCloud, editing, slideshow, export, metadata, RAW, Live Photos, video. Albums are written but not tested.

## Apple's Photos on pearOS (2026-12-29, dv26 VM)

Starts and shows "What's New in Photos". It aborted before with PhotoFoundation's assertion "failed to choose pixel format": `CGLChoosePixelFormat` answered 10015 because CGL opens its renderers as `OpenGL.framework/Resources/<name>.bundle/<name>`, those files are in the shared cache under `Versions/A/Resources`, and the image had a real `Resources` directory instead of the Mac's link. iso's `wsbsd_macdeps` now makes the link; Apple's software renderer (0x20400) then works. An accelerated pixel format is still refused (no OpenGL driver for the GPU).

After "Get Started" it reports that the library could not be opened (4103): the library daemon (`photolibraryd`) is not there yet.
