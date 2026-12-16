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

## Round 2 (2026-12-15)

* **Image check.**  `pkg/build.sh` and `dmg/build.sh` were built on the build VM and put into a minimal root with the same `ldd` closure rule as `iso/build.sh` (libxml2, libicu, libbz2 from `/usr/local/lib`; the rest is FreeBSD base).  In a `chroot` with `LD_LIBRARY_PATH=/usr/local/lib` (the image's `ldconfig_paths`) `/usr/sbin/installer`, `/usr/sbin/pkgutil`, `/usr/bin/lsbom`, `/usr/bin/mkbom`, `/usr/bin/hdiutil` (shell wrapper), `hdiutil-core`, `dmgtool` all start.  libxml2 is NOT in the FreeBSD base: it reaches the image only through the `/usr/local` closure step, so that step must stay.  A full ISO was not built this round (build VM load 15, shared; GPU VM off limits).  `powerd` is a Mach-O made by `d/darwin/powerd/build.sh` (ld64.lld, built on the VM, `file`: Mach-O x86_64); it needs the Mac's dyld cache to run, so it was not started here.
* **pkgutil**: `--expand PKG DIR`, `--payload-files PKG`, `--file-info PATH` added.  `lsbom -p` format letters added.  The installer now writes the package's own `Bom` as the receipt's `.bom` (falls back to a bom made from the installed files).
* **Against Apple's tools** (macOS runner, `pkg/compare-mac.sh`, run 49529949683): 35 cases same, 0 different.  New: `lsbom -p` for 17 specs (the first run found that Apple's letters differ from the man page memory: `m` is octal, `M` is `drwxr-xr-x ` with a trailing space, `u`/`g` are numbers, `U`/`G` names, folders print nothing for `s S t c`, `T` is a `ctime` string, `L` prints the quoted target, a tab and the mode); `pkgutil --expand` same tree and bytes; `--payload-files` same; `--file-info` same (mode with the type bits, no trailing blank line); receipt Bom = package Bom (cmp).
* **Mac VM**: not used.  `/tmp/macvm.lock` was held and `free -g` showed 7 GB available (needs 10).  Our `hdiutil attach` against Apple's and powerd in place of `com.apple.powerd` stay open.
* **Left**: full ISO + usability run; binary-plist receipts; `mkbom -i`; hfsfuse for writable HFS+ (owner decision); powerd sleep/wake, `pmset` settings, a real battery.  Merge of `integ/power-dmg-pkg` into iso main: owner decision.

## Round 3 (2026-12-15)

Integration: `integ/power-dmg-pkg` merges cleanly into iso main (git merge-tree, no conflict in build.sh; the dmg, pkg and powerd lines are separate). powerd is already in d main (darwin/powerd, built by darwin/build.sh). Workflows on the branch: pkg green, dmg linux and freebsd green, hygiene green. No full ISO was built: the build VM load was 19 (not low), the Mac VM lock /tmp/macvm.lock was held and about 5 GB were free.

New: `dmg/compare-mac.sh` and a `macos` job in `dmg.yml` (runner macOS 26.7): Apple's hdiutil and ours in both directions on 6 formats. hdiutil-core now builds on macOS (getrandom, st_*timespec, libbz2.dylib).

Result (run 49540270606 and earlier, 11 same, 14 different, the job is `continue-on-error`):
- Direction A, Apple writes and ours reads: UDZO, UDBZ, ULFO, ULMO, UDRO all same (files, symlink, volume name). Note: macOS 26 writes APFS by default; the comparison passes `-fs HFS+`. Ours reads only HFS+ (dmgtool says "an APFS image is not supported yet": a gap). UDRW (a raw image without koly) is not read by dmgtool: a gap.
- Direction B, ours writes and Apple reads: Apple's `hdiutil verify` and `attach` reject every UDIF image of ours with error -192 ("unable to recognize as a disk image", DIDiskImageNewWithBackingStore returned -192, after the probe chose CUDIFDiskImage with score 1000). Only our UDRW (raw HFS+) attaches in Apple's hdiutil: the HFS+ writer is accepted, the UDIF wrapper is not. So hdiutil create of ours is NOT yet interchangeable with Apple's.
- Differences seen against Apple's own images (`-layout NONE`): ours has koly segment 1/1 + UUID + data checksum (Apple: 0/0, no UUID, no data checksum), mish blockDescriptors 0 and buffersNeeded 0x808 (Apple, whole disk: 0xfffffffe and 0 for UDRO), no `plst` resource. Patching each of these in ours, alone and all together, did not make Apple accept the image, so the cause is still open (candidates: the chunk table, the mish header checksum or reserved fields, the byte layout of the XML). Apple's image without plst is accepted, so plst is not required.
- attach -plist: Apple prints `potentially-mountable` and `unmapped-content-hint` which ours omits.

