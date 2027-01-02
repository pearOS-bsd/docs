# launchd as process 1

`/sbin/launchd` is process 1. FreeBSD's rc(8) and init(8) are not in the image. No ISO has been built from these
sources; the setup was tested on test images booted in VMs.

## What a Mac does

`/sbin/launchd` of macOS 26.7.2 carries its boot description in the section `__TEXT,__config`, an XML property list
(`otool -s __TEXT __config /sbin/launchd`):

* `Boot`: boot tasks that launchd runs itself before it loads any daemon (`fsck`, `mount-phase-1`, `data-protection`,
  `mount-phase-2`, `init_featureflags`, `tzinit`, `dirhelper`, `dirs_cleaner`, `rc.server`, `rc.netboot`, `rc.cdrom`,
  `pre-reboot`, `shutdown-stall` ...). Keys: `Program`, `ProgramArguments`, `RequireSuccess`, `RequireRun`,
  `AllowCrash`, `Async`, `RebootOnSuccess`, `PerformInBaseSystem`, `PerformAfterUserspaceReboot`, `SkipInNetBoot`,
  `AssumeSingleUserSuccess`.
* `Bootstrap.Paths`: `/System/Library/LaunchDaemons` (then the cryptex and MDM folders). `ChildDefaults.PATH` is
  `/usr/bin:/bin:/usr/sbin:/sbin`.
* Daemons have no start order. A daemon that needs something asks for it (a Mach service exists before its job runs) or
  waits. `StartInterval` and `StartCalendarInterval` replace cron (`com.apple.newsyslog` runs at minute 30).

We do the same: ordered boot tasks, everything else a property list in `/System/Library/LaunchDaemons`.

## One launchd, a Mach-O program as process 1

As on a Mac, one program is process 1 and serves the Mach bootstrap: `d/darwin/launchd` (`launchd.c` with the duties of
`pid1/` built into it; `pid1/darwin.h` holds the Darwin declarations, `pid1/plist.c` has its own small XML reader
there). It serves its port while the boot tasks run, then loads the daemons; those with `MachServices` become Mach jobs.
`/usr/libexec/pearos/launchd-mach` is a link to it. The static native program of `pid1/` is the same code without the
Mach side.

State on 2027-01-02:

* `darwinator` main: process 1 may be a Mach-O program (the native system call vector is taken from the kernel, and
  process 1 starts through its dyld before `kern.darwinator.dyld` is set). Test `tests/c/machinit.c`.
* `d` main: the merged program. It behaves as before when it is not process 1.
* `iso` branch `feat/one-launchd`, not merged: our `/usr/lib` and dyld are the system's, the ELF starter moves to
  `/usr/local/libexec/dyld`, `/sbin/launchd` is the Mach-O program, `init_path="/sbin/launchd:/sbin/launchd.fbsd"`.

Tested on the test image with a PEAROS kernel made of the image's darwinator commit plus the two process 1 commits:
boot, login window, typed password, desktop, `shutdown -r`, login again, `shutdown -p`, KeepAlive restart, reload on
SIGHUP with a StartInterval job, and `domains.sh`, `timers.sh`, `one-instance.sh`, `pid1/test/dryrun.sh` and
`pid1/test/timers.sh`. `demand.sh` (4 checks) and `many-jobs.sh` (the last job does not start) fail the same way with
the launchd from before the merge.

Before `iso` can be merged:

* `base/freebsd.conf` pins a darwinator without the process 1 commits. With it a Mach-O init does not work, and the
  `init_path` fallback does not help (the fallback is taken only when the file cannot be executed).
