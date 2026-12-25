# launchd as process 1 (FreeBSD rc removed)

Status 2026-12-25: implemented; rc is not in the image.  Not yet checked on an ISO built from these sources; see "State" at the end.

## What a Mac does (evidence)

`/sbin/launchd` of macOS 26.7.2 carries its boot description in the section `__TEXT,__config` (an XML property list; read with `otool -s __TEXT __config /sbin/launchd`):

* `Boot`: a dictionary of **boot tasks**, run by launchd itself before it loads any daemon (`fsck`, `mount-phase-1`, `data-protection`, `mount-phase-2`, `init_featureflags`, `tzinit`, `dirhelper`, `dirs_cleaner`, `rc.server`, `rc.netboot`, `rc.cdrom`, `pre-reboot`, `shutdown-stall` ...).  Keys seen: `Program`, `ProgramArguments`, `RequireSuccess`, `RequireRun`, `AllowCrash`, `Async`, `RebootOnSuccess`, `PerformInBaseSystem`, `PerformAfterUserspaceReboot`, `SkipInNetBoot`, `AssumeSingleUserSuccess`.
* `Bootstrap.Paths`: `/System/Library/LaunchDaemons` (then the cryptex and MDM folders); `ChildDefaults.PATH` = `/usr/bin:/bin:/usr/sbin:/sbin`.
* Daemons have **no start order**.  A daemon that needs something asks for it (a Mach service is there before its job runs) or waits for it.  `StartInterval` / `StartCalendarInterval` replace cron (`com.apple.newsyslog` runs at minute 30).

We do the same: ordered boot tasks built into launchd, everything else a property list in `/System/Library/LaunchDaemons`.

## Early boot: how process 1 can start

A Mach-O process 1 is not possible today: darwinator builds its system call table from the table of `init` ("init has no system call vector yet", `darwinator.c`), and the dyld and libSystem of the running system come from the cache disk, which is not mounted when the kernel starts process 1.  So:

* **`/sbin/launchd` is a native FreeBSD program** (static, libc only; source `d/darwin/launchd/pid1/`).  It needs nothing but the root file system.  It runs the boot tasks, loads the property lists, supervises the daemons, owns the ttys, reaps orphans and does shutdown.
* The **Mach bootstrap server** stays the Mach-O launchd (`d/darwin/launchd/launchd.c`), installed as `/usr/libexec/pearos/launchd-mach` and started by process 1 once the Mac side is ready.  The name is different on purpose: `pkill -x launchd` in a script must not reach process 1.  libxpc only asks that the bootstrap port answers as process 1, which darwinator already does.
* Later step (not now): the native program loads darwinator, mounts the cache and `exec`s the Mach-O launchd, which takes over its job table.  That keeps one launchd, as on a Mac.

## No rc(8), no init(8)

`iso/overlay/boot/loader.conf` sets `init_path="/sbin/launchd"`: process 1 is launchd and there is no fallback (since 2026-12-25).  A Mac has no `init` either.

The last step of the image build that touches FreeBSD's files is `iso/launchd/no-rc.sh ROOT`.  It removes `/etc/rc*`, `/etc/rc.d`, `/etc/defaults/rc.conf`, `netstart`, `network.subr`, `pccard_ether`, `/usr/local/etc/rc.d`, `service`, `sysrc`, `/sbin/init`, `/rescue/init`, `bsdconfig`, `bsdinstall`, `etcupdate`, `mergemaster`, `freebsd-update`, `nuageinit` and the Hyper-V scripts that need rc, and **fails the build** when a script or configuration file that is left still calls rc (`iso/test/no-rc.sh`).

Who brings rc into the root before that step:

| source | what |
|---|---|
| `base.txz` (pearOS-bsd/base, FreeBSD source) | `/etc/rc*`, `/etc/rc.d`, `service`, `sysrc`, `init`, the installers and updaters.  The base tarball is left as FreeBSD builds it (its own boot test uses `init`) |
| packages copied from the build machine (`tools/guesttools.sh`) | `/usr/local/etc/rc.d/{vboxguest,vboxservice,vmware-guestd,vmware-kmod}` |
| `pkg install` by the user later | `/usr/local/etc/rc.d/*` of that package.  The files are inert (no `rc.subr`, nothing runs them): a package's daemon needs a property list in `/Library/LaunchDaemons` |

