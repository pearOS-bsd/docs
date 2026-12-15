# powerd, .dmg (hdiutil), .pkg (installer, pkgutil, bom): state 2026-12-15

Stream power-dmg-pkg, round 1.  Integration branch: `pearOS-bsd/iso` `integ/power-dmg-pkg` = `feature/powerd` + `feature/dmg` + `feature/installer` + the work below.  The shared line of `build.sh` (the `dmgtool` line, which `dmg` and `installer` both changed) is resolved there.  Nothing is merged into main.

## What is really implemented
| piece | fraction | evidence |
|---|---|---|
| powerd (`d/darwin/powerd`, merged in d main) | battery, AC, IOPS list, assertions, notify keys: served and checked with Apple's `pmset -g batt` and the real IOKit.framework on a QEMU ACPI battery.  Not: sleep/wake, `pmset` settings, schedules, UPS, lowpowermode, powerdxpc (roughly 4 of 10 areas of the real daemon) | `d/darwin/powerd/README.md`; iso wires it (`build.sh`; `rc.d/wsbsd_macstack` leaves out the stand-in) |
| hdiutil `create convert verify makehybrid` | all compressions written and read back byte for byte (UDRO UDZO UDBZ ULFO ULMO) | `dmg/test.sh`, CI job `dmg` |
| hdiutil `attach detach info` (new) | UDIF/HFS+ images are opened by extraction into `/Volumes/NAME` (no HFS+ driver on FreeBSD; writes are not saved); ISO 9660/UDF are mounted for real as a memory disk (root).  `/dev/diskNs1` is a record, not a node.  `-plist` gives mount-point, dev-entry, content-hint only | `dmg/test.sh` (extraction); FreeBSD lab VM (cd9660 mount and detach, no md device left) |
| `.pkg` install, receipts | xar, pbzx/gzip/cpio payloads, scripts, receipts; Distribution choices and JS ignored | `pkg/test.sh` |
| `.bom` (new) | reader and writer of `BOMStore`; `mkbom`, `lsbom`, `pkgutil --pkgs --pkg-info --files --forget`; `installer` writes `ID.bom` | `pkg/compare-mac.sh` on a macOS runner, below |

## Compared with Apple (macOS runner, same inputs, outputs diffed: `pkg/compare-mac.sh`, workflow `pkg` run 49524714051 on `integ/power-dmg-pkg`)
Same: our `lsbom` against Apple's on a bom made by Apple's `mkbom` (all modes, order) and on the `Bom` of a `pkgbuild` package; Apple's `lsbom` on a bom made by our `mkbom` (705 paths, several leaves, links) against its own; after Apple's `installer` into `/`, our `pkgutil` `--pkgs=`, `--pkg-info`, `--files`, `--only-dirs`, `--only-files` against Apple's `pkgutil`.  What the comparison found and fixed: Apple's `mkbom` has no `-u`; `lsbom` prints a link's target as last column; tree leaves must be ordered by (parent id, name) or Apple's `lsbom` stops after two entries; `--only-files` excludes links; Apple's receipts are binary plists (now read).

## Other checks
* mDNS: `iso/tests/mdns-check.sh` on the FreeBSD lab VM: mdnsd, `/var/run/mDNSResponder` (the Mac's path), `dns-sd -R/-B/-L/-G` register, browse, resolve (port, TXT), address: 8/8 ok, mdnsd stopped again.  Not compared with the Mac's mDNSResponder (same source, FreeBSD package; not tested against a Mac).
* The Mac VM was not used (free RAM below 10 GB): the comparisons ran on GitHub's macOS runner.

## Next
1. Full image build with the integrated branch and the usability run (the GPU VM is for the release e2e: not touched).
2. `pkgutil --expand/--payload-files/--file-info`; `lsbom -p`; copy the package's own `Bom` into the receipt; write receipts as binary plists like Apple.
3. Writable HFS+ attach needs an HFS+ driver (hfsfuse is BSD-2 but not in the image).
4. powerd: sleep/wake notifications, `pmset` settings; a physical battery.
