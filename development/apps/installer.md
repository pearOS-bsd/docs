# Installer (apps/installer)

Original: `com.apple.installer` 6.2.0, measured on the Mac VM, 2026-12-18.

## Measured

- Without a package: an Open panel, 888 x 448.
- With a `pkgbuild` test package: window "Install Test", 620 x 448 at (330,120). Steps: Introduction, Destination Select, Installation Type, Installation, Summary.
- Introduction: "Welcome to the Test Installer".
- Installation Type: "Standard Install on "Untitled"", "This will take 1 KB of space on your computer."
- Destination Select is skipped when there is one volume.

## Ours

Same windows and texts, near pixel-equal. The package is read with `pkgutil --expand`. Install runs `/usr/sbin/installer` through Authorization Services, with progress.

## Not measured or not written

Read Me, License, Summary wording, Change Install Location (disabled), the Installer Log window, and the install run itself.
