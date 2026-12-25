# The base system and the kernel

pearOS builds its own `base.txz`, `kernel.txz` and `src.txz` from FreeBSD source in
[pearOS-bsd/base](https://github.com/pearOS-bsd/base). The image build downloads them.

## What is pinned

* Source: `freebsd-src`, `releng/14.5` at commit `6883ae722e14b743f10db462bb09a58a26dc4743` (14.5-RELEASE-p5), in
  `base/freebsd.conf`. FreeBSD's release tarballs are patch level 0.
* darwinator: `DARWINATOR_COMMIT` in the same file.
* Release tag: `BASE_TAG` in `freebsd.conf`. `iso/data/base.tag` names the one the image uses (14.5p5-5) and
  `iso/data/base.sha256` has the SHA-256 of every file.

## Changes to FreeBSD

| change | where |
|---|---|
| boot logo of vt(4) is the pear | `patches/0001-vt-pear-boot-logo.patch` |
| boot screen in the loader | `patches/0002-loader-pear-boot-screen.patch` ([BOOT.md](BOOT.md)) |
| progress bar in the kernel | `patches/0003-vt-pear-boot-progress.patch` |
| disks also have the Mac's names `diskN`, `diskNsM`, `rdiskN` | `patches/0004-geom-mac-disk-names.patch` |
| vt(4) does not reset the machine when a GPU driver cannot draw the splash picture | `patches/0005-vt-splash-no-argb.patch` |
| libpam reads FreeBSD's stacks from `/usr/libexec/pearos/bsd/etc/pam.d` | `patches/0006-pam-freebsd-stacks-folder.patch` |
| kernel `PEAROS` = `GENERIC` with our name (`uname -i`), darwinator built in, `P1003_1B_SEMAPHORES` | `conf/PEAROS`, `build.sh` |
| `/boot/kernel.old` = `GENERIC` of the same source, without darwinator | `build.sh` |
| not built: lib32, tests, examples, doc, man pages, clang, lld, lldb, llvm-cov, debug files | `src.conf` |

`src.conf` only leaves out what the image build would delete. `base.txz` still ships rc(8), `service`, `sysrc`, `init`
and the FreeBSD installers; the image build removes them (`iso/launchd/no-rc.sh`, [LAUNCHD-PID1.md](LAUNCHD-PID1.md)).
The base boot test boots with FreeBSD's `init`. New kernel options go into `conf/PEAROS`, source changes into `patches/`.

## Outputs

`base-<arch>.txz`, `kernel-<arch>.txz` (same layout as FreeBSD's), `src-<arch>.txz` (`usr/src/sys` of exactly that
kernel; `darwinator`, `virtio_gpu` and `clevo_dchu` are built against it), `SHA256SUMS`, `buildinfo-<arch>.txt` (step
times), `contents-{base,kernel}.txt` (file list differences from FreeBSD's release tarballs). CI builds amd64 and
arm64 (about 45 minutes) and boots amd64.

## In the image build

`PEAR_BASE=pearos` (default) downloads the release and verifies the SHA-256 before unpacking; a file that differs stops
the build. `PEAR_BASE=freebsd` uses FreeBSD's tarballs with the logo patched into the binary. `PEAR_BASE_DIR=dir`
takes local tarballs, verified the same way.

## Updating

1. Change `FREEBSD_COMMIT`, `FREEBSD_PATCHLEVEL`, `BASE_TAG` in `base/freebsd.conf`. CI builds, compares and boots.
2. Push the tag named `BASE_TAG`. CI publishes the release.
3. Copy `SHA256SUMS` to `iso/data/base.sha256` and the tag to `iso/data/base.tag`.

`freebsd-update` on an installed system would replace our kernel and base files with FreeBSD's. Update through a new
pearOS base.

## darwinator in the kernel

Mach-O programs run from the first second. `build.sh` fetches darwinator at the pinned commit, copies `src/` to
`sys/compat/darwinator` with the file prefix `dw_` (objects are named after sources, and the kernel has its own
`syscalls.o`) and writes the file list that `conf/PEAROS` includes.

The `darwinator` repository still builds the module for development, and the image carries `darwinator.ko` for
`kernel.old`. The boot scripts load it only when the kernel does not have it (`kldstat -q -m darwinator`). To change
darwinator in an image, move the pin and publish a new base: a newer `.ko` cannot be loaded over the built-in one.

`kernel.old` has no modules of its own; they are hard links to those in `/boot/kernel`. Choose it at the loader prompt
(`boot kernel.old`) or with `nextboot -k kernel.old`. The silent boot shows no menu.

## Disk names

`/dev/disk0`, `disk0s1`, `rdisk0` are devfs aliases of FreeBSD's providers (`ada`, `da`, `nda`, `nvd`, `vtbd`,
`mmcsd`, `cd`, `md`); the FreeBSD names stay. A disk gets the lowest free number when it appears and keeps it until it
goes, hot-plug included. Partition `p2` / `s2` is `diskNs2`. Number 3 is reserved (`kern.geom.dev.macdisk_reserved`,
a bit mask, loader tunable) because darwinator presents the system volumes as the APFS container `disk3`. Unlike a Mac,
there are no block devices: `diskN` and `rdiskN` are the same raw device, and the names are devfs links. IOKit and
DiskArbitration report the same names for real disks ([IOKIT-REGISTRY.md](IOKIT-REGISTRY.md)).

## Apple's commands at their Mac paths

Not done. See [CMDS-IN-BIN.md](CMDS-IN-BIN.md).

## Tested

amd64 boots in QEMU/OVMF (CI and a VM) with kernel `PEAROS` and the pear on the muted screen. `darwinator`,
`clevo_dchu` and `virtio_gpu` build against `src-amd64.txz`. With darwinator built in, the whole `tests/run.sh` of
darwinator passes except `kldunload`, which must fail. The `diskN` names were tested with virtio disk, CD, USB disk
(hot-plug, unplug), GPT, MBR and `md`.

Not verified: no ISO was built with the current base; arm64 was never booted; nothing was tried on real hardware (NVMe
and SATA names included); the released 14.5p5-5 kernel was not booted with a GPU; `virtio_gpu.ko` and an upgrade of an
installed system were not tried.