Next: byte-diff a chunk table and mish of Apple's `-layout NONE` UDRO against ours, transplant fields one by one; read APFS images and raw UDRW; the Mac VM run (our attach in place of Apple's, powerd as com.apple.powerd) when the lock is free; full ISO.

## Round 4 (2026-12-15, continuation)

* Build VM check (own dir `/root/pdp-r2`, removed temp files): `dmg/build.sh` and `pkg/build.sh` build on FreeBSD 14.5; `ldd` shows only base libraries plus `/usr/local/lib/libicuuc`, `libxml2` (both are picked up by the `ldd` closure rule of `iso/build.sh`, line 179 ff.). Run there: `hdiutil create/verify/attach/detach` (attach mounted the files, detach ejected, no `mount` entry left), `mkbom` + `lsbom`. A full ISO build was NOT run in this round (not enough proof that the 1h+ build was worth the shared-machine load); the ISO build of the integration branch stays the first step of the next round that has the machine free.
* Receipts are now binary property lists (`bplist00`, one dictionary of 6 keys, date as double), like the Mac's installer. `pkg/test.sh` reads them with python `plistlib` and `pkgutil` reads them back.
* dmg: ULMO is written as an xz stream (Apple), `dmgtool` reads raw UDRW images (GPT or APM partitions), the comparison no longer asks Apple to verify a UDRW image (Apple has no checksum for it). From the macOS runner (run 49542320445): 19 same, 6 different; after this round's changes the open cases B ULMO verify/attach, A UDRW and the `attach -plist` keys (now `potentially-mountable`, `unmapped-content-hint` added) are expected to flip; the next macOS run decides.
* Mac VM: not used (three other VMs running, 13 GB available but falling; the macOS runner already covers hdiutil and pkg tools). `powerd` in place of `com.apple.powerd` and our `hdiutil attach` on the real Mac VM stay open.
* Still not done: `mkbom -i`, `pkgutil --pkg-groups/--check-signature/--export-plist/--unlink`, Distribution choices, writable HFS+ (hfsfuse, owner decision), powerd sleep/wake and `pmset`.

## Round 5 (2026-12-15)
* CI on iso integ/power-dmg-pkg HEAD 8581750: pkg and dmg linux + freebsd jobs green; the macOS comparison jobs (runs 49579918165, 49580533940) were still queued at the time of writing (runner shortage), so the 6 open differences are not yet confirmed fixed.
* Ran the ISO's ldd-closure rule (iso/build.sh, "every shared library below /usr/local") on a fake ROOT on the build VM (own dir, removed): it finds libicuuc, libicudata, libxml2, libbz2 for hdiutil-core/dmgtool/installer/pkgutil. `lsbom`/`mkbom` have no /usr/local dependency (they go to /usr/bin, outside the scan, and need nothing). The full ISO build was not run; merge-tree against origin/main is still clean.

## Round 6 (2026-12-15)
* **dmg macOS comparison passes**: run 49580533940 (iso integ/power-dmg-pkg 8581750), job macos: `24 same, 0 different` (Apple writes / ours reads, ours writes / Apple verifies and attaches, for UDZO UDBZ ULFO ULMO UDRO UDRW; `attach -plist` keys equal).  The 6 round-4 differences are fixed.  `continue-on-error` removed from dmg.yml: it is a hard gate now.
* **pkg macOS comparison** (run 49582659794, f690ab4): all cases same, no DIFFERENT.  The probe section printed what Apple does (evidence, rule 4): `mkbom -i FILE BOM` reads tab separated lines and answers `Not enough fields` for one field and `Improperly formatted field` for `path<TAB>0<TAB>0<TAB>0` (so the format is the lsbom one, mode octal with type bits); `pkgutil --check-signature` on an unsigned package prints `Package "x.pkg":` and `   Status: no signature`; `--pkg-groups`/`--export-plist` of an unknown receipt print `No receipt for 'ID' found at '/'.`; `--unlink` is not in Apple's usage at all (it does not exist: drop it from the gap list); the real option list (`--groups`, `--group-pkgs`, `--pkg-groups`, `--export-plist`, `--pkgs-plist`, `--file-info-plist`, `--flatten`, `--bom`, `--edit-pkg`, `--learn`, `--regexp`, `-v`, `-f`) was captured.
* New: `pkgutil --check-signature` (unsigned: exact Apple text; signed: detected from the xar TOC `<signature>`, chain not evaluated, prints a note).  Test in pkg/test.sh, comparison case in compare-mac.sh.  Next macOS runs (queued, runner shortage) decide the exact `--check-signature` equality and print the new probes (`mkbom -i` fed with lsbom output, installed-receipt `--export-plist`, `--pkg-groups`, `--groups`).
* Not done: full ISO build (build VM is idle, load 0.6, but only 24 GB free on its disk and the release e2e is running on the GPU VM), Mac VM run (8 GB available, needs 10), powerd sleep/wake and pmset.  Nothing merged to a main.
