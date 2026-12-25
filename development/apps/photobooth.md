# Photo Pooth (Photo Booth)

Source: `apps/photobooth`. Bundle id `com.apple.PhotoBooth`, version 13.1. The bundle keeps Apple's identifiers so Mac programs find it.

The original is a 720 x 572 window with a preview, mode buttons, shutter and Effects. Ours has the same layout and menus. Without a camera the preview is black and Take Photo is disabled. Photos go to `~/Pictures/Photo Booth Library/Pictures`, with a copy in `Originals/`. Effects are CoreImage filters.

Missing: movie recording, Apple's effects and backdrops, printing, export, slideshow. No camera has been tried. The disabled shutter is red (the original's is white).
