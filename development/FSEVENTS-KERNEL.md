# /dev/fsevents in the kernel module (darwinator)

Status 2026-12-20, branch `feat/fsevents-kernel` of `darwinator` (not merged: darwinator merges only after a full Finder end-to-end run).

`/dev/fsevents` is the kernel's change feed for the file system.  Apple's `fseventsd` (here: the daemon that `coreservicesd` and the FSEvents framework
sit on) opens it, clones it and reads a stream of records about every file that is created, deleted, renamed, written, chmod'ed and so on.  Before this
change darwinator opened `/dev/fsevents` as `/dev/null` and answered the clone ioctl with a pipe that never got data, so no program ever saw a change.
Now the clone is a real watcher and the module sends real events.

Source: `src/fsevents.c`, constants in `src/darwin_fsevents.h`, Apple's originals kept as references in `upstream/xnu-fsevents/` (`vfs_fsevents.c`,
`fsevents.h`, APSL 2.0, with `PROVENANCE.md`).  `fsevents.c` is a rewrite for FreeBSD of what xnu does, with the APSL header and "Modified for pearOS".

## What xnu does (the reference)

`bsd/vfs/vfs_fsevents.c` (the device), `bsd/sys/fsevents.h`, and the `add_fsevent()` call sites in `vfs_syscalls.c`, `vfs_vnops.c`, `kpi_vfs.c`.

* `open("/dev/fsevents")`, then `ioctl(fd, FSEVENTS_CLONE, {int8 *event_list, int32 num_events, int32 event_queue_depth, int32 *fd})`: the new descriptor
  is the watcher.  `num_events` 1 to 4096 (else EINVAL); `event_list[type]` is FSE_REPORT (1) or FSE_IGNORE (0); a queue depth of 0 or more than
  100 x 4096 means 4096; at most 8 watchers (ENOSPC).
* Every event is made once, with a reference count, and put in the queue of each watcher that wants its type (and whose device filter does not exclude the
  device).  A watcher's queue is a ring of `event_queue_depth` entries; when it is full the watcher gets the DROPPED flag.  There are at most 4096 event
  records queued at once; with none free every watcher gets the DROPPED flag (ENOSPC for the caller of add_fsevent, which nobody sees).
* A watcher that is not a system service (no `com.apple.private.vfs.fsevents-watcher` and sister entitlements) loses its whole queue when it is more than
  3/4 full (DROPPED flag), and does not see paths with `/.Spotlight-V100/`, `/.MobileBackups/`, `/Backups.backupdb/`.
* `read()` needs a buffer of at least 2048 bytes (else EINVAL), sleeps while the queue is empty (O_NONBLOCK is not looked at), is refused with EAGAIN
  when another thread is reading.  A pending DROPPED flag comes first as the record `int32 999, int32 0, uint16 0xb33f` (10 bytes).  An event that does not
  fit in what is left of the buffer stays in the queue.  Events are delivered after 10 ms, or at once when more than 16 are waiting.
* The record: `int32 type`, `int32 pid`, then argument tuples `uint16 argtype, uint16 size, bytes` and `uint16 0xb33f` (FSE_ARG_DONE).  Arguments of a file:
  STRING (the path, with the NUL), DEV (4), INO (8), MODE (4: the file type bits and the permission bits, 1<<31 for a hard link), UID (4), GID (4: really the
  document id); then the time (INT64, `mach_absolute_time` of the event).  With `FSEVENTS_WANT_COMPACT_EVENTS` the five arguments after the path are one FINFO (24
  bytes: ino, dev, mode, uid, docid).  With `FSEVENTS_WANT_EXTENDED_INFO` the type carries flags in its top 4 bits (combined, contains dropped events).
  A rename sends the two paths and the facts of both (no facts for a target that did not exist) and the time once, at the end.
* Other ioctls: `FSEVENTS_DEVICE_FILTER` (devices whose events are NOT wanted), `FSEVENTS_GET_CURRENT_ID` (time of the newest event), `FSEVENTS_UNMOUNT_PENDING_ACK`.
* An event equal to the previous one (same type, same process, same path, less than 1 s apart) is dropped, for the types that can repeat
  (STAT_CHANGED, CONTENT_MODIFIED, FINDER_INFO_CHANGED, CREATE_DIR, XATTR_*); never for CREATE_FILE, DELETE, RENAME, EXCHANGE, CHOWN, CLONE.  When the reader takes
  the newest event, the memory of the previous one is reset.

