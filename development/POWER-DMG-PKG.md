# powerd, .dmg (hdiutil) and .pkg (installer, pkgutil, bom)

## What works

| piece | state | details |
|---|---|---|
| `powerd` (`com.apple.PowerManagement.control`) | battery, AC, IOPS list, assertions, notify keys. Checked with Apple's `pmset -g batt` and the real IOKit.framework on a QEMU ACPI battery. The image builds it and uses it in place of the stand-in. | `d/darwin/powerd/README.md` |
| `hdiutil create`, `convert`, `verify`, `makehybrid` | all compressions written and read back byte for byte (UDRO, UDZO, UDBZ, ULFO, ULMO) | `iso/dmg/test.sh`, CI job `dmg` |
| `hdiutil attach`, `detach`, `info` | UDIF/HFS+ images are extracted into `/Volumes/NAME`; ISO 9660 and UDF are mounted as a memory disk (root) | `iso/dmg/` |
| `installer -pkg X -target Y`, receipts | xar, pbzx, gzip and cpio payloads, scripts, binary plist receipts with the package's own `.bom` | `iso/pkg/README.md`, `iso/pkg/test.sh` |
| `mkbom`, `lsbom`, `pkgutil` | BOMStore reader and writer; `--pkgs`, `--pkg-info`, `--files`, `--forget`, `--expand`, `--payload-files`, `--file-info`, `--check-signature`; `lsbom -p` | `iso/pkg/compare-mac.sh` |
| getaddrinfo of Mac programs | `sendmsg` / `recvmsg` control messages in darwinator | `darwinator/tests/c/scmrights.c` |
| name resolution | FreeBSD's package of Apple's mDNSResponder at `/var/run/mDNSResponder`; `dns-sd -R/-B/-L/-G` work | `iso/tests/mdns-check.sh` |

## Design

* `powerd` is our own program, not a port. Apple's PowerManagement (APSL 2.0) sits on `IOPMrootDomain`,
  `AppleSmartBattery` and private libraries. Its sources and IOKitUser's `powermanagement.defs` give the protocol,
  keys and arithmetic. The client is the Mac's `IOKit.framework`; `pmset` is Apple's program.
* `hdiutil` and the package reader come from pearOS-bsd/reef-src (BSD-3). LZFSE is Apple's reference code (BSD-3).
* Darwin aligns socket control messages to 4 bytes, FreeBSD to 8. darwinator translates them.
* libxml2 is not in the FreeBSD base. It reaches the image through the `/usr/local` library closure step of
  `iso/build.sh`; `installer`, `pkgutil`, `hdiutil-core` and `dmgtool` need it.

## Compared with Apple

CI runs both on a macOS runner.

* dmg (`iso/dmg/compare-mac.sh`): Apple's `hdiutil` writes and ours reads, and ours writes and Apple verifies and
  attaches, for UDZO, UDBZ, ULFO, ULMO, UDRO and UDRW; `attach -plist` keys are equal. 24 same, 0 different.
* pkg (`iso/pkg/compare-mac.sh`): `lsbom` in both directions, `pkgutil` queries after Apple's `installer`,
  `lsbom -p` for 17 specs, `pkgutil --expand`, `--payload-files`, `--file-info`, receipt `.bom` equal to the
  package's `Bom`.

Apple behaviour the comparison relies on:

* `mkbom` has no `-u`. `mkbom -i FILE BOM` reads tab-separated lines in the `lsbom` format (mode in octal with type
  bits).
* `lsbom` prints a link's target as the last column. Tree leaves must be ordered by (parent id, name), or Apple's
  `lsbom` stops after two entries. `--only-files` excludes links.
* `lsbom -p` letters: `m` is octal, `M` is `drwxr-xr-x ` with a trailing space, `u` and `g` are numbers, `U` and `G`
  names, folders print nothing for `s S t c`, `T` is a `ctime` string, `L` prints the quoted target, a tab and the mode.
* `pkgutil --check-signature` of an unsigned package prints `Package "x.pkg":` and `   Status: no signature`.
* Apple's receipts are binary property lists.

## Missing

* powerd: sleep and wake notifications, `pmset` settings, schedules, UPS, low power mode, powerdxpc. Not tried on a
  physical battery. The Control Center battery item with this powerd was not checked.
* `/usr/bin/pmset` is not copied by `macdeps`.
* hdiutil: APFS images are not read (macOS 26 writes APFS by default). HFS+ attach is by extraction, so writes are not
  saved; a writable attach needs an HFS+ driver. `/dev/diskNs1` is a record, not a node. `-plist` of attach has fewer
  keys than Apple's in the ISO 9660 path.
* installer: Distribution choices and JavaScript are ignored; the certificate chain of a signed package is not
  evaluated.
* `mkbom -i`, `pkgutil --pkg-groups`, `--groups`, `--export-plist` are not implemented.
* mDNS was not compared with the Mac's mDNSResponder.
* Our `hdiutil attach` and our powerd have not been tried on the Mac VM.