* darwinator main has a sandbox that the image's content does not satisfy: `pboard` ends with `com.apple.pboard:
  profile not found`, and every program of the session then crashes in `CFPasteboardSetTelemetry`. Seen with the
  merged launchd; it does not happen with the image's darwinator commit.

Not tested: single user, the loader fallback, arm64.

Differences from a Mac:

* `launchd-mach -l` (our own request) stands in for `launchctl bootstrap`, which adds the services of the session.
* `/sbin/launchd.fbsd` exists only as the fallback while this is developed.
* `ps` shows process 1 as `[launchd]`; a Mac shows `/sbin/launchd`.
* The boot tasks of `boot.plist`, `/etc/ttys` gettys and single user through SIGTERM are FreeBSD's duties of process 1;
  a Mac does them in other programs.

`iso/overlay/boot/loader.conf` on iso main still starts the native program and `boot/wsbsd_launchd` starts the Mach-O
one later.

## A killed daemon comes back (Mach launchd, 2026-12-29)

As on a Mac, a job's Mach service port outlives the job: launchd asks for the receive right back at check-in
(darwinator `MACH_NOTIFY_PORT_DESTROYED`), clients keep their send rights, and the next message starts the job.
`ResetAtClose` keeps the port-death behaviour. Details and test: `d`, `darwin/launchd/README.md`,
`darwin/launchd/test/demand.sh`. Process 1's daemons have no Mach services; they come back through their `KeepAlive`
(not killed one by one in a live system yet).

## Periodic work

macOS 26.7.2 has no `periodic(8)`: no `/etc/periodic`, no `/usr/sbin/periodic`, no `periodic-*` job (same on 27.0). Its
periodic work is separate launchd jobs, and cron is kept for the crontabs of users. We do the same; FreeBSD's
`/etc/crontab`, `/etc/periodic` and `periodic` are removed (`iso/launchd/no-rc.sh`).

| job | keys on macOS | here |
|---|---|---|
| `com.vix.cron` | `KeepAlive` `PathState` `/etc/crontab`, `QueueDirectories` `/usr/lib/cron/tabs` | the same; `cron -n` because FreeBSD's detaches |
| `com.apple.newsyslog` | minute 30, `Nice` 1 | the same |
| `com.apple.tmp_cleaner` | `Hour` 0, `Nice` 1; `/tmp` files untouched for 3 days | the same, our own script |
| `com.apple.atrun` | disabled, every 30 s | the same |
| `com.apple.locate` | disabled, Saturday 03:15 | the same |

The folders are the Mac's: `/usr/lib/cron` -> `../../var/at`, crontabs in `/var/at/tabs` (`/var/cron/tabs` links there).

Timer keys, measured with user agents on macOS 26.7.2 and 27.0:

* `StartInterval` N: first run N seconds after the load, then N seconds after the end of each run.
* A time that comes while the job runs is missed, for both keys.
* A job is not started again sooner than `ThrottleInterval` (10 s).
* After a sleep or a step of the clock a calendar job runs once.

`StartCalendarInterval` is **not** matched the way `launchd.plist(5)` (or the old launchd-842) says. launchd gives the
dictionary to the `UserEventAgent` plug-in `com.apple.cts`, which makes `NSDateComponents` of it and asks
`-[NSCalendar nextDateAfterDate:matchingComponents:options:]` (option `NSCalendarMatchNextTime`). Evidence: the
plug-in of macOS 27.0 (`-[CTSCalendarInterval initWithToken:andEvent:]`, `parseComponent:inEvent:`,
`setEveryMinuteIfNothingElseSet`, `resetFireDate`, read with Zword), the job runs seen on the Mac (`{Hour 3}` loaded
before 03:00 runs at 03:00, not every minute of the hour), and Foundation itself (`d`, `test/calendar-oracle.m`; all 1803 recorded answers are the same on 26.7.2 and 27.0). On 26.7.2 a user agent with `Hour` = the current hour, loaded at :26, did not run; one with `Minute` = two minutes ahead did.

| dictionary | runs |
|---|---|
| empty | every minute |
| `Minute` 30 | every hour at :30 |
| `Hour` 3 | 03:00, once a day |
| `Day` 15, `Minute` 30 | 00:30 on the 15th |
| `Month` 3 | 1 March 00:00 |
| `Weekday` 1 (0 and 7 are Sunday) | Monday 00:00 |
| `Weekday` 1, `Minute` 30 | every hour of Monday at :30 |
| `Weekday` with `Day` or `Month` | `Day` and `Month` are not looked at |
| `Day` 31, no `Month`, in a month without it | 00:00 on the 1st of the next month |
| `Day` and `Month` that no year has (30 February, also 29 February) | both are dropped |
| `Hour` 2 `Minute` 30 on the day the clock skips it | 03:00 |
| `Hour` 1 `Minute` 30 on the day it comes twice | once |
| a value out of range or not an integer | that key is dropped, the others stay |

`d` `darwin/launchd/caltime.h` has these rules; `test/calendar.py check` compares it with 1803 recorded answers of
Foundation (three time zones, CI).

Both launchds do this (`d`, `darwin/launchd/README.md`). The Mach launchd also loads `/Library/LaunchAgents` and
`~/Library/LaunchAgents` of the account on screen, as that account.

Tested: `pid1/test/timers.sh` on FreeBSD (CI: calendar times, a live run, FreeBSD's cron started by a new crontab),
`test/timers.sh` with the Mach launchd on a pearOS test image (private tree, an agent as `nobody`). Not tested: an
image built from these sources, a real sleep, `~/Library/LaunchAgents` in a desktop session.

## Removing rc

`iso/launchd/no-rc.sh ROOT` runs at the end of the image build. It removes `/etc/rc*`, `/etc/rc.d`,
`/etc/defaults/rc.conf`, `netstart`, `network.subr`, `pccard_ether`, `/usr/local/etc/rc.d`, `service`, `sysrc`,
`/sbin/init`, `/rescue/init`, `bsdconfig`, `bsdinstall`, `etcupdate`, `mergemaster`, `freebsd-update`, `nuageinit` and
the Hyper-V scripts that need rc. It fails the build when a remaining script or configuration file still calls rc
(`iso/test/no-rc.sh`).

| source of rc files | what |
|---|---|
| `base.txz` | `/etc/rc*`, `/etc/rc.d`, `service`, `sysrc`, `init`, installers and updaters; the tarball is left as built (its boot test uses `init`) |
| packages copied from the build machine (`tools/guesttools.sh`) | `/usr/local/etc/rc.d/{vboxguest,vboxservice,vmware-guestd,vmware-kmod}` |
| `pkg install` by the user | `/usr/local/etc/rc.d/*`; inert, so a package's daemon needs a property list in `/Library/LaunchDaemons` |

`/sbin/resolvconf` and `/usr/libexec/save-entropy` still name rc and are accepted: openresolv calls `service` only to
restart a subscribing daemon (none in the image), and `save-entropy` reads `rc.conf` only if it exists.

`/etc/devd.conf` is our file: new wired interfaces go to `boot/dhcp`, ACPI suspend and resume to `boot/power`, which
acknowledges with `acpiconf -k 0`.

## Process 1 duties

| duty | how |
|---|---|
| console | opens `/dev/console`; log in `/var/log/launchd-pid1.log` |
| reaping | waits for every child, orphans included (`procctl` reaper) |
| boot tasks | `/System/Library/xpc/launchd.plist`, ordered array `Boot` |
| daemons | `/System/Library/LaunchDaemons`, `/Library/LaunchDaemons` |
| single user | see below |
| ttys | the `on` lines of `/etc/ttys` get a getty, respawned (serial console only; the screen belongs to the window server) |
| shutdown | `INT` reboot, `USR1` halt, `USR2` power off, `WINCH` power cycle, `TERM` single user, `HUP` reread. Shutdown tasks, then TERM to every job, `ExitTimeOut` (20 s), KILL, sync, unmount, `reboot(2)` |

`shutdown(8)`, `reboot(8)`, `halt(8)` and the desktop's Shut Down signal process 1.

Every job and boot task gets the limits, priority and umask of the login class `daemon` of `/etc/login.conf`, then the
job's own `SoftResourceLimits`, `HardResourceLimits`, `Umask` and `Nice`.

## Single user

Boot with `-s` (loader `boot -s`, or `boot_single="YES"`). launchd runs only the boot tasks marked
`PerformInSingleUser` and gives a root shell on the console. The root stays as the loader mounted it (`mount -uw /` to
write). Leaving the shell continues the normal boot.

## Job format

Keys process 1 reads: `Label`, `Program` / `ProgramArguments`, `RunAtLoad`, `KeepAlive` (boolean or
`SuccessfulExit`), `ThrottleInterval`, `EnvironmentVariables`, `UserName`, `WorkingDirectory`, `StandardOutPath`,
`StandardErrorPath`, `Disabled`, `StartInterval`, `StartCalendarInterval`, `QueueDirectories`, `KeepAlive` `PathState`,
`ExitTimeOut`. Plain XML property lists. The timer keys are in [Periodic work](#periodic-work).

* A property list with `MachServices` is not started by process 1; the Mach launchd loads it.
* A daemon runs in the foreground (no forking, no pid file of its own).
* Set-up work is done at the start of the daemon's script, then `exec`. Waiting for something is done there with a time
  limit.
* No script sources `/etc/rc.subr` or uses `service`, `sysrc` or `rc.conf`. Settings are shell variables (`wsbsd_*`) in
  `/etc/pearos.conf`.

Files: property lists `iso/launchd/LaunchDaemons/`, scripts `iso/launchd/libexec/` (installed to
`/usr/libexec/pearos/boot/`), boot tasks `iso/launchd/boot.plist` (installed as `/System/Library/xpc/launchd.plist`).

## What runs

Boot tasks (`boot/early` unless named): `sysctl` (before and after modules), `hostid`, `prng`, `kernel-modules`, `fsck`,
`mount-phase-1`, `mount-phase-2`, `enable-swap`, `private-volumes`, `devfs-rules`, `ldconfig`, `utx-boot`,
`wsbsd_overlay`, `wsbsd_machrun`, `wsbsd_macdeps`, `wsbsd_applecmds`, `wsbsd_gpu`. Shutdown tasks stop `macdesktop`,
`wsbsd_macstack` and `wsbsd_rescue` and run `utx-shutdown`.

Daemons in `/System/Library/LaunchDaemons`:

| job | what |
|---|---|
| `org.freebsd.devd` | `devd -f` |
| `org.pearos.network` | hostname, loopback, DHCP on wired interfaces, resolver (`configd` takes over, see [CONFIGD.md](CONFIGD.md)) |
| `org.pearos.wifi`, `com.apple.airportd` | Wi-Fi |
| `org.pearos.mdnsd` | FreeBSD's mDNSResponder |
| `com.openssh.sshd` | only with `ssh.enable` |
| `com.apple.syslogd`, `com.apple.newsyslog` | logs |
| `com.apple.tmp_cleaner` | old files of `/tmp` |
| `com.vix.cron` | FreeBSD's cron, only when there are crontabs |
| `com.apple.atrun`, `com.apple.locate` | disabled, as on a Mac |
| `org.freebsd.save-entropy`, `org.freebsd.adjkerntz` | the two FreeBSD duties of its crontab |
| `com.apple.usernoted`, `com.apple.usbmuxd` | |
| `org.pearos.launchd-boot`, `org.pearos.machstack` | the Mach launchd and its jobs |
| `com.apple.WindowServer` | window server and sessions (`macdesktop`) |
| `org.pearos.metal-helper`, `org.pearos.sound`, `org.pearos.bluetooth`, `org.pearos.kbdlight` | hardware |
| `org.pearos.system-records` | |
| `org.pearos.vmtools` | VMware / VirtualBox guest tools, chosen by `smbios.system.product` |
| `org.pearos.rescue` | [RESCUE.md](RESCUE.md) |
| `org.pearos.rootless` | only when the policy module is loaded |
| `org.pearos.nomac` | disabled |

Per-user LaunchAgents are handled by the session launchd `/usr/libexec/launchd`, started by `macdesktop`.

## Tested

In QEMU VMs: boot to the login window and desktop with `/sbin/launchd` as process 1 and no rc file in the root; DHCP,
loopback, syslogd, sshd with `ssh.enable`, devd, `periodic daily` (since replaced), `newsyslog`; `shutdown -r now` and
`shutdown -p now`; a job with `UserName` got the `daemon` class limits and its own `SoftResourceLimits`; single user.
On a UFS root the desktop needs a darwinator with the `fsgetpath` fix for UFS inode numbers.

![desktop without rc](img/launchd-norc-desktop.png)

## Not tested or missing

* No ISO built from these sources.
* Wi-Fi, Bluetooth, iPhone, VMware and VirtualBox guest tools, FreeBSD's `mdnsd`, the devd actions on real hot-plug.
* `static_arp`, `static_ndp`, `stf`, `bridge` and `netoptions` have no replacement: the image configured nothing with
  them.
* There is no `launchctl`: a new or changed property list is read at the next start of its launchd.
* `dirhelper` on a Mac also cleans `/var/folders` (files older than 3 days); ours does not yet.
