# Photo Pooth (apps/photobooth, branch feature/photobooth, merged to main)

Our Photo Booth: bundle id `com.apple.PhotoBooth`, executable `Photo Booth`, version 13.1 (1177). The name Photo Pooth is the owner's trademark-safe name for the product; the bundle keeps Apple's identifiers so Mac programs find it.

## Measured on the original (Mac VM, 2026-12-16/17, no camera)
* Window 720 x 572 at (280, 125): black preview 720 x 480, bottom bar 60 pt with three mode buttons at the left (4-up, photo, movie), the shutter in the middle (white round button while there is no camera), `Effects` at the right (disabled).
* Menus: Photo Booth (About, Hide…, Quit; no Services), File (Take Photo, Export…, Export Original…, Print…), Edit (Undo…, Delete, Delete All…, Select All, Trim Movie…, Flip Photo Cmd-F, Auto Flip New Items), View (Show Photo Cmd-1, Show Effects Cmd-2, Show Last Effect Cmd-3, Next/Previous Page of Effects, Reset Effect, Start Slideshow, Enter Full Screen), Camera (`No Camera Available`, Enable Screen Flash), Window, Help. Links 7 private/public frameworks including camera ones (see `~/.pear/research/apps-media/measure-gpu-1/PhotoBooth.libs.txt`).
* Pictures: `photobooth-apple-full.png` (reference only).

## What ours does (verified on the Mac VM)
Builds, runs, window 720 x 572 (AX), same layout and menu titles. No camera: a moving gradient with "No Camera Connected" is the picture. Return key: 3-2-1 count, flash, the JPEG is written to `~/Pictures/Photo Booth Library/Pictures/Photo <date>.jpg` with a copy in `Originals/` and the thumbnail appears in the bar. Effects page (3 x 3, CoreImage filters), flip, Delete/Delete All (to the Trash), 4-up sheet.
Pictures: `photobooth-photo.png` (site), `photobooth-window.png`, plus `-full` ones.

## Differences / not done
* Camera: AVCaptureSession code exists for a device but was never run (no camera on the VM); movie recording, the video button and the trimmer are stubs (beep). Our shutter is red, Apple's is white without a camera.
* The library layout is Photo Booth's folder idea (`Pictures`, `Originals`) but not verified against Apple's real `Photo Booth Library` (it has `Pictures`, `Originals`, `Thumbnails`, `Backdrops`...: not inspected). Effects are generic CoreImage filters, not Apple's effect set (Thermal Camera, Kaleidoscope, backdrops...). No Print, Export, slideshow, no screen flash setting.
* CI: build-only, waits for a hosted macOS runner.

## Update 2026-12-17 (owner order: no fakes) - verified on the Mac VM
The generated gradient is gone. With no camera (the VM has none) our window (720 x 572) shows a black preview, the shutter, Effects and Take Photo are disabled, the Camera menu says "No Camera Available": the same state as Apple's Photo Booth measured earlier (`photobooth-nocamera.png`, `-full`; Apple's: `photobooth-apple-full.png`). A camera is looked up with AVCaptureDeviceDiscoverySession (built-in, external, Continuity) and shown live; that path is coded and NOT verified (no camera). Differences left: our disabled shutter is tinted red, Apple's is white; Export…, Export Original… and Print… are enabled in ours, disabled in Apple's when there are no pictures; effects are generic CoreImage filters. Pictures taken earlier with the gradient were deleted.
