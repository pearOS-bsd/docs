# fseventsd (Apple's FSEvents daemon) on pearOS

Code: repository `d`, `darwin/fseventsd`.  Test client: `darwin/fseventsd/test/fsprobe.c`.  Apple binaries are never in a repository: everything below was read from
the Mac VM (macOS 26.7.2, x86_64 slice), from the dyld cache (`FSEvents.framework`, the client) and from Apple open source (xnu `bsd/vfs/vfs_fsevents.c`, `bsd/sys/fsevents.h`, read on GitHub apple-oss-distributions/xnu).

## Parts and who owns them
| part | where | state |
|---|---|---|
| kernel stream `/dev/fsevents` | darwinator | real events from Mach-O processes; see `FSEVENTS-KERNEL.md` |
| daemon `fseventsd` (Mach service `com.apple.FSEvents`) | `d/darwin/fseventsd`, in the image (`iso/build.sh`) | this document |
| client (`FSEventStream*` of CoreServices) | Apple's own (in the shared cache); ours: `CoreServices/FSEvents` | Apple's used on the image; ours differential-tested against it |
| Finder | `apps/finder-cocoa/FCWatch.m` | one stream per shown folder and the desktop; a vnode source stays for native FreeBSD programs |

## 1. Kernel records (xnu, verified against the real kernel of the Mac VM)
`int32 type` (FSE_CREATE_FILE 0, DELETE 1, STAT_CHANGED 2, RENAME 3, CONTENT_MODIFIED 4, EXCHANGE 5, FINDER_INFO_CHANGED 6, CREATE_DIR 7, CHOWN 8, XATTR_MODIFIED 9, XATTR_REMOVED 10, DOCID_CREATED 11, DOCID_CHANGED 12, UNMOUNT_PENDING 13, CLONE 14, ACTIVITY 15),
`int32 pid`, then arguments `uint16 type, uint16 len, data` (STRING 2 = path with NUL, DEV 9, INO 7 (8 bytes), MODE 10 (int32: S_IFMT and perms; bit 31 hard link, 30 last hard link, 27 clone), UID 8, GID 11 (carries the document id), INT64 5 = time stamp last), end `uint16 0xb33f`.
`FSEVENTS_CLONE` = `_IOW('s',1,{int8 *list; int32 n; int32 depth; int32 *fd})` = 0x80187301.  Dump of the real kernel (`test/fsdump.c`, root, on the Mac VM) for `touch; echo >; mv; mkdir; chmod; ln; rm; rmdir`:

    type 0 pid .. | str '/System/Volumes/Data/private/tmp/fw/k1' | arg9(4)=0x1000008 | arg7(8)=0x21ed09 | arg10(4)=0x81a4 | arg8(4)=0x1f5 | arg11(4)=0x0 | arg5(8)=time
    type 3 pid .. | str '.../k1' | dev ino mode uid gid | str '.../k2' | time          (rename: the destination has attributes only when it existed)
    type 0 pid .. | str '.../k3' | ... arg10(4)=0x80008180 ...                          (hard link: mode bit 31)
    type 1 pid .. | str '.../k3' | time                                                  (last link gone: path only, no dev: the daemon finds the volume by the path)

Paths are full paths as the kernel names them, the data volume as `/System/Volumes/Data/...`.  On pearOS darwinator's paths are plain; the daemon puts `/System/Volumes/Data` in front for the data volume (the framework registered the stream with that prefix: `fakelink` translation in the client) and the client takes it off again (`caller_path`).

