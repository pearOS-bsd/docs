# Workqueue emulation: lost thread requests (darwinator)

Code: `darwinator/src/syscalls_workq.c`. Test: `darwinator/tests/c/wqreq.c`.

## How it works
XNU starts a dispatch worker when an event arrives. darwinator has no such upcall: parked pool threads poll the thread requests (`req[]`) of workloops that libdispatch made with `NOTE_WL_THREAD_REQUEST`. Before a pool thread takes a request it reads the queue state (`dq_state`, address `eaddr`) with `copyin`, with the lock off, and drops the request if the state no longer matches the mask/value of the request ("stale", as XNU does not wake for a changed state).

## The bug
libdispatch updates the request of the same workloop with a second `NOTE_WL_THREAD_REQUEST` (new mask and value). If that came while a pool thread judged the old version (lock off), the thread then dropped the slot `req[k]` by `eaddr` alone, which threw away the new request, whose state matched. The workloop never got a thread. The connection queue of an XPC connection is such a workloop, so the first message of the connection was never sent: Apple's `mdfind`, `mdutil`, `mdcfg` hung in `mach_msg` receive, about 1 in 20 launches (6 of 100 against a bare 30-line XPC echo server `d/darwin/mds/test/xpcecho.c`).

## The fix
Each request carries a generation (`gen`, new at every add or update). After the lock is off and taken again, the thread drops the request only if id and generation are those it judged; if they changed, it judges the new version (`k--`). Sysctl `kern.darwinator.wq_judge_delay_us` (default 0, tests only) widens the window.

## Evidence (private lab VM, FreeBSD 14.5 amd64, Apple's `mdcfg paths` against the echo service, 5 s limit)
- module before the fix: 299 of 300 answered, 1 hung.
- module with the fix: 1000 of 1000 answered, 0 hung (earlier run of 100: 100).
- `tests/c/wqreq` with `wq_judge_delay_us=300`: without the fix "10 lost request(s)"; with the fix 6000 updated requests, a thread came for each. Run by `tests/run.sh`.

## Not verified
arm64 runtime of the test (CI builds it; the test is x86-64 only like `kqid`); the Mac VM has the XNU behaviour only by reading, the claim "XNU does not wake for a changed state" is from the existing code comment.

# Workloop synchronisation: wakes crossed between processes (2026-12-24)

Seen as: clients of a service that dies (and programs at login) stopped in `_dispatch_lane_class_dispose` ("release of a locked queue" or "queue with corrupt state", dq_state `0x1ffe2000000001`: idle but still ENQUEUED), sometimes SIGSEGV/SIGBUS in the queue drain.  ControlCenter and WindowManager most often.

## Cause
The waiters of `NOTE_WL_SYNC_WAIT`/`NOTE_WL_SYNC_WAKE` were in one table keyed by the ident alone.  The ident is a thread port name, unique only inside a process (the main thread has the same one in every process).  A wake that comes before its wait is kept in the table; the wait of another process (or of another workloop) with the same name took it and returned at once.  That thread went on as the owner of a queue it did not hold, took the pending thread request back and the servicer released the queue while it was enqueued.  XNU keeps one knote per waiter in the workloop of the process.

## Fix
The key is (pid, workloop, ident); the entries go when the process exits (`darwin_wl_sync_exit`).  Test: `tests/c/wqsyncwake.c` (red on the previous module: the other process and the other workloop both take the wake).

## Evidence (private 4 GB VM, UFS copy of the image of 2026-12-19, current module, the image's old `lsd`)
Thread-request log of two crashes (debug module): thread request served to a pool thread; the main thread's `SYNC_WAIT` returned with no `SYNC_WAKE` from anybody in that process; it sent `EV_DELETE`, `SYNC_WAKE`, `SYNC_END` as owner; the pool thread never came back and crashed.
Reproduction: kill `ControlCenter`, `NotificationCenter`, `WindowManager`, then `lsd` while they start.  Previous module, 48 rounds: 2 corrupt-state deaths of ControlCenter/WindowManager plus SIGSEGV/SIGBUS.  Fixed module, 72 rounds: none of these.  Still seen in those 72: `lsd` (the image's old one) SIGSEGV in `objc_release` 3 times and abort twice, NotificationCenter SIGBUS in `CFRetain` once (not analysed).

# Thread requests taken back too late: ESTALE (2026-12-24)

Found while reading the same path.  `EV_DELETE` of a thread request without `NOTE_WL_IGNORE_ESTALE` on a queue that has work again is answered `ESTALE`.  darwinator zeroed fflags, mask and state in that answer (libdispatch stops on such an answer), and when the change came with `WQOPS_THREAD_WORKLOOP_RETURN` it dropped the error and parked the thread.  XNU starts the same thread again with the error events (libpthread `kern/kern_support.c`, `workq_handle_stack_events`).  Fixed; test `tests/c/wqestale.c`.  Only errors of `EVFILT_WORKLOOP` are given back to the thread; errors of other filters are dropped as before (XNU gives them back too: not done).