## How the module makes events

FreeBSD's VFS has no hook that sees every change.  darwinator already implements the Darwin system calls, so the events are made there: `darwin_fsevents_init()`
puts a wrapper (`fse_wrap`) around each Darwin call that changes a file and, after the call succeeded, posts the event that xnu posts for it.  (Nothing is done
while no watcher exists, except that the files opened for writing are not tracked then.)

| Darwin call | event(s), as xnu |
|---|---|
| open, openat, open_extended with O_CREAT, file made | CREATE_FILE (path, facts) |
| open with O_TRUNC, file existed | STAT_CHANGED (O_TRUNC of a file just made: nothing) |
| the last close of a file that was written (write, pwrite, writev, ftruncate, truncate by O_TRUNC), also at process exit | CONTENT_MODIFIED |
| mkdir, mkdir_extended, mkdirat | CREATE_DIR |
| mknod, mkfifo (+ _extended, at), symlink, symlinkat | CREATE_FILE |
| link, linkat | CREATE_FILE (new name, facts of the file) then STAT_CHANGED for the directory of the old name if it is another one |
| unlink, unlinkat, rmdir | DELETE (path, facts from before the call) |
| rename, renameat, renameatx_np | RENAME (from path + facts, to path + facts if the target existed) |
| chmod, fchmod, fchmodat, chown, lchown, fchown, fchownat (not with uid and gid both -1) | CHOWN (xnu: any change of owner, group or mode) |
| chflags, fchflags, truncate, ftruncate, utimes, futimes | STAT_CHANGED |
| setxattr, fsetxattr | XATTR_MODIFIED |
| removexattr, fremovexattr | XATTR_REMOVED |

Paths are those of the real directory (links in the path resolved, the last name as given), and, when `kern.darwinator.two_volumes` is not 0, files of the data
volume carry the prefix `/System/Volumes/Data` as on a Mac (the "no firmlink" path).  `dev` is what stat shows for the file, `ino` is `darwin_file_id`.  Events
in `/dev` are not made.  A file that was opened for writing gets a copy of its file operations table (write, truncate, close replaced; `struct fse_vops`) that
remembers the write and the name, so the close at process exit works too.  The module cannot be unloaded while a watcher or such a file exists.

## Evidence: the same program on a real Mac

`tests/mac/fsevents-dump.c` (one source) opens `/dev/fsevents`, clones it, does about 50 file operations in a directory and prints each record as a canonical line
(device and inode numbers as labels, the directory as `$D`, pid as self, time as >0).  Built with clang on the Mac VM (macOS 26.7.2, x86-64), run as root, its output is
`tests/data/fsevents-mac.txt` (plain), `-mac-x.txt` (extended info), `-mac-c.txt` (compact), `-mac-l.txt` (hard links).  Findings from the Mac, all reproduced:

* the path is `/System/Volumes/Data/private/tmp/fskd/a` for a file in `/private/tmp` (and for `/Users`): the data volume prefix is in the record;
* chmod and chown send CHOWN, also when nothing changes; two chmods in a row are two events, two utimes in a row are one;
* open(O_CREAT) sends CREATE_FILE at once, a write sends nothing, the close sends CONTENT_MODIFIED; a read-only open and a close without a write send nothing;
* O_TRUNC of an existing file: STAT_CHANGED at the open and CONTENT_MODIFIED at the close; O_TRUNC together with O_CREAT of a new file: only CREATE_FILE;
* rename onto a missing name: second path without facts (154 bytes), onto an existing name: facts of both (198 bytes);
* a symbolic link in a path is resolved (`lnk/f` is `real/f`), chmod through a link is CHOWN of the target;
* an unread queue of depth 8 gives `FSE_EVENTS_DROPPED` (10 bytes);
* setxattr of `com.apple.FinderInfo` is XATTR_MODIFIED (not FINDER_INFO_CHANGED); clonefile is CLONE (two files) then CREATE_FILE; exchangedata sends nothing on APFS.

