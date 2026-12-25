# Apple's commands at `/bin` and `/usr/bin`: what is still needed

Assessment of 2026-12-25. Nothing was switched. The commands stay in `/usr/libexec/pearos/apple-cmds` ([APPLE-CMDS.md](APPLE-CMDS.md)).
Goal: the Mac's commands at the Mac's paths, no FreeBSD file there, no Apple cache. launchd is pid 1 and rc is gone.

## Measured
* Commands on our own root: 789 of 869 cases identical ([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md), last section).
* Names in the `bin` and `sbin` folders: FreeBSD base 974, built by `cmds` 264, in both 237.
* The 33 shell scripts of `iso` (`launchd/`, `overlay/`) call 104 FreeBSD base commands (found by a text scan, so approximate):

| | commands |
|---|---|
| 57 with an Apple command of the same name | awk basename cat chflags chgrp chmod chown cp cut date df dirname dmesg env find fsck grep head hostname id ifconfig install link ln ls md5 mkdir mkfifo mktemp mount mv netstat pgrep pkill ps reboot rm route sed sh shutdown sleep sort stat su sync sysctl tail tar touch tr umount uname uptime wc what yes |
| 47 FreeBSD only (some are shell built-ins) | acpiconf acpidump adjkerntz binmiscctl cd clear conscontrol daemon devctl devinfo devmatch dhclient file freebsd-version geom glabel hccontrol ip6addrctl iwmbtfw kbdcontrol kenv kldload kldstat kldunload ldconfig logger newsyslog ngctl pciconf procstat resolvconf rtlbtfw sockstat ssh-keygen sshd swapon timeout truss type usbconfig utx uuidgen vidcontrol watch wpa_cli wpa_supplicant zfs |

## Blockers

| # | blocker | what to do |
|---|---|---|
| 1 | No image has run with our libraries as the real `/usr/lib` without the cache | build the system root into `/usr/lib` on a test VM, boot, run the replay there |
| 2 | Same name, different behaviour: the scripts use FreeBSD options and output (`ifconfig`, `mount`, `route`, `ps`, `sysctl`, `stat`, `sed`, `date`) | each script: full path to the FreeBSD tool, or rewrite for Apple's; then test it |
| 3 | FreeBSD-only tools and the FreeBSD versions the kernel needs (`ifconfig`, `mount`, `kld*`, `geom`, `zfs`, `wpa_supplicant`) | move to one folder, e.g. `/usr/libexec/pearos/bsd`, and change scripts, launchd jobs, `devd` rules and the C programs that run `/sbin/...` by path (not yet listed) |
| 4 | `/bin/sh` | Apple's `sh` runs `bash` (GPL, shipped with its licence): every `#!/bin/sh` script and `system(3)` of FreeBSD programs then gets it; test the boot and the installer with it |
| 5 | Commands need `darwinator` and `dyld` before they run | both must be ready before the first job or script that uses a command; a broken `dyld` leaves no shell: keep a FreeBSD rescue path (`/rescue`) |
| 6 | `/etc/pam.d` is read by FreeBSD programs (`sshd`, `login`, `sudo`) and by Mach-O ones; the files name different modules | move the FreeBSD consumers to their own folder first, then install Apple's files |
| 7 | `su`: `pam_opendirectory` needs `OpenDirectory.framework` | our OpenDirectory in the root |
| 8 | `Security.framework` in the root has two calls | make `Security/framework` load there (needs Foundation and more) |
| 9 | `nohup` | background session (`_vprocmgr_detach_from_console`) in the launchd of d |
| 10 | `ipcs -M`, `netstat -s`, `memory_pressure`, `nvram`, `mount -t X` | the sysctls and services listed in [APPLE-CMDS.md](APPLE-CMDS.md) |
| 11 | Many tools have no differential case (`ps`, `sysctl`, `ifconfig`, `mount`, `reboot`, `shutdown`, `passwd`, ...) | cases first, for the ones the boot uses |
| 12 | `APPLE_CMDS` is unset by default in `iso` | make the artifact of `cmds` an input of the image build |

## Order
1. Blocker 1 on a VM (commands still in their own folder).
2. Cases for the tools the boot uses (11); gaps 7 to 10.
3. Move the FreeBSD tools and PAM files aside (3, 6), scripts to full paths (2); boot and test with `/bin` still FreeBSD's.
4. Only then put Apple's commands at the paths, one folder at a time (`/usr/bin`, `/usr/sbin`, then `/sbin`, `/bin`).

The other way, a per-program root in `darwinator` (Mach-O programs see Apple's `/bin`, FreeBSD programs their own), avoids 2 to 4
and 6, but keeps FreeBSD files on the disk at those paths.
