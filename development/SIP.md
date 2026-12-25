# System Integrity Protection

Goal: what macOS does.  Even root cannot change protected system files, replace protected daemons, load
kernel modules that are not part of the system, or debug protected processes.  Same interfaces: `csrutil`,
`csr_check` / `csrctl`, `rootless.conf`, the `com.apple.rootless` attribute and entitlements.

The code is in `darwinator` (`rootless/`, `src/rootless.c`).  It is off by default: the image does not load it, and `iso/build.sh` puts it in the image only with `PEAR_SIP=1`.  `csrutil enable` from the recovery system turns it on.  No image has been built with `PEAR_SIP=1`, and there is no recovery boot entry yet.  Camera and privacy indicator design: [PRIVACY-INDICATOR.md](PRIVACY-INDICATOR.md).

## Evidence: what Apple does

| question | answer | source |
|---|---|---|
| configuration | a 32 bit mask, `CSR_ALLOW_*`; 0 = everything protected. Intel: NVRAM `csr-active-config`, passed by the booter; Apple silicon: the signed local boot policy. Read at boot | xnu `bsd/sys/csr.h`, `bsd/kern/kern_csr.c` |
| `csrctl` (483) | op 0 check (0 or `EPERM`), op 1 get the mask; 4 byte buffer else `EINVAL`; other ops `ENOSYS`; a check adds `KERNEL_DEBUGGER` when untrusted kexts or Apple internal are allowed | `kern_csr.c` |
| `csrutil status` | `flags & 0xfffff1ff`: 0 "enabled.", 0x10 "enabled (Apple Internal).", 0x6f "disabled.", 0x7f "disabled (Apple Internal).", else "unknown (Custom Configuration)." and one line per protection | `/usr/bin/csrutil` of macOS 26.7.2 (x86_64 slice), function at `0x100001ad3`, decompiled with Ghidra |
| changing it | only from Recovery OS: "This tool needs to be executed from Recovery OS." | `csrutil` strings |
| `rootless.conf` | `label<tabs>path` protected (label = who may still write), `*<tabs>path` exception, `dir/*` the objects inside | `/System/Library/Sandbox/rootless.conf`, macOS 26.7.2 |
| on disk | file flag `SF_RESTRICTED` (0x00080000, shown as `restricted`) and `SF_NOUNLINK` (0x00100000, `sunlnk`); a label is the attribute `com.apple.rootless` | `ls -lO /`, `xattr -p com.apple.rootless /private/var/db/CVMS` = `cvms`; xnu `bsd/sys/stat.h` |
| inheritance | a new object gets the flag of its directory; a clone or copy does not keep the source's | xnu `bsd/vfs/vfs_subr.c`, `vfs_syscalls.c` |
| who enforces | Sandbox.kext (closed); the behaviour above is what can be observed | |
| entitlements of the tools | `com.apple.private.iokit.nvram-csr`, `com.apple.private.security.bootpolicy`, `com.apple.rootless.volume.*` | `codesign -d --entitlements - /usr/bin/csrutil` |

The Mac used for the observations runs with SIP off (lab VM), so refusals by Apple's kernel were not
observed there; `/usr` is read-only there because of the sealed system volume, which is a different
protection.

## Design on FreeBSD

```
rootless.conf --mkrootless--> system attributes on the files
boot: loader reads csr-active-config --> mac_rootless.ko (mac(9) policy) --> refuses
darwinator csrctl --> sysctl security.mac.rootless.active_config <-- csrutil status
```

**Why not `schg` and securelevel.**  `schg` can be removed by root unless `kern.securelevel` >= 1, and a raised
securelevel cannot be lowered until reboot, so no update could run on a live system.  It also has no notion
of who may write.  A `mac(9)` policy has both, and can be configured at boot like SIP.  `schg` plus
securelevel stays possible as a second layer; it is not used.

**Why not veriexec (yet).**  `mac_veriexec` checks file contents against a signed manifest at exec and kld
load.  That answers "is this binary genuine", not "may root change it".  It is the candidate for the code
signature check of a later milestone.

**The mark.**  FreeBSD's file systems refuse the flag 0x00080000, so the mark is an extended attribute in the
`system` namespace, per file, like Apple's per-file flag (hard links and renames keep it):