Two files still name rc and are accepted: `/sbin/resolvconf` (openresolv calls `service` only to restart a subscribing daemon; none in the image) and `/usr/libexec/save-entropy` (reads `rc.conf` only if it exists).

Replacements for what FreeBSD did through rc outside the boot: `/etc/devd.conf` is our own file (new wired interfaces go to `boot/dhcp`, ACPI suspend and resume to `boot/power`, which acknowledges with `acpiconf -k 0`); `/etc/devd/*.conf` as before.

## Single user (rescue)

As on a Mac: boot with `-s` (loader `boot -s`, or `boot_single="YES"`), launchd runs only the boot tasks marked `PerformInSingleUser` and gives a root shell on the console; the root stays as the loader mounted it (`mount -uw /` to write).  Leaving the shell goes on with the normal boot.

## Limits of daemons

Every job and boot task of process 1 gets the limits, priority and umask of the login class `daemon` of `/etc/login.conf` (what `rc` gave every service with `limits -C daemon`), then the job's own `SoftResourceLimits`, `HardResourceLimits`, `Umask` and `Nice` (launchd.plist(5)).

## Process 1: duties

| duty | how |
|---|---|
| console | opens `/dev/console` for itself and the boot tasks; log in `/var/log/launchd-pid1.log` |
| reaping | `wait` loop for every child, orphans included (also `procctl` reaper) |
| boot tasks | `/System/Library/xpc/launchd.plist` (ordered array `Boot`) |
| daemons | `/System/Library/LaunchDaemons`, `/Library/LaunchDaemons` |
| single user (`-s` from the loader) | only the tasks marked for single user, then `/bin/sh` on the console; when it exits, the normal boot goes on |
| safe mode / rescue | `wsbsd_rescue` stays a daemon (watchdog) |
| ttys | the `on` lines of `/etc/ttys` get their getty, respawned (serial console only; the screen belongs to the window server) |
| shutdown | signals as FreeBSD sends them to process 1: `INT` reboot, `USR1` halt, `USR2` power off, `WINCH` power cycle, `TERM` single user, `HUP` reread; TERM to every job, `ExitTimeOut` (20 s), KILL, sync, unmount, `reboot(2)` |

`shutdown(8)`, `reboot(8)`, `halt(8)` and the desktop's Shut Down keep working: they signal process 1 (`shutdown` sends `USR2`/`INT` directly, it does not run `rc.shutdown` itself).

## Job format (what the converted scripts use)

Keys that process 1 reads: `Label`, `Program` / `ProgramArguments`, `RunAtLoad`, `KeepAlive` (boolean or `SuccessfulExit`), `ThrottleInterval`, `EnvironmentVariables`, `UserName`, `WorkingDirectory`, `StandardOutPath`, `StandardErrorPath`, `Disabled`, `StartInterval`, `StartCalendarInterval`, `ExitTimeOut`.  Plain XML property lists.

* A property list **with `MachServices`** is not started by process 1: the Mach launchd loads it.
* A daemon runs in the **foreground** (no forking into the background, no pid file of its own).
* Set-up work that a daemon needs is done at the start of its own script, then `exec` of the daemon.  Waiting for something (an interface, a file) is done in that script with a time limit.
* No script sources `/etc/rc.subr`, uses `service`, `sysrc` or `rc.conf`.
* Settings (the old `wsbsd_*` variables of `rc.conf`) are shell variables in `/etc/pearos.conf`.
* Files in the repositories: property lists `iso/launchd/LaunchDaemons/`, scripts `iso/launchd/libexec/` (installed to `/usr/libexec/pearos/boot/`), boot task list `iso/launchd/boot.plist` (installed as `/System/Library/xpc/launchd.plist`).

## Inventory

