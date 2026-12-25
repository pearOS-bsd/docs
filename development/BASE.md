# The base system and the kernel: built from FreeBSD source

Since 2026-12-23 `iso/build.sh` no longer takes FreeBSD's `base.txz` and `kernel.txz` and edits them. pearOS builds its own in
[pearOS-bsd/base](https://github.com/pearOS-bsd/base) and the image build downloads them.

## What is pinned

* Source: `freebsd-src`, `releng/14.5` at commit `6883ae722e14b743f10db462bb09a58a26dc4743` (14.5-RELEASE-p5), in `base/freebsd.conf`.
  FreeBSD's release tarballs, which the image used before, are patch level 0.
* Release tag of the tarballs: `BASE_TAG` in `freebsd.conf`; `iso/data/base.tag` names the one the image uses and `iso/data/base.sha256`
  has the SHA-256 of every file.

## Changes to FreeBSD

| change | where |
|---|---|
| boot logo of vt(4) is the pear | `patches/0001-vt-pear-boot-logo.patch` (it replaces the binary patch `iso/tools/patch_vt_logo.py`) |
| disks also have the Mac's names `diskN`, `diskNsM`, `rdiskN` | `patches/0004-geom-mac-disk-names.patch` |
| kernel `PEAROS` = `GENERIC` + our name (`uname -i`), `darwinator` built in, `P1003_1B_SEMAPHORES` | `conf/PEAROS`, `build.sh` |
| `/boot/kernel.old` = `GENERIC` of the same source, without `darwinator` | `build.sh` |
| not built: lib32, tests, examples, doc, man pages, clang, lld, lldb, llvm-cov, debug files | `src.conf` |

The rule for `src.conf`: only what the image build deleted anyway. The FreeBSD commands that Apple's will replace are all still there, and so is
everything rc(8) and the boot need: `base.txz` still ships rc(8) (`libexec/rc`), `service`, `sysrc`, `init` and the FreeBSD installers, and the image build removes them
(`iso/launchd/no-rc.sh`, [LAUNCHD-PID1.md](LAUNCHD-PID1.md)); the base boot test still boots with FreeBSD's `init`. New kernel options go into `conf/PEAROS`, new source changes into `patches/`.

## Outputs

`base-<arch>.txz`, `kernel-<arch>.txz` (same layout as FreeBSD's `base.txz` and `kernel.txz`), `src-<arch>.txz` (`usr/src/sys` of exactly that
kernel: `darwinator`, `virtio_gpu` and `clevo_dchu` are built against it), `SHA256SUMS`, `buildinfo-<arch>.txt` (step times),
`contents-{base,kernel}.txt` (file list differences from FreeBSD's release tarballs).

## In the image build

`PEAR_BASE=pearos` (default) downloads the release and verifies the SHA-256 before unpacking; a file that differs stops the build.
`PEAR_BASE=freebsd` is the old path (FreeBSD's tarballs, logo patched into the binary). `PEAR_BASE_DIR=dir` takes local tarballs, verified the same way.

## Updating

1. Change `FREEBSD_COMMIT`, `FREEBSD_PATCHLEVEL`, `BASE_TAG` in `base/freebsd.conf`; CI builds, compares and boots.
2. Push the tag named `BASE_TAG`: CI publishes the release.
3. Copy `SHA256SUMS` to `iso/data/base.sha256` and the tag to `iso/data/base.tag`.

`freebsd-update` on an installed system would replace our kernel and base files with FreeBSD's; update through a new pearOS base instead.

## darwinator in the kernel

Since `14.5p5-2` Mach-O programs run from the first second: `build.sh` fetches `darwinator` at `DARWINATOR_COMMIT` (`freebsd.conf`), copies `src/` to
`sys/compat/darwinator` with the file prefix `dw_` (objects are named after sources, and the kernel has its own `syscalls.o`) and writes the file list
that `conf/PEAROS` includes. The `darwinator` repository still builds the module for development; the image still carries `darwinator.ko`, for
`kernel.old`. The boot scripts load it only when the kernel does not already have it (`kldstat -q -m darwinator`). **To change darwinator in an image,
move the pin and publish a new base**: loading a newer `.ko` over the built-in one is not possible.

`kernel.old` has no modules of its own: they are hard links to the ones in `/boot/kernel`. It is chosen at the loader (`boot kernel.old` at the
loader prompt; `nextboot -k kernel.old` from a running system). The silent boot shows no menu.

On a private VM the static kernel passed `darwinator`'s whole `tests/run.sh` (only `kldunload` fails, as it must), and booting a stock kernel from
`kernel.old` worked.

## Disk names

`/dev/disk0`, `disk0s1`, `rdisk0` are devfs aliases of FreeBSD's providers (`ada`, `da`, `nda`, `nvd`, `vtbd`, `mmcsd`, `cd`, `md`); the FreeBSD
names stay. A disk gets the lowest free number when it appears and keeps it until it goes, hot-plug included; partition `p2`/`s2` is `diskNs2`.
Number 3 is not given to a disk (`kern.geom.dev.macdisk_reserved`, a bit mask, loader tunable): `darwinator` presents the system volumes as the APFS
container `disk3`. Differences from a Mac: there are no block devices, so `diskN` and `rdiskN` are the same raw device; the names are links in
devfs, not separate nodes. IOKit and DiskArbitration report the same names for the real disks (IOKIT-REGISTRY.md).

## Verification


First release `14.5p5-1` (2026-12-24), from CI run 51442972953.

| file | bytes | SHA-256 |
|---|---|---|
| base-amd64.txz | 54845120 | c79c8e3e7ebc58cec3fd58aa79f8240aa18d28dbe161442f63aafb36878a1dbe |
| kernel-amd64.txz | 45953400 | fab7447d0f90fafd2c35b49d0ad040550476c70ac1a6f9bd24ecceeb9943284e |
| src-amd64.txz | 90056052 | 0fb616f44f9e77a83b32bd5cf0ce598429d0ad69ce16e4b19cad5990ae544313 |

arm64 files are in the release too. Build times on a 4-CPU GitHub runner VM (amd64 / arm64): buildworld 814 / 1604 s, buildkernel 475 / 780 s, the whole
job about 35 / 45 minutes.

Against FreeBSD's 14.5-RELEASE `base.txz`: 17955 entries fewer, 20 more (CA roots of the newer patch level), none missing outside the allowed list
(`tests/check-contents.py`; full lists in the release). `kernel.txz`: only the empty debug directories are gone.

Verified: amd64 boots in QEMU/OVMF (CI and a private 4 GB VM) to the end of rc with kernel `PEAROS`, `darwinator.ko` and `clevo_dchu.ko` loaded, and
the pear on the muted screen (0 pixels differ); `darwinator`, `clevo_dchu` and `virtio_gpu` build against `src-amd64.txz`; the download and hash check
of `iso/build.sh` run on FreeBSD, and a wrong hash stops it. The `diskN` names were tested with virtio disk, CD, USB disk (hot-plug, unplug, six
re-plugs), GPT, MBR and `md`.

**Not verified:** no ISO was built with this base; arm64 was never booted; nothing was tried on real hardware (NVMe and SATA names included);
`virtio_gpu.ko` was built but not loaded; `kernel.old` and an upgrade of an installed system were not tried.

Release `14.5p5-2` (2026-12-24, CI run 51458702544; `iso` uses it): darwinator built in. amd64: base d9c28af1e52b20b3f9d7640e077cb68474f4f9f0050284312eb0eeaf02c66c45
(54862156 bytes), kernel c2ccb003de9c002a0637ec16c311beca4b127f15d9ff1cc07d2e8f2cd99e8aea (55435984, with kernel.old), src
684a6f10d7f385c08875824da5eca9cd3f7e0abfaca4bec404e5e4946b4446e1 (90257376). Extra step `buildfallback` 190 s. The CI boot test of that run failed on a
bug of the test itself (the exit status of the Mach-O file was read too early); the image was rebuilt from the same tarballs with the fixed test and all
checks passed, a Mach-O file at boot among them. `kernel.old` of this release was not booted; arm64 was not booted.

## Apple's commands at their Mac paths: not done

The plan is Apple's commands (`cmds`) at `/bin`, `/sbin`, `/usr/bin`, `/usr/sbin`, with FreeBSD's in `/usr/freebsd`. `darwinator` in the kernel is not
enough for it: the commands are Mach-O programs that need `dyld` and `libSystem`, which today come from the owner's Mac cache disk. Without that disk,
or before the boot task `macdeps` has run, they do not start, so a system with them at `/bin/sh` would have no shell for the boot scripts' children and `system(3)`.
It needs a `libSystem` of our own in the image first, or a switch at boot that puts them over the Mac paths only when they run.