| attribute | meaning |
|---|---|
| `com.apple.rootless` | protected; the value is the label of `rootless.conf` |
| `com.apple.rootless.sunlnk` | may not be renamed or removed (parents of protected paths) |
| `com.apple.rootless.entitlements` | on a protected executable: its entitlements |

Changing any `com.apple.rootless*` attribute needs protection off or `com.apple.rootless.install`.

**What is refused** for marked objects: open for writing, truncate, create/mkdir/symlink inside, unlink,
rename (from, into, over), hard link, chmod, chown, chflags, utimes, ACLs, extended attributes.  Also:

- `kldload` of a file that is not marked (stands in for the kext signature);
- a debugger (`ptrace`, `truss`, `ktrace`) on a process that runs a marked program, and exec of one by a traced process;
- writes to `/dev/mem`, `/dev/kmem`, `/dev/io`, `/dev/pci`, `/dev/efi`, `/dev/dtrace/*`;
- `kern.geom.debugflags` (writing under a mounted volume), and changing `csr-active-config` with `kenv`;
- a mount over a protected directory: `mac(9)` has no mount hook, so it is unmounted again right after;
- unloading the policy (`security.mac.rootless.unloadable=1` allows it, for tests only).

Each refusal is logged (`rootless: deny ...`) and counted (`security.mac.rootless.denials`).

**Entitlements.**  `com.apple.rootless.install` may write everything protected;
`com.apple.rootless.storage.<label>` may write what carries that label.  Until code signatures are checked, an
entitlement is an attribute of a protected executable (nobody can add one while protection is on).  Such a
program is run like a set-uid one, so `rtld` ignores `LD_PRELOAD`.  It should be statically linked:
`/etc/libmap.conf` is not covered.

**Device nodes** (camera).  `security.mac.rootless.devices="video*:com.apple.private.camera"` (loader
tunable): a matching device node can be opened, for reading or writing, only by a program with that
entitlement.  The name is the device's own, so `devfs` links and rules do not get around it.  For a real
camera guarantee the raw USB nodes (`usb/*`, `ugen*`) used by `webcamd` must be listed too, and the camera
daemon must be the only entitled program.

## Updates

New objects: macOS gives a new object the flag of its directory.  `mac(9)` has no hook that sees the new vnode on
every file system (`mpo_vnode_create_extattr` is called only by UFS with `MNT_MULTILABEL`, not by ZFS), so the
policy does not mark by itself.  Instead:

- when a program that may write (installer entitlement) creates or renames something into a protected directory, the
  policy logs it and counts it in `security.mac.rootless.unmarked`;
- `mkrootless -r / rootless.conf /usr/bin /usr/libexec ...` walks only the given trees and puts the marks the
  configuration gives (6 s for the whole system);
- `mkrootless -w SECONDS -r / rootless.conf /System /usr ...` watches the counter and marks only unmarked objects when
  it moves.  It needs `com.apple.rootless.install` on its own protected executable.  The image's launchd job `org.pearos.rootless` starts it
  (`mkrootless -w 10`) when protection is on.

So an updater must be a static, protected program with `com.apple.rootless.install` that runs `mkrootless` over the
directories it changed before it ends.  Until the marks are there, the new files are writable by root (the directory
is not).  Where this window is not acceptable, apply the update to another boot environment or from recovery, where
the policy is not loaded and `csrutil enable` marks everything again.  The updater is not written.

`pkg` and `freebsd-update` do not have the entitlement: with protection on they cannot change the base
system, just as only Apple's updater can on a Mac.

## Turning it on and off