The scripts that really run in the image (FreeBSD 14.5 `rcorder` over the image's `/etc/rc.d` and `/usr/local/etc/rc.d`, filtered by the image's `rc.conf` and the defaults), in order.  "A" and "B" are the two halves of the conversion.

### Half A: early boot, storage, hardware, the Mac stack, session

| rc script | needs | becomes |
|---|---|---|
| `dumpon`, `savecore` | swap | removed (live system has no dump device; crash reports are a later item) |
| `sysctl`, `sysctl_lastload` | first / after modules | boot task `sysctl` (`/etc/sysctl.conf`), run before and after modules |
| `hostid`, `hostid_save` | | boot task `hostid` |
| `ccd`, `gbde`, `geli`, `geli2`, `mdconfig`, `mdconfig2`, `zfs*`, `growfs*` | | removed on the live image (nothing to configure) |
| `fsck`, `root`, `mountcritlocal`, `mountlate`, `mountcritremote`, `bgfsck` | | boot tasks `fsck`, `mount-phase-1` (root read-write if the fstab says so), `mount-phase-2` (`/etc/fstab`) |
| `swap`, `swaplate` | | boot task `enable-swap` |
| `serial`, `syscons` | | removed |
| `var`, `var_run`, `tmp`, `cleanvar`, `cleartmp`, `pearos_private` | mounts | boot task `private-volumes` (`/private/var` and `/tmp` in memory on a read-only root, `/var/run` emptied) |
| `kldxref`, `kld`, `devmatch`, `devfs` | | boot tasks `kernel-modules` (`devmatch`) and `devfs-rules` |
| `random` | | boot task `prng` |
| `adjkerntz`, `rctl`, `iovctl`, `securelevel`, `dnctl`, `gptboot` | | `adjkerntz` in the boot task `sysctl`; the rest removed |
| `ldconfig` | | boot task `ldconfig` |
| `localpkg`, `local`, `FILESYSTEMS`, `NETWORKING`, `SERVERS`, `DAEMON`, `LOGIN` | | removed (rc placeholders) |
| `devd` | | daemon `org.freebsd.devd` (`devd -f`, KeepAlive) |
| `wsbsd_overlay` | var | boot task `overlay` |
| `wsbsd_machrun` | overlay | boot task `machrun` |
| `wsbsd_macdeps` | machrun | boot task `macdeps` |
| `wsbsd_metal` | macdeps | daemon `org.pearos.metal-helper` |
| `wsbsd_launchd`, `wsbsd_macstack` | macdeps, session | daemon `org.pearos.machstack` (starts `launchd-mach` and its jobs, KeepAlive) |
| `wsbsd_nomac` | | daemon `org.pearos.nomac`, `Disabled` |
| `wsbsd_applecmds` | macdeps | part of the boot task `macdeps` |
| `wsbsd_gpu` | kernel modules, overlay | boot task `gpu` |
| `wsbsd_kbdlight` | | daemon `org.pearos.kbdlight` |
| `wsbsd_sound`, `mixer` | devfs | daemon `org.pearos.sound` (RunAtLoad, one shot) |
| `wsbsd_bluetooth` | devd | daemon `org.pearos.bluetooth` |
| `macdesktop` | gpu, macdeps | daemon `com.apple.WindowServer` (script: window server and sessions, stays in the foreground) |
| `wsbsd_rescue` | mounts | daemon `org.pearos.rescue` |
| `mkrootless` | | daemon `org.pearos.rootless`, only when the policy module is loaded |

### Half B: network and system services

