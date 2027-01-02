# Apple's commands at `/bin` and `/usr/bin`

The goal is the Mac's commands at the Mac's paths, with no FreeBSD file there and no Apple cache. It is not done. The
commands are installed in `/usr/libexec/pearos/apple-cmds` ([APPLE-CMDS.md](APPLE-CMDS.md)). The condition for
switching is a VM where the desktop works with the commands at their paths without the Mac cache; it cannot be met
while the desktop's frameworks come from the cache disk ([CACHE-FREE.md](CACHE-FREE.md)).

## Numbers

* Commands on our own system root: 789 of 869 cases identical ([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md)).
* Names in the `bin` and `sbin` folders: FreeBSD base 974, built by `cmds` 264, in both 237.
* The shell scripts of `iso` (`launchd/`, `overlay/`) call 104 FreeBSD base commands (from a text scan, so approximate):

| | commands |
|---|---|
| 57 with an Apple command of the same name | awk basename cat chflags chgrp chmod chown cp cut date df dirname dmesg env find fsck grep head hostname id ifconfig install link ln ls md5 mkdir mkfifo mktemp mount mv netstat pgrep pkill ps reboot rm route sed sh shutdown sleep sort stat su sync sysctl tail tar touch tr umount uname uptime wc what yes |
| 47 FreeBSD only (some are shell built-ins) | acpiconf acpidump adjkerntz binmiscctl cd clear conscontrol daemon devctl devinfo devmatch dhclient file freebsd-version geom glabel hccontrol ip6addrctl iwmbtfw kbdcontrol kenv kldload kldstat kldunload ldconfig logger newsyslog ngctl pciconf procstat resolvconf rtlbtfw sockstat ssh-keygen sshd swapon timeout truss type usbconfig utx uuidgen vidcontrol watch wpa_cli wpa_supplicant zfs |

## Blockers

| # | blocker | what to do |
|---|---|---|
| 1 | No image has our libraries as the real `/usr/lib`. A test VM booted that way ([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md)) runs the commands (79 of 869 differ); the desktop cannot, its frameworks exist only in the Mac's dyld cache | frameworks of our own |
| 2 | Same name, different behaviour: the scripts use FreeBSD options and output (`ifconfig`, `mount`, `route`, `ps`, `sysctl`, `stat`, `sed`, `date`) | in each script use the full path to the FreeBSD tool, or rewrite for Apple's; test it |
| 3 | FreeBSD-only tools and the FreeBSD versions the kernel needs (`ifconfig`, `mount`, `kld*`, `geom`, `zfs`, `wpa_supplicant`) | move to one folder, e.g. `/usr/libexec/pearos/bsd`, and change scripts, launchd jobs, `devd` rules and C programs that run `/sbin/...` by path |
| 4 | `/bin/sh` | the system root has no `/bin` yet |
| 5 | Commands need darwinator and dyld before they run | the image keeps FreeBSD's static `/rescue` (only `rescue/init` is removed) |
| 6 | `/etc/pam.d` is read by FreeBSD programs (`sshd`, `login`, `sudo`) and Mach-O ones, and the files name different modules | `base` patches/0006 makes libpam read `/usr/libexec/pearos/bsd/etc/pam.d`; Apple's files are not yet installed at `/etc/pam.d` of the running system |
| 7 | `Security.framework` in the root has two calls | the framework needs Foundation, which the root does not have (same for `dscl`) |
| 8 | `netstat -s`, `memory_pressure`, `nvram`, `mount -t X` | the sysctls and services listed in [APPLE-CMDS.md](APPLE-CMDS.md) |
| 9 | Many tools have no differential case on pearOS (`ps`, `sysctl`, `ifconfig`, `mount`, `reboot`, `shutdown`, `passwd`) | cases for `ps`, `pgrep`, `sysctl`, `mount`, `df`, `ifconfig`, `route`, `netstat`, `date`, `passwd`, `su`, `shutdown` are in `cmds` `tests/cases/boot.txt` (run by its CI); not replayed on pearOS |

## Order of work

1. Blocker 1: the frameworks of our own that the desktop needs.
2. Cases for the tools the boot uses (9), then 7 and 8.
3. Move the FreeBSD tools and PAM files aside (3, 6), scripts to full paths (2); boot and test with `/bin` still
   FreeBSD's.
4. Put Apple's commands at the paths one folder at a time: `/usr/bin`, `/usr/sbin`, then `/sbin`, `/bin`.

## Programs that run a FreeBSD tool by its path

These must change before Apple's tool takes the path (tests and `upstream/` not included):

