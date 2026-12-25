# Apple's commands in place of FreeBSD's (`pearOS-bsd/cmds`)

The terminal tools of macOS are open source (`shell_cmds`, `file_cmds`, `text_cmds`, `system_cmds`, `adv_cmds`, `network_cmds`, `diskdev_cmds`,
`basic_cmds`, `misc_cmds`, `developer_cmds`, `patch_cmds`, `awk`, `less`, `libarchive`, `bash`, `zsh`).  `pearOS-bsd/cmds` builds them as Mach-O from those sources, unmodified, on macOS with the
Command Line Tools, lays them out at the paths macOS has them, and compares each with the Mac's own: the same command line, the same fixture files,
exit status, stdout, stderr and the file tree afterwards.  They run under `darwinator` with `dyld` and `libSystem` like any Mac program.

## In the image
`APPLE_CMDS=DIR sh build.sh` (iso), where `DIR` is the output of `cmds` (`root/`, `root.list`, `COPYING.bash`; CI artifact `apple-cmds`).  Default: unset,
nothing changes.  With it, the tools are installed under `/usr/libexec/pearos/apple-cmds` with the Mac's layout inside.  FreeBSD's commands are **not**
replaced: rc and the boot use them, and a Mach-O program cannot run before `rc.d/wsbsd_macdeps` has set up dyld.  `rc.d/wsbsd_applecmds` checks that one
of the tools runs and then puts these directories first in the `PATH` of login shells (`/etc/zprofile`).

Not done: the tools are not at `/bin`, `/usr/bin` ... themselves.  Doing that for Mach-O processes only, while FreeBSD programs keep FreeBSD's files,
needs a per-ABI root in `darwinator` (FreeBSD does this for Linux programs with `/compat/linux`).  No image was built with the switch.