| rc script | needs | becomes (proposed) |
|---|---|---|
| `hostname` | | part of the network daemon (`hostname` from `/etc/pearos.conf`) |
| `netif`, `netoptions`, `ip6addrctl`, `static_arp`, `static_ndp`, `stf`, `bridge`, `routing`, `defaultroute` | devd, modules | daemon `org.pearos.network` (loopback, DHCP on wired interfaces; `configd` takes over as today).  `/etc/devd.conf` actions that call `service netif` must call the new script |
| `resolv` | | part of the network daemon |
| `wsbsd_wifi` | kernel modules | daemon `org.pearos.wifi`; `wpa_supplicant`, `hostapd` started by it, not by `service` |
| `airportd` | network, Wi-Fi | `com.apple.airportd` (the image already has a plist with `MachServices`) |
| `wsbsd_mdns` | network, macdeps | `com.apple.mDNSResponder` (Mach job); FreeBSD's package only without it |
| `wsbsd_ssh` | network, overlay | daemon `com.openssh.sshd` (only with `ssh.enable`; used by the tests) |
| `syslogd`, `newsyslog` | | daemons `com.apple.syslogd` (KeepAlive), `com.apple.newsyslog` (`StartCalendarInterval` minute 30) |
| `cron` | | removed; `periodic` as `com.apple.periodic-daily` / `-weekly` / `-monthly` if wanted |
| `dmesg`, `motd`, `os-release`, `virecover`, `utx`, `msgs` | | boot task or one-shot daemon; `msgs` removed; `utx boot` / `utx shutdown` keep the login records |
| `usernoted` | | `com.apple.usernoted` (the image already has its plist) |
| `vmware-kmod`, `vmware-guestd`, `vboxguest`, `vboxservice` (started by `macdesktop` with `onestart`) | | daemons `org.pearos.vmtools`, one script that looks at `smbios.system.product` |
| `usbmuxd` (package, started by devd) | devd | daemon `org.pearos.usbmuxd` |
| `pwcheck`, `nisdomain`, `kdc`, `kfd`, `kadmind`, `kpasswdd`, `ipropd_*`, `ipfw_netflow`, `auditdistd`, `hostapd` (disabled) | | removed |

Not in either half: the per-user LaunchAgents (the session launchd `/usr/libexec/launchd`, started by `macdesktop`) stay as they are.

## State

* 2026-12-25: this document; implementation started.
* 2026-12-25: half B converted (iso `launchd/`).  Booted with `init_path=/sbin/launchd` in a throwaway FreeBSD 14.5 VM: DHCP, loopback, syslogd, sshd by `ssh.enable`, devd, `periodic daily`, `newsyslog` and `reboot` work.  Not tested: Wi-Fi, Bluetooth, iPhone, VMware / VirtualBox guest tools, FreeBSD's `mdnsd`, the devd actions on real hot-plug.  `shutdown -r now` did not reboot then; fixed (see below).
* `static_arp`, `static_ndp`, `stf`, `bridge` and `netoptions` have no replacement: the image configured nothing for them.
* `periodic` times are those of FreeBSD's crontab (03:01 daily, Saturday 04:15, day 1 05:30), not read from a Mac.  `save-entropy` and `adjkerntz -a` of that crontab have no job yet.
* 2026-12-25: booted a UFS test image (dv26 ISO plus the current `launchd/` and `overlay/`) in a QEMU VM with `/sbin/launchd` as process 1: login window and desktop (menu bar, Finder, Dock).  `shutdown -r now` reboots and `shutdown -p now` powers off; the `Shutdown` tasks run before the jobs are stopped.  The rc fallback (`init_path=/sbin/init`) reaches the login window.  On a UFS root the desktop needs a `darwinator` that has the `fsgetpath` fix for UFS inode numbers (otherwise `dyldcheck` spins in the kernel).  Not done: removal of rc from the image, login-class resource limits for daemons, a check on an ISO built from these sources.
* 2026-12-25 (second pass): rc and `init` removed from the image (`no-rc.sh`), no fallback; login class for jobs; Control Center switches Bluetooth with `btstack`, WindowServer's rc script removed.
* 2026-12-25 (second pass), tested in a private QEMU VM (UFS copy of the dv26 ISO, kernel of base `14.5p5-2`, the current `launchd/`, `no-rc.sh` run on the root): boot to the desktop with `/sbin/launchd` as process 1 and no rc file in the root; `shutdown -r now`, `shutdown -p now`; a job with `UserName` got `memorylocked` 128 MB (class `daemon`) and its `SoftResourceLimits`; single user (`boot_single`) gives a root shell and the boot goes on after `exit`, also after `mount -uw /`.

![desktop without rc](img/launchd-norc-desktop.png)
