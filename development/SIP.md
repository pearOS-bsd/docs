# System Integrity Protection

Goal: what macOS does.  Even root cannot change protected system files, replace protected daemons, load
kernel modules that are not part of the system, or debug protected processes.  Same interfaces: `csrutil`,
`csr_check` / `csrctl`, `rootless.conf`, the `com.apple.rootless` attribute and entitlements.

Status: **milestone 1** (branch `sip-milestone-1` of `darwinator`, directory `rootless/`).  Off by default:
the image does not build or load it.  The owner turns it on.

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

1. An updater that runs on the live system is a protected, static program with `com.apple.rootless.install`;
   after installing it runs `mkrootless` again (new files have no mark: inheritance is not implemented).
2. Or the update is applied to another boot environment, or from recovery, where the policy is not loaded.

`pkg` and `freebsd-update` do not have the entitlement: with protection on they cannot change the base
system.  Mac behaviour (only Apple's updater can) is the same, but FreeBSD users must be told.

## Turning it on and off

`csrutil enable|disable|clear [volume]` works only when the running system says it is the recovery one
(`pearos.recovery=1` in the recovery's loader configuration; root of the installed system cannot set it while
protected).  It writes `<volume>/boot/loader.conf.d/rootless.conf` (`mac_rootless_load`,
`csr-active-config`).  `csrutil status` works everywhere.  `/boot` is protected, so root cannot edit the
setting from the running system.

To turn it on today, by hand, with protection not loaded:

```sh
make SYSDIR=/usr/src/sys && make -C tools
install -m 555 mac_rootless.ko /boot/modules/
./tools/mkrootless -r / rootless.conf
printf 'mac_rootless_load="YES"\n' > /boot/loader.conf.d/rootless.conf
```

To get out again: at the loader prompt `set csr-active-config=0x6f` (or `unset mac_rootless_load`).  This also
shows the limit below.

## Tested (2026-12-15, FreeBSD 14.5 amd64, throwaway VM)

- `rootless/tests/run.sh` on a memory disk: 54 checks pass (root refused: write, truncate, unlink, rename,
  link, create, chmod, chown, chflags, utimes, attributes, unprotected `kldload`, `/dev/mem`, a reserved
  device, mount-over, debugger; exceptions and outside stay writable; entitled installer writes; `csrutil`).
- `csrctl` from a Mach-O program through darwinator, without and with the policy: 5 checks each.
- Whole system: `mkrootless -r /` (6 s), module preloaded by the loader, reboot.  The system boots with no
  refusal during boot, sshd runs, system modules load, `/etc`, `/var`, `/usr/local`, `/root` are writable;
  root is refused on `/usr/bin`, `/bin/sh`, `/sbin/init`, `/boot/kernel`, `/boot/loader.conf`, `/etc/rc`,
  `kldunload mac_rootless`.
- Not tested: the pearOS desktop and ISO with the policy on, real hardware, arm64, ZFS root.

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

## Milestones

1. **Done**: marks, `mac_rootless`, `mkrootless`, `rootless.conf`, `csrutil`, `csrctl` in darwinator, test, CI.
2. Show `SF_RESTRICTED` / `SF_NOUNLINK` in `st_flags` and `com.apple.rootless` in `getxattr` to Mac programs
   (darwinator), so `ls -lO` and `stat` say `restricted`; inherit the mark on create for entitled installers;
   restricted processes ignore `DYLD_*`.
3. Image integration (build the module and tools in `iso/build.sh`, run `mkrootless` at build time, list the
   pearOS daemons that live outside `/usr/bin` and `/System`), an entitled updater, recovery.
4. Entitlements from the code signature; verified boot.
