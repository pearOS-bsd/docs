# Build the image

On FreeBSD, as root:

```sh
git clone https://github.com/pearOS-bsd/iso
cd iso
sh build.sh
```

The script downloads the other repositories and writes `pearOS-UltraC0re-<arch>-<YY.MM>.iso` to `iso-out/`. The base system and kernel come from the release of `pearOS-bsd/base` named in `data/base.tag` (see [Base system](development/BASE.md)).

## Variables

| variable | effect |
|---|---|
| `OUT=dir` | where the ISO goes |
| `D_DIR`, `SKYLIGHT_DIR`, `WINDOWSERVER_DIR`, `APPKIT_DIR`, `APPS_DIR`, ... | use your own checkout of that repository |
| `PEAR_REF`, `PEAR_REF_<repo>` | branch to download (default `main`) |
| `PEAR_FRESH=1` | download the repositories again when the work directory is reused |
| `SKIP_SOFTWARE=1` | the software under `/usr/local` is already built; a build takes about 7 minutes |
| `ROOT_ONLY=1` | stop after the root tree, without an ISO |
| `PEAR_BASE=freebsd` | use FreeBSD's release tarballs |

## Parts built by us

These default to `own`. Set the variable to `mac` to compare with the file from the Mac, except where noted.

| variable | part |
|---|---|
| `SWIFT` | Swift runtime in `/usr/lib/swift` |
| `RUNTIME` | libobjc, libdispatch, libc++, libxpc |
| `CACHE_LIBS` | open-source libraries of the dyld cache |
| `SYSTEMLIBS` | a complete `/usr/lib/system`, installed aside and not used by default (`none` leaves it out) |
| `ICU_DATA` | ICU data |
| `FEATUREFLAGS` | `/System/Library/FeatureFlags` |
| `FONTS` | fonts (`none` leaves them out) |
| `GLYPHS` | symbol glyphs (`apple` uses Apple's, for debugging) |

No ISO has been built with the Swift runtime or with launchd as the only init.

## The cache disk

Mac programs need the Mac's dyld shared cache, which is not in the image. Make a disk labelled `MACCACHE` from your own Mac with `macdeps` and attach it. Without it the image boots only the GNUstep programs.

## Run the image in QEMU

```sh
sh tools/run-vm.sh PEAROS.iso CACHE.img
```

The login is `alex` with password `pear`. The default GPU is `virtio-vga`, which resizes with the window; `GL=1` adds virgl.

| variable | effect |
|---|---|
| `SERIAL=file:...` | serial console to a file (default: a socket) |
| `SSH_KEY=key.pub` | enables sshd for this key: `ssh -p 2224 alex@localhost` |
| `DISPLAY_OPT=none RES=1920x1080` | no window, fixed screen size |

The QEMU monitor socket in the work directory accepts `screendump`, `sendkey` and `mouse_move`. The image has no USB mass storage driver.
