# Rescue watchdog

When the desktop does not come up, nothing on the screen can be read, because the window server owns the console.
The launchd job `org.pearos.rescue` watches the desktop. On failure it collects the logs and gives the console back to
a text menu. Script: `iso/launchd/libexec/wsbsd_rescue`, installed as `/usr/libexec/pearos/boot/wsbsd_rescue` and
`/usr/sbin/pearos-rescue`. It uses `/bin/sh` and the FreeBSD base system only: no cache disk, no Apple file.

## What it does

* After the grace period it checks every 20 s: WindowServer is alive; when an account is on the screen
  (`/var/run/wsbsd/console` not empty), Dock and Finder; when the login window is expected, loginwindow. Missing in 2
  checks in a row is a failure.
* A death line (`pid N (Dock) ... exited on signal`, or darwinator's `Dock[N] died of signal`, in `dmesg` or
  `/var/log/messages`) for WindowServer, Dock, Finder or loginwindow is a failure if the process is still missing 10 s
  later.
* On failure it writes a bundle to `/var/log/pearos-rescue/<time>/` (ps, dmesg, kldstat, mount, MACCACHE state,
  ifconfig, `pciconf -lv`, last 200 lines of messages, WindowServer, session and launchd logs, death lines), adds a line
  to `/var/log/pearos-rescue.log`, stops the desktop (SIGTERM to WindowServer, which puts the VT back to text mode;
  SIGKILL after 5 s), starts a login on ttyv1 (`getty`, `su` for root), starts the menu on ttyv2 and switches to it
  (`vidcontrol -s 3`).

## The menu

1. Crash summary and last log lines.
2. Retry: stop what is left, run `macdesktop` and `wsbsd_macstack` again, go back to ttyv0.
3. Safe mode: software compositor on the console framebuffer (`/var/run/wsbsd/nokms`, an empty tmpfs over
   `/System/Library/LaunchAgents` so that the GNUstep programs start instead of the Mac stack), or a text login.
4. Root shell (`exit` returns).
5. DHCP on every Ethernet interface and, only when chosen on the console, sshd (password login of the user; root
   cannot log in).
6. Show addresses and copy the bundle to a partition you name (the boot medium needs the word YES).
7. Reboot.
8. Power off.

## Manual trigger

Any of these:

* `pearos-rescue trigger` (also `status`, `logs`);
* write a line to the FIFO `/var/run/pearos-rescue.trigger`;
* type `crashlog` in Spotlight (no Return);
* press Ctrl+Option+Command+Esc (WindowServer `src/evdev.c`; Command+Option+Esc alone stays Force Quit).

The FIFO is `root:<login group of the user>`, mode 0620. Whoever can write to it moves the local console to a menu
with a root shell. It is a physical-console feature.

## Settings

| name | default | meaning |
|---|---|---|
| `wsbsd.rescue` (kenv, `/boot/loader.conf`), `wsbsd_rescue_mode` (`/etc/pearos.conf`) | 1 | `0` off, `1` on, `force` also in test VMs |
| `wsbsd.rescue_grace`, `wsbsd_rescue_grace` | 300 | seconds from boot before the periodic check starts |
| `wsbsd_rescue_enable` (`/etc/pearos.conf`) | YES | |

In test VMs (`smbios.system.product` = `wsbsd-*`) the automatic trigger only writes the bundle and the log, unless
`wsbsd.rescue=force`.

## Console switching

WindowServer keeps its VT in `K_RAW`, `KD_GRAPHICS` and `VT_PROCESS`. In `K_RAW` the kernel does not see
Ctrl+Alt+Fn, so WindowServer handles it: Ctrl+Alt+F1..F12 calls `VT_ACTIVATE` (`src/evdev.c`, `src/vt_switch.c`), and
the SIGUSR1/SIGUSR2 release and acquire handling does the rest. The way back (Alt+F1 from a text VT) is the kernel's.

## Tests

* `iso/test/rescue-check.sh` (CI: syntax, shellcheck, `build.sh` installs it, no cache-disk dependency, the death-line
  pattern against real lines).
* `tests/rescue/rescue-vm.sh` (in a pearOS VM: provoke failures, with and without the cache disk).
