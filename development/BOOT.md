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
| startup sound | the firmware; off with NVRAM `StartupMute`, volume and mute bit in `SystemAudioVolume` |

## What pearOS does

| stage | who | what |
|---|---|---|
| firmware role | Ploader | startup sound, Option = picker, blinking folder with `?` when there is no system |
| `boot.efi` role | `loader.efi` | black, pear logo, bar, keys, NVRAM `boot-args`, update phases, prohibitory sign |
| kernel | vt(4) | the same logo (handed over as the splash picture, no clear of the screen), the bar goes on, prohibitory sign when the root file system cannot be mounted |
| desktop | WindowServer | the same screen; the bar runs through its second half until the desktop is up |

The pear is our own artwork, drawn 93 points high (the height of a Mac's logo). The sign and the folder are drawn by code.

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
Windows/Super key. Set boot-args from FreeBSD with `efivar -n 7c436110-ab2a-4bbb-a880-fe41995c9f82-boot-args -a 7 -w -f file`.

`pear_boot=NO` in `/efi/freebsd/loader.env` turns the boot screen off.

### Startup sound: what a PC allows

UEFI has no audio protocol. Ploader plays our `bootsound.wav` through `EFI_AUDIO_IO_PROTOCOL` when the `AudioDxe` driver of
OpenCorePkg (BSD-3-Clause) is on the ESP and the machine has an Intel HD Audio codec; otherwise two tones on the PC speaker. It runs before
the loader, which is as early as a Mac. `StartupMute` = 1 or the mute bit of `SystemAudioVolume` silences it.

## Where we differ from a Mac

* The bar moves while the loader reads (a Mac's stays empty until the kernel runs).
* Cmd-X, Cmd-K, Cmd-minus, Cmd-Option-P-R (NVRAM reset), D (diagnostics) and internet recovery are not handled by the loader.
* Modifiers held alone (Shift, Option) need firmware that reports partial keystrokes (UEFI 2.3). Keys are read while the loader runs; a key
  pressed only before the firmware started the keyboard is not seen.
* The prohibitory sign of the kernel comes when mounting the root fails, not after 60 seconds.
* `AudioDxe` is not yet put on the ESP by the image build, so on the image the sound is the PC speaker's.
* No "time remaining" text: it is for the update program, which does not exist yet.
* `loader.efi` is not yet installed as `/System/Library/CoreServices/boot.efi`.
* BIOS boot is FreeBSD's: no boot screen keys, only the logo of the kernel.

## Test

    sh tests/mkbootimg.sh OUT boot.img            # on FreeBSD: our base and kernel
    python3 tests/bootscreen.py boot.img shots    # QEMU + OVMF: every key, BIOS too; screen shots in shots/