## 2. History on disk (`<volume>/.fseventsd`, read from the Mac VM)
* `fseventsd-uuid`: the volume UUID as 36 characters, no newline (mode 0600).  Directory mode 0700 root:admin with an ACL `group:everyone allow readextattr` (section 7).
* Log files: gzip, named by 16 hex digits = **highest event id in the file plus one**.  A file holds consecutive gzip members (one page each).  A page: `"3SLD"`, u32 CRC, u32 page length (all little endian), records.  Older pages: `1SLD` records are path, id, flags; `2SLD` add the inode; a big-endian writer reverses the magic (`DLS1`..) and every number; old pages use the same table without the shift in the checksum (0x10000d730). Ours reads all of them as Apple does (0x10000eac2, 0x10001331a) and writes `3SLD`.
* Record: `path` (relative to the volume root, no leading slash) `\0`, `u64 event id`, `u32 flags`, `u64 inode`, `u32` (document id).  Records are in creation order of the entries, ids are not monotonic (an entry that is merged later gets the newest id).
* Header CRC = CRC-32 with polynomial 0x04C11DB7, MSB first, no reflection, init 0, no final xor, result 0 becomes 1, over the whole page with the CRC field zeroed (daemon 0x100003ecd, table built at 0x100010ed3; checked on all 4 pages of the Mac files).
* Pages are about 256 KB, a file is closed at 4 MB uncompressed (`0x400000`).  Markers `.fseventsd/no_log` (no files), `.fseventsd/ignore` (volume ignored: UUID answer `NO-UUID-VOLUME-IS-IGNORED`).  Unknown device: `NO-UUID-NO-DEV-INFO`.
* Ours writes the same pages, compressed with libz of the Mac.  Reading handles any deflate (own inflate).

## 3. Wire to the client (MIG, found by decompiling `FSEvents.framework` (client stubs, the d2f server) and `fseventsd` (server tables 0x10001f9b8)); names are ours
Service `com.apple.FSEvents` (client: `bootstrap_look_up2`).  Subsystem **f2d** from 66000, reply id = request + 100:

