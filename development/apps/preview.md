# Preview

Source: `apps/preview-cocoa`; the Mac build is in `apps/preview-cocoa/mac`, the FreeBSD build is `main.m`. Original `com.apple.Preview` 11.0, 960 x 655 window.

The Mac build matches the frame, title, toolbar and menus, and does open, zoom, view modes, rotate, find, go to page, thumbnails, share, print and copy. It opens PDF and images only.

Missing: saving and export, markup, forms, inspector, crop, redaction, signatures, tabs, import. On pearOS the FreeBSD build opens images; PDF pages stay white.

## Apple's Preview on pearOS (2026-12-29, dv26 VM, Apple's binary from the user's Mac)

Opens a PNG in a window with its menus. It needed two things from the Mac (`macdeps/framework-resources.sh` brings both):

- `Hydra.framework`: its code is a file on disk, not in the dyld cache. Without it the program does not load.
- `AnnotationKit.framework/Resources`: without the nib `AKTextAttributesViewController`, `-[NSViewController view]` raises while the document opens.

The death by signal 10 was that second exception. It crossed `_dispatch_client_callout` (a `dispatch_once` of AnnotationKit), whose unwind information names a personality routine that cannot be read in the shared cache (the CIE points into itself, value `0x0020019008070c10`), so the unwinder calls a non-canonical address. An Objective-C exception thrown through `dispatch_once` and caught outside also crashes on macOS 26.7.2 (SIGSEGV there, SIGBUS on pearOS), so this is not a fault of our system.

Not tested: PDF, markup, saving.