The test: `tests/c/fsevents.c` is the same source built freestanding (no libSystem); `tests/run.sh` runs it as root in the three modes and diffs with the Mac's files: they are
byte for byte the same.  The Mac's own binary (built on the Mac, Apple's libSystem) also runs on the FreeBSD VM under darwinator and prints the same text.
`tests/c/fsevents-api.c` checks what a list of operations cannot show: the event list, device filter, two watchers, current id, poll, kqueue (EVFILT_READ with the count), the
process-exit close, the queue overflow, the limit of 8 watchers, the answers to wrong requests.  CI is `.github/workflows/ci.yml` (it runs `tests/run.sh`).

## What is not the same as the Mac / not done

* **Native FreeBSD processes** make no events.  The only way in is the MAC framework (`options MAC` is in the kernel), but its vnode hooks are checks before the call
  (`mpo_vnode_check_unlink`, `_rename_*`, `_setmode` ...), there is no hook after a create, so events would come before the call is done, for calls that may still fail, and the
  facts of a new file would be missing.  Not worth it; the programs of the system that matter run as Darwin processes.
* **Hard links**: the Mac sends the event for the file once for each of its names (`[h1, h1, hd/h2]` for a setxattr of a file with two names; it asks APFS for the next link).
  FreeBSD cannot list the names of a file, so only the name that was used gets an event.  The mode carries the hard link flag (1<<31) when the file has more than one name,
  as on the Mac.  The DELETE of the last name of a file that had hard links carries no facts on the Mac; here it does.
* Not made because the Darwin calls are not implemented in the module (they answer ENOTSUP): FSE_EXCHANGE (exchangedata), FSE_CLONE (clonefile), FSE_FINDER_INFO_CHANGED (setattrlist),
  and the events of copyfile.  Not made at all: FSE_DOCID_CREATED/CHANGED, FSE_ACTIVITY, FSE_UNMOUNT_PENDING (and `FSEVENTS_UNMOUNT_PENDING_ACK` answers EINVAL), FSE_ACCESS_GRANTED.
* Files opened by `posix_spawn` file actions, by `openbyid_np` or by the kernel are not tracked, so their last close sends no CONTENT_MODIFIED.  mmap writes are not "written" (as on a Mac).
* A watcher counts as a system service only when the code signature of its executable has one of the three watcher entitlements; an unsigned `fseventsd` is treated like any
  program: it loses its queue at 3/4 and does not see the Spotlight directories.  Apple's own binaries (copied from the Mac) are signed.
* The time is nanoseconds of uptime (the module's `mach_absolute_time`), as in the commpage.
* The queue overflow output is not byte-comparable: on the Mac the system's own events race with the test; the semantics (DROPPED first, the queue of a slow watcher emptied) are those of the source.
* Only x86-64 was run.  The code has nothing machine specific, but arm64 was not built or run.

## Running it

On the FreeBSD VM (lab VM, `ssh -p 2222`): load the module (`kldload ./darwinator.ko`, `sysctl kern.darwinator.dyld=1 kern.darwinator.two_volumes=2 kern.darwinator.use_cache=1`),
`sh tests/run.sh` as root.  `sysctl kern.darwinator.fsevents` shows the watchers, the queued events, the files that carry the write tracking, the coalesced and the dropped counts, and
`kern.darwinator.fsevents.max_events` (4096, xnu's `kern.maxkfsevents`).  `sysctl kern.darwinator.debug=1` prints the opens and clones and the files for which no path could be found.

## Not checked against a Mac

Done by reading xnu only, not run on the Mac: mknod, mkfifo and their _extended / at forms, symlinkat, linkat, renameat, renameatx_np (the flags swap and exclusive are refused by the module),
the *at forms of chmod, chown and unlink, open_extended, fchflags, fsetxattr, fremovexattr, the DEVICE_FILTER and the kqueue filter (checked only against the source), the
entitlement test (`darwin_has_entitlement`, needs a signed binary), the non-system watcher rules (the 3/4 queue loss was seen; the directory filter was not).

## Open for the daemon's sake
* Extended ACLs are not stored, so `.fseventsd` does not get Apple's `everyone allow readextattr`.
* `link()` inside one directory and the removal of a last hard link differ from xnu (`FSEVENTSD.md` section 5).
