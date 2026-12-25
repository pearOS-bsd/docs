# Rescue watchdog

When the desktop does not come up (black screen with a cursor, a menu bar and nothing else) nothing on the screen can be read: the window server owns the KMS console and, until this work, did not
switch virtual consoles at all.  The job `org.pearos.rescue` (iso repo, `launchd/libexec/wsbsd_rescue`, installed as `/usr/libexec/pearos/boot/wsbsd_rescue` and `/usr/sbin/pearos-rescue`) watches the desktop and, when it fails, collects the logs and gives the console back to a text menu.
It uses `/bin/sh` and the FreeBSD base system only: no cache disk (MACCACHE), no Apple file.

## What it does

* Starts early (`REQUIRE: mountcritlocal`, before `macdesktop`), runs as a daemon (`wsbsd_rescue _watch`).
* After the grace period it checks every 20 s: WindowServer is alive and, when an account is on the screen (`/var/run/wsbsd/console` not empty), Dock and Finder; when the login window is expected,
  loginwindow.  Missing in 2 consecutive checks = failure.
* At once on a death line (`pid N (Dock) ... exited on signal`, or darwinator's `Dock[N] died of signal`, in `dmesg` or `/var/log/messages`) for WindowServer, Dock, Finder, loginwindow, when the
  process is still missing 10 s later (launchd gets time to start it again).
* On a failure: bundle in `/var/log/pearos-rescue/<time>/` (ps, dmesg, kldstat, mount, MACCACHE state, ifconfig, pciconf -lv, last 200 lines of messages, WindowServer / session / launchd logs, death lines),
  line in `/var/log/pearos-rescue.log`, stops the desktop (WindowServer gets SIGTERM, which puts the VT back to text mode; SIGKILL after 5 s), starts a login on ttyv1 (`getty`, alex / pear, `su` for root) and the
  menu on ttyv2, and switches to it (`vidcontrol -s 3`).

## The menu (ttyv2)

1 crash summary and last log lines; 2 retry (stops what is left, `macdesktop onestart`, `wsbsd_macstack onestart` of `/usr/libexec/pearos/boot`, back to ttyv0); 3 safe mode (software compositor on the console framebuffer
= `/var/run/wsbsd/nokms`, an empty tmpfs over `/System/Library/LaunchAgents` so that the GNUstep programs start instead of the Mac stack) or a plain text login; 4 root shell (`exit` returns); 5 DHCP on every
Ethernet interface and, only when chosen on the console, sshd (password login of alex / pear, root cannot log in); 6 addresses + copy of the bundle to a partition you name (the boot medium needs the word
YES); 7 reboot; 8 power off.

## Manual trigger

`pearos-rescue trigger | status | logs`; or write a line to the FIFO `/var/run/pearos-rescue.trigger`; or type `crashlog` in Spotlight (no Return, no Launch Services; apps/spotlight-cocoa);
or Ctrl+Option+Command+Esc (handled in WindowServer, `src/evdev.c`; Command+Option+Esc alone stays Apple's Force Quit).  Works in every VM.
Security: the FIFO is `root:<login group of alex>`, mode 0620.  Whoever can write to it moves the local console to a menu with a root shell.  alex can `su` to root anyway; it is a physical-console feature.

## Tunables (kenv / `/boot/loader.conf`; `/etc/pearos.conf` names in brackets)

| name | default | meaning |
|---|---|---|
| `wsbsd.rescue` [`wsbsd_rescue_mode`] | 1 | `0` = off, `1` = on, `force` = also in the test VMs |
| `wsbsd.rescue_grace` [`wsbsd_rescue_grace`] | 300 | seconds from boot before the periodic check starts |
| `wsbsd_rescue_enable` | YES | `/etc/pearos.conf` |

Test VMs (`smbios.system.product` = `wsbsd-*`, i.e. wsbsd-ci and wsbsd-gl): the automatic trigger only writes the bundle and the log, never touches the console, unless `wsbsd.rescue=force`.

## Console switching (WindowServer)

WindowServer keeps its VT in `K_RAW` + `KD_GRAPHICS` + `VT_PROCESS`.  In `K_RAW` the kernel never sees Ctrl+Alt+Fn, so those keys did nothing (no code anywhere called `VT_ACTIVATE`).  Fixed in
WindowServer `src/evdev.c` + `src/vt_switch.c` (branch `fix/ctrl-alt-fn-vt-switch`): Ctrl+Alt+F1..F12 now calls `VT_ACTIVATE`, the existing SIGUSR1/SIGUSR2 release/acquire handling does the rest, and
the way back (Alt+F1 from a text VT) is the kernel's.

## Tests

`iso/test/rescue-check.sh` (CI: syntax, shellcheck, build.sh installs it, no cache-disk dependency, the death-line pattern against real line formats); `tests/rescue/rescue-vm.sh` (a pearOS VM: provoke
failures, with and without the cache disk).