| id | routine | request (after header 24 and NDR 8 where it is simple) | reply |
|---|---|---|---|
| 66000 | register | complex, 5 descriptors: port (MAKE_SEND of the client's callback port), OOL path offsets u32[n], OOL path blob, OOL exclusion offsets, OOL exclusion blob; inline @112: dev, n, n, bloblen, nexcl, nexcl, exclbloblen, u64 latency in microseconds (8, unaligned), u32 flags, u64 sinceWhen; size 0xa0 | complex, 1 port (the stream's private port, MAKE_SEND), size 0x28 |
| 66001 | flush (private port) | - | u64 @36: id of the last event sent to this stream (0: nothing to wait for), size 0x2c |
| 66002 | get server uuid | dev @32 | 36 bytes of the UUID text @36, size 0x48 |
| 66003 | current event id | - | u64 @36, size 0x2c |
| 66004 | last event id before time | dev @32, u64 time @36 (the client sends the CFAbsoluteTime as an integer; the daemon compares it with the file ctime in Unix seconds: Apple's behaviour, observed) | u64 @36 = (highest id of the newest file whose ctime <= time) + 1, 0 if none |
| 66005 | purge up to id | dev, u64 id; sender uid must be 0, else return code 5 and result 13 | u32 result (0 ok), size 0x28 |
| 66006 | unregister (private port) | - | simple |

Port notes: the private port gets a no-more-senders request (70); when the client dies the stream is dropped.  Registration limits: n <= 0x1000, blob <= 0x400000.  A bad request answers MIG error 0x10000003, an unknown id -303.

Callback **d2f** id 67000, daemon to client, `msgh_bits 0x80000013` (complex, no reply, send timeout), size 0x78: 4 OOL descriptors (copy, 16 bytes each @28): path offsets u32[n], flags u32[n], event ids u64[n], path blob; NDR @92; inline @100: n, n, n, n, bloblen.
The client **requires**: n equal in all arrays; the stream must be started; a **HistoryDone** batch (flags 0x10) must be a batch of exactly **one** event (else the history wait is never cleared and `FSEventStreamFlushSync` hangs).  After the blob entry of a path the client may read `u64 inode` (UseExtendedData) and `u32` (a "document id") behind the NUL if the entry is long enough.
Paths of the data volume carry the `/System/Volumes/Data` prefix on the wire; flags are **not** the public `kFSEventStreamEventFlag*` values but a daemon encoding the client converts (client `implementation_callback_rpc`):

| wire bit | public flag | | wire bit | public flag |
|---|---|---|---|---|
| 0 (0x1) | ItemCreated | | 19 | IsLastHardlink |
| 1 | ItemRemoved | | 20 | IsHardlink |
| 2 | ItemInodeMetaMod | | 21 | OwnEvent |
| 3 | ItemRenamed | | 22 | IsSymlink |
| 4 and 5 | ItemModified | | 23 / 24 | IsFile / IsDir |
| 6 | FinderInfoMod + XattrMod | | 25 / 26 | Mount / Unmount |
| 7 | ItemCreated (directory) | | 27 | HistoryDone |
| 8 | ItemChangeOwner | | 28 | EventIdsWrapped |
| 9, 10 | ItemXattrMod | | 29 / 30 / 31 | MustScanSubDirs / UserDropped / KernelDropped |
| 14 | ItemCloned | | | |

The page files store the same u32 (checked: Mac pages show 0x800319 = created+renamed+modified+owner+xattr, file; 0x1000082 = directory created and removed; 0x804000 = cloned file).

## 4. Behaviour observed on the Mac (differential `test/scenarios.sh`, both daemons, same output)
* Events of one path that arrive together are one event: flags ORed, id of the last (create + write + rename of a file: 0x11900 = IsFile+Modified+Renamed+Created; the renamed-to path then deleted: 0x10a00).  A later event of the same path re-reports the accumulated flags (not reproduced: see below).
* Replay `sinceWhen = X` delivers entries with id **greater than** X, then a lone HistoryDone event whose path is the stream root and whose id is the last replayed id (0x10).  Without FileEvents the stream gets the **containing directory with a trailing slash and flags 0**.  `sinceNow` has no history event.
* `FSEventsCopyUUIDForDevice` of a device without logs (devfs) gives NULL (the text `NO-UUID-...` is not a UUID).  `FSEventStreamFlushSync` returns when the events the daemon already holds are delivered; the Mac's daemon lags about 50-100 ms behind the kernel, so a flush right after an operation can return first.

## 5. Test results

`test/scenarios.sh` (live file events, replay since an id, directory level, UUID / current id, purge / before-time), run with Apple's client against our daemon on darwinator, gives the same output as Apple's daemon (`test/expected-apple.txt`); Apple's own output varies by one split event from run to run.

Kernel side (darwinator):
1. `link()` sends `FSE_STAT_CHANGED` for the directory of the old name, also when it is the same directory.
2. Deleting the last name of a file that had several links sends the path only (darwinator remembers the last 256 files it saw with several names).
3. Extended ACLs are stored (`system::com.apple.system.Security`), so `.fseventsd` keeps its ACL.
4. Only paths of the data volume get `/System/Volumes/Data` in front; a file of another mounted volume is named `/Volumes/NAME/...`.
5. `fsctl` `HFSIOC_GET_MOUNT_TIME` / `HFSIOC_GET_LAST_MTIME` (section 10).

Native FreeBSD processes make no events (only Darwin system calls are reported).

## 6. Merge and replay (decompiled: event table 0x100005269 / 0x100005803, disk logger 0x10000b500)
* One entry per (path, inode, class of an "ignores itself" sender) for as long as a consumer still holds it: a client that has not been sent it, or the disk logger. A new event ORs its flags into the entry, which takes the new id. Once nobody holds it, flags start from zero.
* The disk logger is a client with latency 30 s; it runs earlier when its queue is half full (0x1000139bf). So the "window" is not a number of seconds: on the Mac a create's flags carried into a rename 2 s and 10 s later, not 20 s or 45 s later, depending on the logger's phase.
* Replay: one event per path (flags ORed, latest id), sorted by path; the HistoryDone id is the highest id.
* Never logged: volume-relative paths starting with `.Spotlight-V100`, `.fseventsd`, `.MobileBackups`, `Backups.backupdb`, or containing `/.ubd/` (0x100004e17).
* Directory-level streams get the entry flags masked with `0x7e23f800`.

## 7. Directory, ACL, pruning, unmount
* ACL (0x100008e03), set on `.fseventsd` after `mkdir 0700` and on `fseventsd-config`: `acl_init(1)`, one ALLOW entry for group `everyone` (`ABCDEFAB-CDEF-ABCD-EFAB-CDEF0000000C`), flags cleared, `ACL_READ_EXTATTRIBUTES`, `acl_set_file(ACL_TYPE_EXTENDED)`. Ours makes the same calls; darwinator stores it.
* There is no age rotation. Files close at 4 MB. The XPC activity `com.apple.fseventsd.daily` (0x1000106a6) prunes only a volume very low on space (`fsctl HFSIOC_GET_VERY_LOW_DISK` 0x4004681b; 786432 blocks on the Mac's APFS volume) and at most every 7 days (mtime of `fseventsd-config`): logs deleted, new UUID, `fseventsd-config` with the xattrs `fsevents.previous_uuid` and `fsevents.last_pruned_event_id`. An unreadable UUID also removes all old logs. Ours runs the same check from its own daily timer.
* "UnmountPending" (0x1000121e0) is a DiskArbitration unmount approval: write the volume's log, approve. Clients see no event, and Apple's daemon never uses ioctl 0x80047368.

## 8. Client access checks (0x100005edc, 0x10000b6ac)
* A client with `com.apple.private.vfs.authorized-access`, and root, are not filtered.
* Otherwise the delivery thread takes the client's uid and groups and `lstat`s each path, plus `sandbox_check file-read-metadata`; on ENOENT the parent must be readable, or the watched root owned by the client's uid. Mount and Unmount bypass the check.
* darwinator has no per-thread ids (`pthread_setugid_np`), so ours evaluates the permission bits itself; entitlements come from `csops(pid, 7)` (images that boot with `kern.darwinator.entitlements=0` answer EINVAL: nobody is entitled).
* `test/access.sh` as a normal user gives the same set on the Mac and on pearOS.

## 9. Other checks
* Restart: events written on SIGTERM are replayed from disk.
* Pruning (forced with `FSEVENTSD_PRUNE_SECONDS`, `FSEVENTSD_VERY_LOW_BLOCKS`): logs gone, UUID changed, `fseventsd-config` with both xattrs.
* Unmount approval: on the Mac with Apple's diskarbitrationd (`test/datest.c` + `test/daunmount.c`, an HFS+ image) the unmount succeeds after the approval. On pearOS the approval runs and the log is written, but diskarbitrationd refused the unmount of a memory disk (`0xf8da0003`); a plain `umount` worked.
* Finder on a running pearOS desktop: a file created from Terminal appears in the open window (Mach-O program: an `fsevents:` line in the Finder log; native `touch`: through the vnode source).

## 10. History against the volume (`check_vol_last_mod_time`, 0x100008599)
* At the first use of a volume with a readable `fseventsd-uuid`: `fsctl` 0x40046812 (`HFSIOC_GET_MOUNT_TIME`) and 0x40046813 (`HFSIOC_GET_LAST_MTIME`: last write before this mount), against the ctime of `fseventsd-uuid`.
* History is kept iff `(lastmtime <= ctime || lastmtime - ctime < 120) && (now - mounttime < 120 || now - ctime < 6)`. Otherwise all logs are removed (0x100008a97) and a new UUID is written (0x100008c5f). Apple then sends the CoreAnalytics event `com.apple.fseventsd.resetlogs`: that event is all that "resetlogs" is, and pearOS collects no analytics.
* The daemon touches `fseventsd-uuid` (`utimes`) when it lets go of a volume (unmount approval, shutdown; 0x10000d8d7). A volume whose requests fail (flag 0x200) loses its logs and `.fseventsd` then.
* `<volume>/.ramdisk-boot-done` skips the check once and is removed (0x1000084d1).
* Observed on the Mac: data volume answers with the boot time and the last write of the previous session; the sealed `/` answers last mtime 0.
* pearOS (darwinator `src/volume_times.c`): FreeBSD sets `mnt_time` for the UFS root only and a read-write mount overwrites the superblock's time, so for other UFS volumes the superblock is read before UFS mounts them. The nullfs data volume answers as the root. A UFS volume mounted before the module was loaded, and tmpfs or msdosfs, answer ENOTSUP.

## 11. Slow clients, sl-compat, sandbox
* Client queue: 457 slots (`0x1c9`), 8192 (`0x2000`) with `FullHistory` (0x100011cfd); full at capacity - 1 (0x100005803). What does not fit is dropped; a send times out after 10 s (0x100001c0b). Before the next batch one event tells the client (0x1000137e6, 0x10000fc10): the first watched path, wire flags `0x40000000` (public 0x3 = MustScanSubDirs | UserDropped), id = first dropped id. At most 32 events a message.
* Mac, stream with latency 0.1 and 3000 new files: all delivered, batches of 32. With the client callback asleep for 15 s: one drop event, 617 events delivered. pearOS: all delivered without sleep; one drop event and about 2300 events with it (the figure depends on timing).
* A record with the path `.fseventsd/sl-compat` ends the replay of its page (0x10000ef38).
* Filtered clients are also asked with `sandbox_check_by_audit_token(token, "file-read-metadata", SANDBOX_CHECK_NOFOLLOW | SANDBOX_CHECK_NO_REPORT | 1, path)`, on ENOENT for the parent.
* At the first use of a volume (0x100002f04): when the log file names span 2^31 ids or more, they are walked in order and an older ctime after a newer one ("Log files out of order") removes all logs and writes a new UUID. A read-only root keeps its log in `/private/var/db/fseventsd`.
* `test/unit.c` checks sl-compat, the old page formats, the queue, the history check, the file order and the fallback directory without taking the service.

## NOT verified / not done
* `FSEventsGetLastEventIdForDeviceBeforeTime`: the "+1" and the ctime rule come from one decompiled function and two observations.
* Kernel drops (`FSE_EVENTS_DROPPED`) reach the streams as `MustScanSubDirs | KernelDropped` (not provoked in a test).
* Mount and unmount events: observed on macOS 26.7.2 (`hdiutil`), `Mount` 0x40 and `Unmount` 0x80 on the volume path; ours does the same from EVFILT_FS and the mount table.
* The CoreAnalytics event is not sent (pearOS collects none).
* Ours delivers to all clients from one thread (Apple: one per client), so a client that does not read delays the others up to 200 ms once.
* The CI job on macOS runs the unit checks and the probes against the runner's own Apple daemon; the differential runs on the lab VM are by hand (`test/vm-run.sh`).

## Our framework client on pearOS (2026-12-29)

`CoreServices/FSEvents` (built on FreeBSD) with this daemon, on the live image with a shared cache disk, running
`FSEvents/test/fsdiff.c` as root and as a user, gives the Mac's output except:

* WatchRoot: the client's own `RootChanged` events (id 0) never arrive. The kqueue is filled, but `ktrace` shows no
  `kevent` call on it after the rename, so the dispatch read source on a kqueue does not fire. Cause not determined
  (darwinator or libdispatch).
* `FSEventsCopyUUIDForDevice` / `LastEventIdForDeviceBeforeTime` answer nothing for `/tmp`: it is a tmpfs there, with
  no history (on the Mac it is on the data volume).

Apple's own client, same program, dies on the image in CoreFoundation right after `FSEventStreamCreate`
(`FSEventStreamCopyPathsBeingWatched` / `CFStringGetCString`); not investigated.

Fixed with that run: the latency (microseconds, was read as a double and so ignored), file and document ids of
extended data, file events of a user's stream under the nullfs at `/System/Volumes/Data` (all were filtered out).
The run used the newer `darwinator.ko` of the lab VM, not the one of the dv26 image (not compared).
