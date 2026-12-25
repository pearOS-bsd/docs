# The Cocoa Finder

`apps/finder-cocoa` is the Finder of pearOS: one Objective-C source on the real AppKit. It builds as a Mach-O on
pearOS (AppKit from the shared cache) and with the SDK on macOS, where it can run as the Finder and be compared
with Apple's. The goal is a Finder that looks and behaves like Apple's and can replace it on a Mac. The GNUstep
Finder is removed.

* Functions compared with the real Finder: `FINDER-PARITY.md`.
* Tests on pearOS: `FINDER-E2E.md`.
* Running it on a Mac: `FINDER-MAC-TEST.md`.
* Pixel comparison: `FINDER-PIXEL-DIFF.md`.
* Source files and build: `apps/finder-cocoa/README.md`.

## Constraints

* No Apple file in the repository. The code is ours (BSD-2-Clause). Structure comes from tracing and
  decompiling the real Finder.
* One source for pearOS and macOS (`build-bsd.sh` on FreeBSD, `clang` on a Mac).

## Desktop widgets

On macOS the desktop widgets are not Finder windows. They belong to Notification Center: one window per widget at
level -2147483601 (two above the desktop icons at -2147483603), 180 x 180 (small) or 360 x 180 (medium), at x 8
and 188, y 38 and 218. `apps/notificationcenter-cocoa` is our host. Extension hosting (`chronod`, PlugInKit) is
missing. See `WIDGETS.md`.

## Missing

* Real WidgetKit extensions.
* Full-screen windows.
* Sharing services behind the Share menu; AirDrop, Network, Shared and iCloud Drive content.
* Burn folders.
* The list in `FINDER-PARITY.md`, "What is left".