`csrutil enable|disable|clear [volume]` works only when the running system says it is the recovery one
(`pearos.recovery=1` in the recovery's loader configuration; root of the installed system cannot set it while
protected).  `enable` first runs `mkrootless` over the volume (the policy is not loaded in the recovery system, so the
marks can be written; the volume's own `/usr/libexec/mkrootless` and `/System/Library/Sandbox/rootless.conf` are used)
and fails without changing the setting if that fails; then it writes `<volume>/boot/loader.conf.d/rootless.conf`
(`mac_rootless_load`, `csr-active-config`).  `disable` and `clear` leave the marks (they do nothing while the
configuration says off).  `csrutil status` works everywhere.  `/boot` is protected, so root cannot edit the
setting from the running system.  Tested: recovery simulated by `pearos.recovery=1` on a volume in a memory disk
(`rootless/tests/run.sh`); a real recovery boot (a second boot entry that sets it) is not built yet.

To turn it on today, by hand, with protection not loaded:

```sh
make SYSDIR=/usr/src/sys && make -C tools
install -m 555 mac_rootless.ko /boot/modules/
./tools/mkrootless -r / rootless.conf
printf 'mac_rootless_load="YES"\n' > /boot/loader.conf.d/rootless.conf
```

To get out again: at the loader prompt `set csr-active-config=0x6f` (or `unset mac_rootless_load`).  This also
shows the limit below.

## What Mac programs see

- `stat64`, `lstat64`, `fstat64`, `fstatat64` and `getattrlist(ATTR_CMN_FLAGS)` report `SF_RESTRICTED` (0x80000) and
  `SF_NOUNLINK` (0x100000) for marked objects, so `ls -O` shows `restricted` and `sunlnk`.  darwinator has no 32 bit
  `stat` calls.
- `com.apple.rootless` is readable with `getxattr` and `listxattr`; `setxattr` and `removexattr` give `EPERM`.
- `__mac_syscall("AMFI", 90)`, which dyld asks, returns `0x1` (@-paths only) when the policy is on and the executable
  is marked or set-uid/set-gid, else `0xff`.  Apple's dyld then ignores `DYLD_INSERT_LIBRARIES`, path variables,
  custom cache, print variables and interposing.  Apple's exact flags for platform binaries are not observed, and this
  has not been run with a real dyld.

## Tests

- `rootless/tests/run.sh` (CI) on a memory disk: root is refused write, truncate, unlink, rename, link, create,
  chmod, chown, chflags, utimes, attributes, unprotected `kldload`, `/dev/mem`, a reserved device, mount-over and
  debugger; exceptions and unprotected paths stay writable; the entitled installer writes; `csrutil`; the inheritance
  daemon; the camera rule with and without the entitlement.
- `tests/c/rootlessflags.c`, `tests/c/rootlessdyld.c` and the `csrctl` checks run Mach-O programs, with and without
  the policy.
- A whole FreeBSD 14.5 amd64 system marked with `mkrootless -r /` boots with no refusal; sshd runs, system modules
  load, `/etc`, `/var`, `/usr/local` and `/root` are writable; root is refused on `/usr/bin`, `/bin/sh`,
  `/boot/kernel`, `/boot/loader.conf` and `kldunload mac_rootless`.
- Not tested: the pearOS desktop or image with the policy on, real hardware, arm64, ZFS root, Apple's `ls -lO`.

## Limits: what needs a verified boot chain

Without verified boot SIP protects a **running** system against root; it does not protect against someone who
controls the boot.

- The console loader prompt, `loader.conf` on the ESP or another disk, another OS or a USB stick: all can boot
  with protection off.  macOS stops this with signed boot (iBoot, the local boot policy, the sealed system
  volume).  Needed here: UEFI Secure Boot, a signed loader that verifies kernel, modules and configuration
  (FreeBSD has `veriexec`-enabled loader support), a password on the loader, `csr-active-config` in an
  authenticated variable.
- Root can write disks that are not mounted, including the ESP (the loader itself) and another boot
  environment.
- ZFS: root can roll back, destroy or re-mount datasets through `/dev/zfs`; not covered.
- Root can reboot into an unprotected boot environment (`bectl activate`); `bectl` changes `zpool` metadata,
  not files.
- NFS server, `ctld` and other in-kernel writers do not pass `mac(9)` checks.
- The mount check is after the fact (a short window), and Linux compatibility mounts were not tested.
- Entitlements are attributes, not code signatures; an entitled Mach-O program is not protected against
  `DYLD_INSERT_LIBRARIES` yet (darwinator tells dyld that everything is allowed).
- A kernel bug gives everything, as on any system without kernel integrity protection.

## Not done

- A recovery boot entry that sets `pearos.recovery=1`.
- A kernel hook that marks new objects.
- The pearOS daemons outside `/usr/bin` and `/System` listed in `rootless.conf`, and a whole desktop run with the
  policy on.
- Entitlements from the code signature, verified boot, the entitled updater.
- Camera daemon and privacy indicator: written and tested against fakes and the kernel rule; Apple's side is not
  observed ([PRIVACY-INDICATOR.md](PRIVACY-INDICATOR.md)).
