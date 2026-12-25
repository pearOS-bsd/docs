# The boot: what an Intel Mac does, and what pearOS does

pearOS boots like an Intel Mac: black screen, the logo, a progress bar, no text, and the same keys. `loader.efi` (our FreeBSD loader) has
the role of Apple's `boot.efi`; Ploader has the role of the Mac's firmware boot picker.

The code is in [pearOS-bsd/base](https://github.com/pearOS-bsd/base): `patches/0002-loader-pear-boot-screen.patch` (loader),
`patches/0003-vt-pear-boot-progress.patch` (kernel), `patches/0001-vt-pear-boot-logo.patch` (the logo for BIOS boots).

## Evidence

* `boot.efi` of macOS 26.7.2 (version 583~6005, sha256 `016ccd2d...22a6cc`), analysed with rea/Ghidra. The file is not in any repository.
* xnu (apple-oss-distributions): `osfmk/console/video_console.c`, `pexpert/i386/pe_init.c`, `iokit/bsddev/IOKitBSDInit.cpp`.
* Screen dumps of macOS 26.7.2 booting in a private QEMU VM at 1280x800.

## What the Mac does

| subject | observed |
|---|---|
| screen | black |
| logo | its picture (84x103, 2x for HiDPI, in `appleLogo.efires`) is centred on the screen |
| progress bar | 234x6 with round ends (x2 on HiDPI), centred, its middle at 94 % of the height minus 34 points; track grey 38, fill grey 212 |
| progress | xnu draws it: 8 times a second, a time estimate, over half of the bar (`kProgressMeterEnd` 512 of 1024) |
| text | none |
| keys (`boot.efi`) | Shift alone: safe mode; Cmd-V: verbose; Cmd-S: single user; Cmd-R: recovery; Cmd-X, Cmd-K, Cmd-minus: other modes |
| Option | handled by the firmware: the boot picker |
| boot-args | NVRAM `boot-args`, GUID `7C436110-AB2A-4BBB-A880-FE41995C9F82` |
| prohibitory sign | xnu, `PE_display_icon(0, "noroot")`: no root device after 60 s (`ROOTDEVICETIMEOUT`). `boot.efi` passes the picture (`CircleSlash` or the NVRAM `Boot Fail Logo`) to the kernel |
| folder with a question mark | the firmware: no bootable system on any disk |
| software update screen | `boot.efi` reads `IASCurrentInstallPhase` and `IASInstallPhaseList` (GUID `4D1EDE05-38C7-4A6A-9CC6-4BCCA8B38C14`), sums `InstallPhasePercentageKey` of the phases before the current one and gives the kernel the window of the bar (`bootProgressMeterStart/End`, `kBootArgsFlagInstallUI`) |
| "time remaining" text | not drawn by `boot.efi` or xnu (neither has such a string or draws text on this screen): it belongs to the install environment's own window |
| after a panic | `boot.efi`, at the next start: xnu left `AAPL,PanicInfo0000` in NVRAM; `boot.efi` shows its `PanicDialog` picture until a key or for 10 seconds (a timer of 10^8 x 100 ns), then starts; `-no_panic_dialog` or verbose leave it out; five panics in a short time go to recovery (`panicmedic`) |
| install and update screen | the install environment's `Installer Progress.app` (`IASPShieldWindow`): the logo centred, `LUIProgressBar` 234 wide in a view 18 high, centred at 6 % of the height plus 34 points above the bottom (the place of the boot bar), one line in the 11 point system font, baseline 24 points under that view; the words are `IASTimeRemainingFormatter`'s ("About %@ remaining…") and OSInstaller's "Estimating time remaining…" |
| internet recovery (globe, globe with a warning) | the firmware: `boot.efi` has no globe picture |
| startup sound | the firmware; off with NVRAM `StartupMute`, volume and mute bit in `SystemAudioVolume` |

## What pearOS does

| stage | who | what |
|---|---|---|
| firmware role | Ploader | startup sound, Option = picker, blinking folder with `?` when there is no system |
| `boot.efi` role | `loader.efi` | black, pear logo, bar, keys, NVRAM `boot-args`, update phases, prohibitory sign |
| kernel | vt(4) | the same logo (handed over as the splash picture, no clear of the screen), the bar goes on, prohibitory sign when the root file system cannot be mounted |
| install and update | vt(4), `sysctl kern.vt.pear_install="DONE-of-1000 [SECONDS-left]"` (empty leaves) | logo, bar and "About 9 minutes remaining…" at the places above, for the installer and software update to drive; they do not exist yet |
| after a panic | kernel, then `loader.efi` | the panic writes `AAPL,PanicInfo0000`; the loader shows the six-language dialog for 10 seconds or until a key, removes the variable and keeps the text in `kenv pear.panicinfo` |
| desktop | WindowServer | the same screen; the bar runs through its second half until the desktop is up |

Under the prohibitory sign is `pearos.xyz/bsd` (a Mac has `support.apple.com/mac/startup` there). The pictures of the other screens are
our own drawings, with the text set in Noto Sans and Noto Sans CJK (SIL OFL 1.1), made by `tools/gen_screens.py`; the French, Spanish, German,
Japanese and Chinese sentences were not compared word by word with Apple's picture.

The pear is our own artwork, drawn 93 points high (the height of a Mac's logo). The sign and the folder are drawn by code.

A GPU driver that replaces the firmware framebuffer may not be able to draw the splash picture: `vt_drmfb` (drm-kmod) has no `vd_bitblt_argb`. vt(4) then draws its built-in logo (base
`patches/0005-vt-splash-no-argb.patch`); without the check the machine reset when the driver loaded on a muted console.

### The bar

The bar has 1024 steps. The loader fills 0 to 256 from the bytes it has read: the size of the kernel and of every `*_load="YES"` module of
`loader.conf` is taken first. The kernel goes from there to 512 with the pace of xnu. The window server fills the rest by time.
In an update (both variables set) the window of the phase replaces 0 to 1024.

### Keys and boot-args

| key | boot-args | what the loader sets |
|---|---|---|
| Shift | `-x` | `kern.safeboot=1`, `pear.safeboot=1` |
| Cmd-V | `-v` | `boot_mute=NO`, `boot_verbose=YES` |
| Cmd-S | `-s` | `boot_single=YES` |
| Cmd-R | | `wsbsd.rescue=force` (the rescue menu of the image, [RESCUE.md](RESCUE.md)) |
| Esc | | ours: the FreeBSD loader menu, for rescue |

`name=value` words of `boot-args` become kernel environment variables; the whole string is in `kenv boot-args`. On a PC keyboard Cmd is the
Windows/Super key. Set boot-args from FreeBSD with `printf -- '-v' | efivar -w -n 7c436110-ab2a-4bbb-a880-fe41995c9f82-boot-args`.

`pear_boot=NO` in `/efi/freebsd/loader.env` turns the boot screen off.

### Startup sound: what a PC allows

UEFI has no audio protocol. Ploader plays our `bootsound.wav` through `EFI_AUDIO_IO_PROTOCOL` when the `AudioDxe` driver of
OpenCorePkg (BSD-3-Clause) is on the ESP and the machine has an Intel HD Audio codec; otherwise two tones on the PC speaker. It runs before
the loader, which is as early as a Mac. `StartupMute` = 1 or the mute bit of `SystemAudioVolume` silences it.

## Internet recovery: what it would need

pearOS has no internet recovery. The two screens are in `loader.efi` and are shown today only by boot-args `pear.screen=globe` or
`pear.screen=globe-warning` (then a key continues the start). A recovery needs:

* a trigger in the firmware role: Cmd-Option-R in Ploader (it boots a `PEAROS_IREC` volume today), or no recovery volume on the disk;
* a network stack before the kernel: UEFI's HTTP boot protocols where the firmware has them (wired only; Wi-Fi needs our own network
  chooser and drivers, which a Mac's firmware has);
* a signed recovery image on a server, its verification, and a RAM disk to start it from;
* the globe with the progress of the download, and on failure the globe with the warning, an error code and the address.

## What matches `boot.efi` and the Mac

Matches: black screen; the logo's size and place; the bar (234x6, x2 on HiDPI, its place and greys); no text; Shift, Cmd-V, Cmd-S, Cmd-R;
`boot-args` from Apple's NVRAM variable, `name=value` included; the phases of an update; the panic record in NVRAM, the dialog for 10 s or
until a key, `-no_panic_dialog`; the prohibitory sign that stays; the install screen's bar, line of text and words.

## Where we differ from a Mac

* Flicker: when the firmware console sets its video mode early in `loader.efi`, the screen can be black for a moment before the logo is drawn
  again. CI run 51490415827 caught it (the check "no black or text frame after the logo" failed; all other checks passed); the run before
  did not. Open. `boot.efi` shows no such frame.
* The FreeBSD menu left with Esc printed `can't load 'kernel'` in one test; typing `boot` at the prompt started the system.

* The bar moves while the loader reads (a Mac's stays empty until the kernel runs).
* Cmd-X, Cmd-K, Cmd-minus, Cmd-Option-P-R (NVRAM reset), D (diagnostics) and internet recovery are not handled by the loader.
* `boot.efi` reads which keys are down at one instant; UEFI gives keystrokes, so the loader collects them from its first moment until it
  starts the kernel (about two seconds here). The test presses the keys again every 0.8 s; holding a key on real hardware relies on the
  keyboard's repeat and was not tried on a real machine. Option alone in Ploader and the folder with a question mark were compiled, not run.
* The startup sound was not heard or measured in any test.
* Modifiers held alone (Shift, Option) need firmware that reports partial keystrokes (UEFI 2.3). Keys are read while the loader runs; a key
  pressed only before the firmware started the keyboard is not seen.
* The prohibitory sign of the kernel comes when mounting the root fails, not after 60 seconds.
* `AudioDxe` is not yet put on the ESP by the image build, so on the image the sound is the PC speaker's.
* The install screen is drawn by the kernel, not by a program over the window server, and its font is Noto Sans. The thresholds between
  "Less than a minute", "About a minute", "About N minutes" and hours are ours (the strings are Apple's).
* After five panics in a row we do not go to recovery. The panic dialog was tested in QEMU only; on real hardware writing NVRAM during a
  panic depends on the firmware's runtime services.
* The panic record is our text, not Apple's binary panic log.
* `loader.efi` is not yet installed as `/System/Library/CoreServices/boot.efi`.
* BIOS boot is FreeBSD's: no boot screen keys, only the logo of the kernel.

## Time of the cache disk mount (2026-12-24)

`rc.d/wsbsd_macdeps` took 96 to 112 s of a boot; it now takes 23 to 37 s on the same private VM. 65 s of a cold boot were one quadratic `sed` in `plist_key` (the whole property list joined into one line); it is an `awk` scan now (`iso/test/macdeps-plist.sh`). The links into the read-only disk are made with `cp -Rs` instead of one shell loop iteration per file. The script logs the seconds of every step to `/var/log/wsbsd_macdeps.log`.

## Test

CI of `pearOS-bsd/base` runs every scenario below on each build (`tests/bootscreen.py`); run it by hand with:

    sh tests/mkbootimg.sh OUT boot.img            # on FreeBSD: our base and kernel
    python3 tests/bootscreen.py boot.img shots    # QEMU + OVMF: every key, BIOS too; screen shots in shots/
