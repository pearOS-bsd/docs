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
| 4 | `/bin/sh` | open: needs the switch (the system root has no `/bin` yet) |
| 5 | Commands need `darwinator` and `dyld` before they run | open: needs the switch; the image keeps FreeBSD's static `/rescue` (only `rescue/init` is removed) |
| 6 | `/etc/pam.d` is read by FreeBSD programs (`sshd`, `login`, `sudo`) and by Mach-O ones; the files name different modules | half done: `base` patches/0006 (libpam reads `/usr/libexec/pearos/bsd/etc/pam.d`), `iso` moves FreeBSD's files there with such a base (next base tag); Apple's files are not installed at `/etc/pam.d` of the running system yet |
| 7 | ~~`su`: `pam_opendirectory` needs `OpenDirectory.framework`~~ | done: `Security/opendirectory` (below) |
| 8 | `Security.framework` in the root has two calls | open: the framework needs Foundation, which the root does not have (same for `dscl`) |
| 9 | ~~`nohup`~~ | done: the launchd of d answers `_vprocmgr_switch_to_session("Background")` |
| 10 | `ipcs` done (`kern.sysv.ipcs.*` in darwinator); left: `netstat -s`, `memory_pressure`, `nvram`, `mount -t X` | the sysctls and services listed in [APPLE-CMDS.md](APPLE-CMDS.md) |
| 11 | Many tools have no differential case (`ps`, `sysctl`, `ifconfig`, `mount`, `reboot`, `shutdown`, `passwd`, ...) | cases for `ps`, `pgrep`, `sysctl`, `mount`, `df`, `ifconfig`, `route`, `netstat`, `date`, `passwd`, `su`, `shutdown` in `cmds` tests/cases/boot.txt (run by its CI); not replayed on pearOS |
| 12 | `APPLE_CMDS` is unset by default in `iso` | done: `cmds` publishes the release `apple-cmds`; `iso` takes it by default (`APPLE_CMDS=none` leaves it out; with the release's tree the commands stay out of the PATH) |

## Order
1. Blocker 1 on a VM (commands still in their own folder).
2. Cases for the tools the boot uses (11); gaps 7 to 10.
3. Move the FreeBSD tools and PAM files aside (3, 6), scripts to full paths (2); boot and test with `/bin` still FreeBSD's.
4. Only then put Apple's commands at the paths, one folder at a time (`/usr/bin`, `/usr/sbin`, then `/sbin`, `/bin`).

## State, 2026-12-25 (second pass)
Nothing was switched: the condition (a VM boots with launchd **and the desktop works** with the commands at their paths, without the Mac cache) cannot be met yet.
The desktop's frameworks still come from the cache disk ([CACHE-FREE.md](CACHE-FREE.md)); without it (`use_cache=0`) there is no desktop to test, and blockers 2 to 6
are not done.

Done on a private VM (ISO of 2026-12-19 with its cache disk, new module and launchd loaded; not an image build):

| check | before | after |
|---|---|---|
| `nohup echo quiet` | `can't detach from console: Invalid argument` | runs, exit 0 |
| `ipcs -M`, `-S`, `-Q` | no `kern.sysv.ipcs.*` | FreeBSD's limits in the Mac's layout |
| `darwinator/tests/c/sysvipc.c` | | the same 12 lines as macOS 26.7.2 |

The limits are the machine's own (`shmmax` 536870912 here, 4194304 on the Mac). The full replay of the 869 cases was not repeated.

`su` (blocker 7): there is no `OpenDirectory.framework` of ours. Apple's `pam_opendirectory` needs `ODNodeCreateWithNodeType`, `ODNodeCopyRecord`,
`ODNodeCopyUnreachableSubnodeNames`, `ODRecordVerifyPassword`, `ODRecordAuthenticationAllowed`, `ODRecordChangePassword`, `ODRecordCopyValues`,
`ODRecordSetNodeCredentialsWithBootstrapToken`, `ODPasswordExpire`, `kODSessionDefault` and the `kODAttributeType*`/`kODError*` constants. It has to be a client of
the protocol `opendirectoryd` of d already serves.

### Blocker 7, done 2026-12-25
`Security/opendirectory` is our `OpenDirectory.framework` with `CFOpenDirectory`: the C calls, on Apple's wire to
`com.apple.system.opendirectoryd.api`. Against Apple's `opendirectoryd` it prints the same as Apple's framework
(`tests/test.sh`, macOS 26.7.2), and Apple's `pwpolicy` prints the same with either framework there.

In a root without the dyld cache (private FreeBSD 14.5 VM, `use_cache=0`, `tests/su-cases.sh`):
* `su`: root to a user; wheel user to root and to a user with the right password; wrong password, unknown user and a
  non-wheel user to root are refused.
* `pwpolicy` (Apple's program, copied to the test VM only, with a one-function stand-in for `ServerInformation`):
  `-authentication-allowed`, `-getpolicy`, `-getglobalpolicy`, `-getaccountpolicies`, `-gethashtypes`, unknown user.
  Policies are empty: there is no password policy.

Needed in the root besides the libraries: `pam_*` built with `NOFOUNDATION=1` (`Security/build-pam.sh`), Mac's
`/etc/pam.d/su`, all files owned by root (OpenPAM refuses others), `su` mode 4555, and a darwinator with the
`getrlimit` flag fix (an older module makes every `fopen` fail, so OpenPAM reads no configuration).
Not done: `dscl` (it uses `DirectoryService.framework`, not OpenDirectory), password changes, the Objective-C classes
(`dscacheutil`); the image does not install the pam modules or `su` in the system root yet.

### Blocker 3: programs that run a tool by its path
Found by a text search for `"/bin/...`, `"/sbin/...` and `/usr/(s)bin` in our C, Objective-C, Swift and Python sources (tests and `upstream/` left out). These mean
FreeBSD's tool and must change before Apple's takes the path:

| file | runs |
|---|---|
| `apps/controlcenter-cocoa/CCPlatform.c` | `ifconfig`, `mixer`, `ngctl` |
| `d/bsd/airportd` (`main.m`, `WSWiFiWpaBackend.m`) | `ifconfig` |
| `d/darwin/launchd/launchd.c` | `chroot -u -g` (FreeBSD's options) |
| `apps/finder-cocoa` (`FCGetInfo.m`, `FCGoTo.m`, `main.m`) | `getfacl`, `setfacl`, `mount_nfs`, `mount_smbfs`, `tar` |
| `apps/loginwindow` (`LoginWindow.m`, `session/SessionEvents.m`) | `shutdown -p`, `acpiconf`, `pkill` |
| `AppKit/back-wsd` (`WsdMenuBar.m`, `WsdWorkspace.m`) | `acpiconf`, `shutdown`, `pgrep` |

Also: `apps/activitymonitor`, `terminal`, `console`, `archiveutility` run `ps`, `sh`, `tail`, `tar`, which exist on both but differ in options or output.

The other way, a per-program root in `darwinator` (Mach-O programs see Apple's `/bin`, FreeBSD programs their own), avoids 2 to 4
and 6, but keeps FreeBSD files on the disk at those paths.

## su in the image's system root, 2026-12-25 (third pass)

`iso` tools/system-root-login.sh puts `su` (4555), `id`, the PAM modules and the Mac's `/etc/pam.d` in `/usr/share/pearos/system-root`.
The stacks come from Apple's open source and are byte for byte the files of macOS 26.7.2: `su` (shell_cmds `su/su.pam`), `login.term`, `passwd`, `chkpasswd`
(system_cmds, staged by `cmds`), `other` (OpenPAM, with `pam_deny` built by `Security`), `checkpw`.
`login` is left out: it names `pam_krb5`, `pam_ntlm` and `pam_mount`, which are not built, and OpenPAM refuses a stack with a missing module.

Tested: the system root built from `main` with the lines of `iso` (run by hand, not a whole image build), on a private FreeBSD 14.5 VM, `use_cache=0`,
launchd of d and `opendirectoryd` in the root, `Security/opendirectory/tests/su-cases.sh`: all seven cases as expected. `/bin/sh` for that test was
Apple's from `cmds`, copied into the test root: the system root has no `/bin`.

### FreeBSD's PAM stacks (blocker 6)

`base` patches/0006 replaces `/etc/pam.d/` and `/etc/pam.conf` in OpenPAM's search path with `/usr/libexec/pearos/bsd/etc/pam.d/`
(`/usr/local/etc` stays). Tested with libpam built from the patched source on a throwaway VM (`base` tests/pam-stacks.sh): with decoy stacks in
`/etc/pam.d`, right and wrong passwords of `sshd`, `login` and `system` answer correctly; `sshd` public key login and `su` work.

### dscl

Not done. It links `DirectoryService.framework` (about 60 `ds*` calls, among them `dsDoDirNodeAuth`) and `Foundation.framework`; without Foundation
in the root it cannot load, so the framework alone could not be tested.