## Results (2026-12-24)
* 242 targets build (and `zsh`); 5 do not.
* On macOS 26 (the Mac VM, against the system's tools): 869 cases; the differences are listed in `tests/known-diffs.txt`.
* On pearOS (`darwinator` main, a private VM with the dyld cache disk, launchd and `opendirectoryd` running): **793 of 869 identical**.
* A command counts in the table only if it has cases.  `-` means built but with no differential case: its behaviour is **not verified**.
* The tools stay in their own directory, not at `/bin` (owner's decision, until pearOS has its own `libSystem`).

## What darwinator lacked (fixed, in `darwinator` main; checked by `tests/c/syscalls.c` in CI)
| found by | cause | fix |
|---|---|---|
| `ls -l`, `find -size` printed garbage sizes | `getattrlistbulk` did not return `ATTR_FILE_DEVTYPE`, which shifted `fts(3)`'s record | returned (PR 1) |
| `touch -t`, `cp -p`, `rm -f` on a `uchg` file | `setattrlist`, `fsetattrlist`, `setattrlistat` were `ENOTSUP` | implemented (PR 1) |
| `rm -r`: Operation not permitted | `unlinkat(AT_REMOVEDIR_DATALESS)` was a plain unlink | a directory removal (PR 1) |
| `gzip`, `utimes`: Invalid argument | Darwin's `struct timeval` read as FreeBSD's | converted (PR 2) |
| `stat` printed `st_rdev=4294967295` | FreeBSD's `NODEV` passed on | 0 for non-devices (PR 2) |
| `cp`, `install` wrote files full of zeros | Darwin's `SEEK_HOLE`/`SEEK_DATA` (3/4) are swapped on FreeBSD | translated in `lseek` |
| `chmod +a`, `ls -le` | the extended-security calls ignored the list | see below |

## ACLs
`darwinator` `src/acl.c` keeps the `struct kauth_filesec` of XNU (`bsd/sys/kauth.h`) in the extended attribute `com.apple.system.Security` (FreeBSD's
`system` namespace).  `chmod_extended`, `fchmod_extended`, `open_extended`, `mkdir_extended`, `mkfifo_extended` set it, the `*stat_extended` calls
return it, so `chmod +a`, `chmod -a#`, `chmod -N`, `ls -le` and `cp -p` give the Mac's output (4 of 4 cases).  Names need `opendirectoryd` and the
`everyone` group (gid 12, added by `iso`).  **The entries are not enforced**: a `deny` rule does not block anything (that needs a MAC policy).
Also not done: `getattrlist`/`setattrlist` with `ATTR_CMN_EXTENDED_SECURITY`, inheritance from the parent directory.

## Differences that stay
* Directory order, sizes, link counts, access times and `df`: UFS/tmpfs, not APFS.  This covers `ls`, `du`, `stat`, `mtree`, `pax`, `tar`, `cpio`.
* `less`, `more`, `ul` need the terminfo database (`thirdparty/cache-libs` compiles Apple's).
* `uname`, `hostname`, `logname`, `id -G`: the lab machine, not the command.

`pgrep` and `pkill` work with `sysmond` (d) when signed with `com.apple.sysmond.client` (`cmds` does that). Putting the commands at
`/bin` and `/usr/bin`: [CMDS-IN-BIN.md](CMDS-IN-BIN.md).

## Built, but not working on pearOS yet
| command | what happens | what is missing |
|---|---|---|
| `su` | `pam_start: system error` without the dyld cache | `OpenDirectory.framework` for `pam_opendirectory`; the Mac's `/etc/pam.d/su` (FreeBSD programs read the same folder) |
| `mount -t X` | runs `/Library/Filesystems/X.fs/.../mount_X` | those bundles (listing with `mount` works) |
| `netstat -s -p udp` | `sysctl: Cannot allocate memory` | the statistics sysctl in `darwinator`'s network layer |
| `memory_pressure` | `memorystatus_get_level` not implemented | the call in `darwinator` |
| `nvram` | not supported on this system | the NVRAM service |

`nohup` (the launchd of d answers the Background session) and `ipcs` (`kern.sysv.ipcs.*` in darwinator) work since 2026-12-25; the table below keeps the
older replay numbers.

`ifconfig`, `netstat -rn`, `netstat -i`, `ndp -an`, `mount`, `ipcs`, `getconf` were run by hand and print real data.  The other new tools without a
case (`passwd`, `chpass`, `reboot`, `shutdown`, `umount`, ...) are **not verified**.

## Not built
`atrun` (the private `BackgroundTaskManagement` framework), `fs_usage` (`libktrace`), `gcore` (more private headers), `zprint` and `zlog` (the private
`CoreSymbolication` framework).

Private interfaces the built tools need are declared in `cmds`: unmodified headers from Apple's open projects in `upstream/headers`, and our own in
`include/`, each with its evidence (`PROVENANCE.md`).

## Status per command

| command | path | project | build | same as macOS, on macOS | same, on pearOS | note |
|---|---|---|---|---|---|---|
| [ | /bin/[ | (script or second name) | built | 2/2 | 2/2 |  |
| ac | /usr/sbin/ac | system_cmds | built | - | - |  |
| accton | /usr/sbin/accton | system_cmds | built | - | - |  |
| apply | /usr/bin/apply | shell_cmds | built | - | - |  |
| arch | /usr/bin/arch | system_cmds | built | - | - |  |
| arp | /usr/sbin/arp | network_cmds | built | - | - |  |
| asa | /usr/bin/asa | developer_cmds | built | - | - |  |
| at | /usr/bin/at | system_cmds | built | - | - |  |
| atrun | - | system_cmds | not built | - | - | needs btm.h |
| awk | /usr/bin/awk | awk | built | 10/10 | 9/10 |  |
| banner | /usr/bin/banner | text_cmds | built | 2/2 | 2/2 |  |
| base64 | /usr/bin/base64 | (script or second name) | built | 9/9 | 9/9 |  |
| basename | /usr/bin/basename | shell_cmds | built | 3/3 | 3/3 |  |
| bash | /bin/bash | bash | built | - | - |  |
| bintrans | /usr/bin/bintrans | text_cmds | built | - | - |  |
| bsdtar | /usr/bin/bsdtar | libarchive | built | - | - |  |
| cal | /usr/bin/cal | misc_cmds | built | - | - |  |
| calendar | /usr/bin/calendar | misc_cmds | built | - | - |  |
| cap_mkdb | /usr/bin/cap_mkdb | adv_cmds | built | - | - |  |
| cat | /bin/cat | text_cmds | built | 24/24 | 22/24 |  |
| chflags | /usr/bin/chflags | file_cmds | built | 11/11 | 9/11 |  |
| chgrp | /usr/bin/chgrp | (script or second name) | built | 2/2 | 2/2 |  |
| chkpasswd | /usr/libexec/chkpasswd | system_cmds | built | - | - |  |
| chmod | /bin/chmod | file_cmds | built | 22/22 | 19/22 |  |
| chown | /usr/sbin/chown | file_cmds | built | 7/7 | 7/7 |  |
| chpass | /usr/bin/chpass | system_cmds | built | - | - |  |
| chroot | /usr/sbin/chroot | shell_cmds | built | - | - |  |
| cksum | /usr/bin/cksum | file_cmds | built | 10/10 | 10/10 |  |
| cmp | /usr/bin/cmp | patch_cmds | built | 6/6 | 5/6 |  |
| col | /usr/bin/col | text_cmds | built | 5/5 | 5/5 |  |
| colrm | /usr/bin/colrm | text_cmds | built | 3/3 | 3/3 |  |
| column | /usr/bin/column | text_cmds | built | 7/7 | 7/7 |  |
| comm | /usr/bin/comm | text_cmds | built | 8/8 | 8/8 |  |
| compress | /usr/bin/compress | file_cmds | built | 8/8 | 8/8 |  |
| cp | /bin/cp | file_cmds | built | 25/25 | 22/25 |  |
| cpio | /usr/bin/cpio | (script or second name) | built | 1/1 | 0/1 |  |
| cpuctl | /usr/bin/cpuctl | system_cmds | built | - | - |  |
| csplit | /usr/bin/csplit | text_cmds | built | 7/7 | 7/7 |  |
| ctags | /usr/bin/ctags | developer_cmds | built | - | - |  |
| cut | /usr/bin/cut | text_cmds | built | 20/20 | 16/20 |  |
| date | /bin/date | shell_cmds | built | 7/7 | 7/7 |  |
| dd | /bin/dd | file_cmds | built | 16/16 | 16/16 |  |
| dev_mkdb | /usr/sbin/dev_mkdb | diskdev_cmds | built | - | - |  |
| df | /bin/df | file_cmds | built | 8/8 | 2/8 |  |
| diff | /usr/bin/diff | patch_cmds | built | 11/11 | 11/11 |  |
| diff3 | /usr/bin/diff3 | patch_cmds | built | 1/1 | 1/1 |  |
| dirname | /usr/bin/dirname | shell_cmds | built | 3/3 | 3/3 |  |
| dirs_cleaner | /usr/libexec/dirs_cleaner | diskdev_cmds | built | - | - |  |
| dmesg | /sbin/dmesg | system_cmds | built | - | - |  |
| dnctl | /usr/sbin/dnctl | network_cmds | built | - | - |  |
| du | /usr/bin/du | file_cmds | built | 18/18 | 15/18 |  |
| dynamic_pager | /sbin/dynamic_pager | system_cmds | built | - | - |  |
| echo | /bin/echo | shell_cmds | built | 37/38 | 34/38 |  |
| ed | /bin/ed | text_cmds | built | 6/6 | 6/6 |  |
| edquota | /usr/sbin/edquota | diskdev_cmds | built | - | - |  |
| egrep | /usr/bin/egrep | (script or second name) | built | 1/1 | 1/1 |  |
| env | /usr/bin/env | shell_cmds | built | 4/4 | 4/4 |  |
| expand | /usr/bin/expand | text_cmds | built | 3/3 | 3/3 |  |
| expr | /bin/expr | shell_cmds | built | 8/8 | 8/8 |  |
| false | /usr/bin/false | shell_cmds | built | 1/1 | 1/1 |  |
| fdisk | /usr/sbin/fdisk | diskdev_cmds | built | - | - |  |
| fgrep | /usr/bin/fgrep | (script or second name) | built | 1/1 | 1/1 |  |
| find | /usr/bin/find | shell_cmds | built | 32/32 | 29/32 |  |
| finger | /usr/bin/finger | adv_cmds | built | - | - |  |
| fmt | /usr/bin/fmt | text_cmds | built | 7/7 | 7/7 |  |
| fold | /usr/bin/fold | text_cmds | built | 5/5 | 5/5 |  |
| fs_usage | - | system_cmds | not built | - | - | needs ktrace/session.h |
| fsck | /sbin/fsck | diskdev_cmds | built | - | - |  |
| fstyp | /sbin/fstyp | diskdev_cmds | built | - | - |  |
| fstyp_msdos | /sbin/fstyp_msdos | diskdev_cmds | built | - | - |  |
| fstyp_ntfs | /sbin/fstyp_ntfs | diskdev_cmds | built | - | - |  |
| fstyp_udf | /sbin/fstyp_udf | diskdev_cmds | built | - | - |  |
| gcore | - | system_cmds | not built | - | - | needs responsibility.h |
| gencat | /usr/bin/gencat | adv_cmds | built | - | - |  |
| getconf | /usr/bin/getconf | system_cmds | built | 3/3 | 3/3 |  |
| getopt | /usr/bin/getopt | shell_cmds | built | 3/3 | 3/3 |  |
| getty | /usr/libexec/getty | system_cmds | built | - | - |  |
| grep | /usr/bin/grep | text_cmds | built | 46/46 | 41/46 |  |
| gunzip | /usr/bin/gunzip | (script or second name) | built | 2/2 | 2/2 |  |
| gzip | /usr/bin/gzip | file_cmds | built | 16/16 | 16/16 |  |
| head | /usr/bin/head | text_cmds | built | 36/37 | 28/37 |  |
| hexdump | /usr/bin/hexdump | shell_cmds | built | 3/3 | 3/3 |  |
| hostinfo | /usr/bin/hostinfo | system_cmds | built | - | - |  |
| hostname | /bin/hostname | shell_cmds | built | 1/1 | 0/1 |  |
| id | /usr/bin/id | shell_cmds | built | 10/10 | 9/10 |  |
| ifconfig | /sbin/ifconfig | network_cmds | built | - | - |  |
| indent | /usr/bin/indent | developer_cmds | built | - | - |  |
| install | /usr/bin/install | file_cmds | built | 16/16 | 14/16 |  |
| iostat | /usr/sbin/iostat | system_cmds | built | - | - |  |
| ipcrm | /usr/bin/ipcrm | file_cmds | built | 2/2 | 2/2 |  |
| ipcs | /usr/bin/ipcs | file_cmds | built | 1/2 | 0/2 |  |
| join | /usr/bin/join | text_cmds | built | 8/8 | 8/8 |  |
| jot | /usr/bin/jot | shell_cmds | built | 6/6 | 6/6 |  |
| kdumpd | /usr/libexec/kdumpd | network_cmds | built | - | - |  |
| kill | /bin/kill | shell_cmds | built | - | - |  |
| killall | /usr/bin/killall | shell_cmds | built | - | - |  |
| lam | /usr/bin/lam | text_cmds | built | 4/4 | 4/4 |  |
| last | /usr/bin/last | adv_cmds | built | - | - |  |
| lastcomm | /usr/bin/lastcomm | shell_cmds | built | - | - |  |
| latency | /usr/bin/latency | system_cmds | built | - | - |  |
| leave | /usr/bin/leave | misc_cmds | built | - | - |  |
| less | /usr/bin/less | less | built | 2/2 | 0/2 |  |
| lessecho | /usr/bin/lessecho | less | built | - | - |  |
| lesskey | /usr/bin/lesskey | less | built | - | - |  |
| ln | /bin/ln | file_cmds | built | 13/13 | 13/13 |  |
| locale | /usr/bin/locale | adv_cmds | built | - | - |  |
| localedef | /usr/bin/localedef | adv_cmds | built | 1/1 | 1/1 |  |
| locate | /usr/bin/locate | shell_cmds | built | - | - |  |
| locate.bigram | /usr/libexec/locate.bigram | shell_cmds | built | - | - |  |
| locate.code | /usr/libexec/locate.code | shell_cmds | built | - | - |  |
| lockf | /usr/bin/lockf | shell_cmds | built | 2/2 | 2/2 |  |
| login | /usr/bin/login | system_cmds | built | - | - |  |
| logname | /usr/bin/logname | shell_cmds | built | 1/1 | 0/1 |  |
| look | /usr/bin/look | text_cmds | built | 5/5 | 5/5 |  |
| ls | /bin/ls | file_cmds | built | 167/167 | 142/167 |  |
| lskq | /usr/bin/lskq | system_cmds | built | - | - |  |
| lsmp | /usr/bin/lsmp | system_cmds | built | - | - |  |
| lsvfs | /usr/bin/lsvfs | adv_cmds | built | - | - |  |
| md5 | /sbin/md5 | text_cmds | built | 10/10 | 10/10 |  |
| memory_pressure | /usr/bin/memory_pressure | system_cmds | built | - | - |  |
| mesg | /usr/bin/mesg | basic_cmds | built | - | - |  |
| mkdir | /bin/mkdir | file_cmds | built | 9/9 | 8/9 |  |
| mkfifo | /usr/bin/mkfifo | file_cmds | built | 3/3 | 3/3 |  |
| mkfile | /usr/sbin/mkfile | system_cmds | built | - | - |  |
| mknod | /sbin/mknod | file_cmds | built | 2/2 | 2/2 |  |
| mktemp | /usr/bin/mktemp | shell_cmds | built | 2/2 | 2/2 |  |
| more | /usr/bin/more | (script or second name) | built | 1/1 | 0/1 |  |
| mount | /sbin/mount | diskdev_cmds | built | - | - |  |
| mount_devfs | /sbin/mount_devfs | diskdev_cmds | built | - | - |  |
| mount_fdesc | /sbin/mount_fdesc | diskdev_cmds | built | - | - |  |
| mtree | /usr/sbin/mtree | file_cmds | built | 8/8 | 2/8 |  |
| mv | /bin/mv | file_cmds | built | 10/10 | 10/10 |  |
| ncal | /usr/bin/ncal | misc_cmds | built | - | - |  |
| ndp | /usr/sbin/ndp | network_cmds | built | - | - |  |
| netstat | /usr/sbin/netstat | network_cmds | built | - | - |  |
| newgrp | /usr/bin/newgrp | system_cmds | built | - | - |  |
| nice | /usr/bin/nice | shell_cmds | built | 2/2 | 2/2 |  |
| nl | /usr/bin/nl | text_cmds | built | 9/9 | 9/9 |  |
| nohup | /usr/bin/nohup | shell_cmds | built | 1/1 | 0/1 |  |
| nologin | /sbin/nologin | system_cmds | built | - | - |  |
| nvram | /usr/sbin/nvram | system_cmds | built | - | - |  |
| od | /usr/bin/od | (script or second name) | built | 11/11 | 11/11 |  |
| passwd | /usr/bin/passwd | system_cmds | built | - | - |  |
| paste | /usr/bin/paste | text_cmds | built | 7/7 | 7/7 |  |
| patch | /usr/bin/patch | patch_cmds | built | 2/2 | 2/2 |  |
| path_helper | /usr/libexec/path_helper | shell_cmds | built | - | - |  |
| pathchk | /usr/bin/pathchk | file_cmds | built | 5/5 | 5/5 |  |
| pax | /bin/pax | file_cmds | built | 9/9 | 5/9 |  |
| pgrep | /usr/bin/pgrep | (script or second name) | built | 0/1 | 0/1 |  |
| ping | /sbin/ping | network_cmds | built | - | - |  |
| ping6 | /sbin/ping6 | network_cmds | built | - | - |  |
| pkill | /usr/bin/pkill | adv_cmds | built | - | - |  |
| pr | /usr/bin/pr | text_cmds | built | 11/11 | 11/11 |  |
| printenv | /usr/bin/printenv | bash | built | 2/2 | 2/2 |  |
| printenv | /usr/bin/printenv | shell_cmds | built | 2/2 | 2/2 |  |
| printf | /usr/bin/printf | shell_cmds | built | 15/15 | 15/15 |  |
| ps | /bin/ps | adv_cmds | built | - | - |  |
| purge | /usr/sbin/purge | system_cmds | built | - | - |  |
| pwd | /bin/pwd | shell_cmds | built | 2/2 | 2/2 |  |
| pwd_mkdb | /usr/sbin/pwd_mkdb | system_cmds | built | - | - |  |
| quota | /usr/bin/quota | diskdev_cmds | built | - | - |  |
| quotacheck | /sbin/quotacheck | diskdev_cmds | built | - | - |  |
| quotaon | /usr/sbin/quotaon | diskdev_cmds | built | - | - |  |
| rarpd | /usr/sbin/rarpd | network_cmds | built | - | - |  |
| readlink | /usr/bin/readlink | (script or second name) | built | 1/1 | 1/1 |  |
| realpath | /bin/realpath | shell_cmds | built | 5/5 | 5/5 |  |
| reboot | /sbin/reboot | system_cmds | built | - | - |  |
| renice | /usr/bin/renice | shell_cmds | built | - | - |  |
| repquota | /usr/sbin/repquota | diskdev_cmds | built | - | - |  |
| rev | /usr/bin/rev | text_cmds | built | 3/3 | 3/3 |  |
| rm | /bin/rm | file_cmds | built | 16/16 | 16/16 |  |
| rmdir | /bin/rmdir | file_cmds | built | 4/4 | 4/4 |  |
| route | /sbin/route | network_cmds | built | - | - |  |
| rpcgen | /usr/bin/rpcgen | developer_cmds | built | - | - |  |
| rs | /usr/bin/rs | text_cmds | built | 4/4 | 4/4 |  |
| sa | /usr/sbin/sa | system_cmds | built | - | - |  |
| sc_usage | /usr/bin/sc_usage | system_cmds | built | - | - |  |
| script | /usr/bin/script | shell_cmds | built | - | - |  |
| sdiff | /usr/bin/sdiff | patch_cmds | built | 1/1 | 1/1 |  |
| sed | /usr/bin/sed | text_cmds | built | 45/45 | 42/45 |  |
| seq | /usr/bin/seq | shell_cmds | built | 10/10 | 10/10 |  |
| sh | /bin/sh | shell_cmds | built | - | - |  |
| sha1 | /sbin/sha1 | (script or second name) | built | 1/1 | 1/1 |  |
| sha224 | /sbin/sha224 | (script or second name) | built | 1/1 | 1/1 |  |
| sha256 | /sbin/sha256 | (script or second name) | built | 1/1 | 1/1 |  |
| sha384 | /sbin/sha384 | (script or second name) | built | 1/1 | 1/1 |  |
| sha512 | /sbin/sha512 | (script or second name) | built | 1/1 | 1/1 |  |
| shar | /usr/bin/shar | (script or second name) | built | 1/1 | 0/1 |  |
| shlock | /usr/bin/shlock | shell_cmds | built | - | - |  |
| shutdown | /sbin/shutdown | system_cmds | built | - | - |  |
| sleep | /bin/sleep | shell_cmds | built | 2/2 | 2/2 |  |
| sort | /usr/bin/sort | text_cmds | built | 59/59 | 59/59 |  |
| split | /usr/bin/split | text_cmds | built | 9/9 | 9/9 |  |
| spray | /usr/sbin/spray | network_cmds | built | - | - |  |
| stat | /usr/bin/stat | file_cmds | built | 17/17 | 13/17 |  |
| stdbuf | /usr/bin/stdbuf | shell_cmds | built | - | - |  |
| stty | /bin/stty | adv_cmds | built | - | - |  |
| su | /usr/bin/su | shell_cmds | built | 1/1 | 0/1 |  |
| sync | /bin/sync | system_cmds | built | - | - |  |
| sysctl | /usr/sbin/sysctl | system_cmds | built | - | - |  |
| tabs | /usr/bin/tabs | adv_cmds | built | - | - |  |
| tail | /usr/bin/tail | text_cmds | built | 14/14 | 14/14 |  |
| tar | /usr/bin/tar | (script or second name) | built | 9/9 | 4/9 |  |
| taskpolicy | /usr/sbin/taskpolicy | system_cmds | built | - | - |  |
| tee | /usr/bin/tee | shell_cmds | built | 3/3 | 3/3 |  |
| test | /bin/test | shell_cmds | built | 7/7 | 7/7 |  |
| time | /usr/bin/time | shell_cmds | built | - | - |  |
| touch | /usr/bin/touch | file_cmds | built | 13/13 | 13/13 |  |
| tr | /usr/bin/tr | text_cmds | built | 16/16 | 16/16 |  |
| traceroute | /usr/sbin/traceroute | network_cmds | built | - | - |  |
| traceroute6 | /usr/sbin/traceroute6 | network_cmds | built | - | - |  |
| true | /usr/bin/true | shell_cmds | built | 1/1 | 1/1 |  |
| truncate | /usr/bin/truncate | file_cmds | built | 9/9 | 9/9 |  |
| tsort | /usr/bin/tsort | misc_cmds | built | - | - |  |
| tty | /usr/bin/tty | adv_cmds | built | - | - |  |
| ul | /usr/bin/ul | text_cmds | built | 3/3 | 0/3 |  |
| umount | /sbin/umount | diskdev_cmds | built | - | - |  |
| uname | /usr/bin/uname | shell_cmds | built | 4/4 | 3/4 |  |
| uncompress | /usr/bin/uncompress | (script or second name) | built | 2/2 | 2/2 |  |
| unexpand | /usr/bin/unexpand | text_cmds | built | 3/3 | 3/3 |  |
| unifdef | /usr/bin/unifdef | developer_cmds | built | - | - |  |
| uniq | /usr/bin/uniq | text_cmds | built | 10/10 | 10/10 |  |
| units | /usr/bin/units | misc_cmds | built | - | - |  |
| unvis | /usr/bin/unvis | text_cmds | built | 4/4 | 4/4 |  |
| users | /usr/bin/users | shell_cmds | built | - | - |  |
| vifs | /usr/sbin/vifs | system_cmds | built | - | - |  |
| vipw | /usr/sbin/vipw | system_cmds | built | - | - |  |
| vis | /usr/bin/vis | text_cmds | built | 10/10 | 10/10 |  |
| vm_stat | /usr/bin/vm_stat | system_cmds | built | - | - |  |
| vsdbutil | /usr/sbin/vsdbutil | diskdev_cmds | built | - | - |  |
| w | /usr/bin/w | shell_cmds | built | - | - |  |
| wait4path | /bin/wait4path | system_cmds | built | - | - |  |
| wc | /usr/bin/wc | text_cmds | built | 25/25 | 25/25 |  |
| what | /usr/bin/what | shell_cmds | built | 1/1 | 0/1 |  |
| whereis | /usr/bin/whereis | shell_cmds | built | 2/2 | 0/2 |  |
| which | /usr/bin/which | shell_cmds | built | 2/4 | 4/4 |  |
| who | /usr/bin/who | shell_cmds | built | - | - |  |
| whois | /usr/bin/whois | adv_cmds | built | - | - |  |
| write | /usr/bin/write | basic_cmds | built | - | - |  |
| xargs | /usr/bin/xargs | shell_cmds | built | 9/9 | 8/9 |  |
| xattr | /usr/bin/xattr | file_cmds | built | 17/17 | 17/17 |  |
| yes | /usr/bin/yes | shell_cmds | built | 2/2 | 2/2 |  |
| zcat | /usr/bin/zcat | (script or second name) | built | 1/1 | 1/1 |  |
| zdump | /usr/sbin/zdump | system_cmds | built | - | - |  |
| zic | /usr/sbin/zic | system_cmds | built | - | - |  |
| zlog | - | system_cmds | not built | - | - | needs CoreSymbolication/CoreSymbolication.h |
| zprint | - | system_cmds | not built | - | - | needs CoreSymbolication/CoreSymbolication.h |

242 built, 5 not built.