| file | runs |
|---|---|
| `apps/controlcenter-cocoa/CCPlatform.c` | `ifconfig`, `mixer`, `ngctl` |
| `d/bsd/airportd` (`main.m`, `WSWiFiWpaBackend.m`) | `ifconfig` |
| `d/darwin/launchd/launchd.c` | `chroot -u -g` (FreeBSD's options) |
| `apps/finder-cocoa` (`FCGetInfo.m`, `FCGoTo.m`, `main.m`) | `getfacl`, `setfacl`, `mount_nfs`, `mount_smbfs`, `tar` |
| `apps/loginwindow` (`LoginWindow.m`, `session/SessionEvents.m`) | `shutdown -p`, `acpiconf`, `pkill` |
| `AppKit/back-wsd` (`WsdMenuBar.m`, `WsdWorkspace.m`) | `acpiconf`, `shutdown`, `pgrep` |

`apps/activitymonitor`, `terminal`, `console` and `archiveutility` run `ps`, `sh`, `tail`, `tar`, which exist on both
but differ in options or output.

The other way is a per-program root in darwinator (Mach-O programs see Apple's `/bin`, FreeBSD programs their own). It
avoids blockers 2 to 4 and 6, but keeps FreeBSD files at those paths.

## su and OpenDirectory

`Security/opendirectory` is our `OpenDirectory.framework` with `CFOpenDirectory`: the C calls and the classes (`ODSession`,
`ODNode`, `ODRecord`, `ODQuery`, `ODContext`), asynchronous queries, enumeration and triggers, on Apple's wire to
`com.apple.system.opendirectoryd.api`. `tests/calls.sh` (CI) runs the whole interface with Apple's framework and with ours:
the output is the same, except that Apple's callback query crashes in the test program where ours answers.
Only the system root uses ours. The desktop keeps Apple's: ours has no configuration methods (`ODConfiguration`,
`ODModuleEntry`, `ODMappings`, `ODRecordMap`, `ODAttributeMap`, `-[ODSession configuration...]`, `-[ODNode configuration]`),
which programs reach by selector. On pearOS (2027-01-02) both frameworks print the same in the probes, except for operations
our daemon refuses: Apple's framework says 4100 (not in our request schema), ours 10000 (the daemon's answer). Against Apple's `opendirectoryd` it prints the same as Apple's framework
(`tests/test.sh`, macOS 26.7.2), and Apple's `pwpolicy` prints the same with either framework.

`iso/tools/system-root-login.sh` puts `su` (4555), `id`, the PAM modules and the Mac's `/etc/pam.d` in
`/usr/share/pearos/system-root`. The PAM files come from Apple's open source and are byte for byte those of macOS
26.7.2: `su` (shell_cmds `su/su.pam`), `login.term`, `passwd`, `chkpasswd` (system_cmds, staged by `cmds`), `other`
(OpenPAM, with `pam_deny` built by `Security`), `checkpw`. `login` is left out: it names `pam_krb5`, `pam_ntlm` and
`pam_mount`, which are not built, and OpenPAM refuses a stack with a missing module.

In a root without the dyld cache (`use_cache=0`, `Security/opendirectory/tests/su-cases.sh`), all seven cases pass:
`su` from root to a user, from a wheel user to root and to a user with the right password; wrong password, unknown user
and non-wheel user to root are refused. `/bin/sh` for that test was Apple's from `cmds`, copied into the test root.
`pwpolicy` (Apple's program, copied to the test VM, with a one-function stand-in for `ServerInformation`) answers
`-authentication-allowed`, `-getpolicy`, `-getglobalpolicy`, `-getaccountpolicies`, `-gethashtypes`; policies are empty.

The root needs, besides the libraries: `pam_*` built with `NOFOUNDATION=1` (`Security/build-pam.sh`), the Mac's
`/etc/pam.d/su`, files owned by root (OpenPAM refuses others), `su` mode 4555, and a darwinator with the `getrlimit`
flag fix (without it every `fopen` fails and OpenPAM reads no configuration).

FreeBSD's PAM stacks: `base` patches/0006 replaces `/etc/pam.d/` and `/etc/pam.conf` in OpenPAM's search path with
`/usr/libexec/pearos/bsd/etc/pam.d/` (`/usr/local/etc` stays). `base` `tests/pam-stacks.sh` checks it.

Not done: `dscl` (it links `DirectoryService.framework`, about 60 `ds*` calls, and `Foundation.framework`), password
changes, the Objective-C classes (used by `dscacheutil`).
