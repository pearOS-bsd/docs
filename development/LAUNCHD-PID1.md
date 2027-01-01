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

## Two launchd programs, and the way to one

A Mac has one `/sbin/launchd`, a Mach-O program that is process 1 and serves the Mach bootstrap. The image still has
two programs (decided 2027-01-01: they become one, as on a Mac):

* `/sbin/launchd` is a static native FreeBSD program (`d/darwin/launchd/pid1/`). It needs only the root file system. It
  runs the boot tasks, loads the property lists, supervises the daemons, owns the ttys, reaps orphans and shuts down.
* The Mach bootstrap server is the Mach-O launchd (`d/darwin/launchd/launchd.c`), installed as
  `/usr/libexec/pearos/launchd-mach` and started by process 1 once the Mac side is ready. The name differs so that
  `pkill -x launchd` in a script does not reach process 1. libxpc only asks that the bootstrap port answers as process
  1, which darwinator does.

`iso/overlay/boot/loader.conf` sets `init_path="/sbin/launchd"`. There is no fallback in the image.

### A Mach-O process 1 works (branch `feat/macho-init` of darwinator, 2027-01-01, not merged)

* The kernel side: process 1 has no system call vector of its own to copy, so darwinator takes the kernel's native one
  by name (amd64 only; arm64 keeps that symbol static and still refuses). Process 1 starts through its dyld also with
  `kern.darwinator.dyld=0`.
* The user side: pearOS' `dyld` and `libSystem` (`libsystem` `tools/full.sh`: 43 libraries, no unresolved import)
  installed in `/usr/lib` of the root disk. No dyld cache is needed or present when process 1 starts.
* Tested in a FreeBSD 14.5 VM overlay with darwinator preloaded and `init_path="/root/pid1probe:/sbin/init"`
  (`tests/lab/pid1probe.c`): process 1 is a dynamic Mach-O program, `getpwnam` answers without opendirectoryd, it sets
  the bootstrap port, `posix_spawn` of an ELF shell works, and it can `execv` `/sbin/init`. `tests/c/machinit.c` is the
  same without dyld.
* Recovery while developing: `init_path` is a colon separated list, so a program that cannot be executed falls back to
  the next one. A program that starts and then dies panics the kernel: set `init_path` at the loader prompt.
* Not tested: a pearOS image (the PEAROS kernel with darwinator built in), `/usr/lib/dyld` of the image (an ELF
  launcher today, which has to move), the Mac's cache mounted over `/usr/lib` while process 1 runs.

Still to do for one launchd:

1. Merge the two programs (the job handling of `launchd.c`, the process 1 duties of `pid1.c`: boot tasks, ttys,
   shutdown, single user, `PathState`, `QueueDirectories`, limits), after `launchd -l` of the WindowServer work is in.
2. `iso`: install `dyld`, `libSystem` and `/usr/lib/system` in the root; move the ELF launcher; adapt
   `wsbsd_macdeps` (it overlays `/usr/lib`) and the stack scripts.
3. Replace the login classes of FreeBSD (`/etc/login.conf`, class `daemon`) that process 1 applies to jobs, as a Mac
   has none.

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
