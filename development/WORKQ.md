# Workqueue and workloop emulation

Code: `darwinator/src/syscalls_workq.c`.

XNU starts a dispatch worker when an event arrives. darwinator has no such upcall: parked pool threads poll the thread
requests of workloops that libdispatch made with `NOTE_WL_THREAD_REQUEST`.

## Thread requests

Before a pool thread takes a request it reads the queue state (`dq_state`) with `copyin`, with the lock off, and drops
the request if the state no longer matches the request's mask and value.

libdispatch can update the request of the same workloop with a second `NOTE_WL_THREAD_REQUEST` while the thread is
judging the old one. Each request therefore carries a generation, new at every add or update. After taking the lock
again, the thread drops the request only if id and generation are those it judged; otherwise it judges the new version.
Without this the new request is lost, and the workloop (for example the connection queue of an XPC connection) never
gets a thread.

`kern.darwinator.wq_judge_delay_us` (default 0, tests only) widens the window.

## Threads that have no request

A pool thread reaches the entry of the pool (libpthread's `start_wqthread`) only with something behind it: a thread
request, a workloop, events, or the event manager's role. A thread made without one (the spare that looks at the
kqueues) starts parked, in the kernel, as XNU's idle threads do (`workq_add_new_idle_thread`). Its first entry is
without `WQ_FLAG_THREAD_REUSE`.

libdispatch counts the requests of a root queue that have no thread yet (`dgq_pending`), and every plain entry takes
one off with no check (`_dispatch_worker_thread2` of macOS 26.7.2, decompiled with Zword). Until 2027-01 the spare
threads went to the entry at birth, as workers of the default queue. Its count went below zero, later requests were
never made, and a timer source on it waited until something else woke the queue: `CFRunLoopRunInMode` did not come back
at its time-out, in any program, about once in 50 passes after the desktop had been restarted.

## Sync wait and wake

`NOTE_WL_SYNC_WAIT` / `NOTE_WL_SYNC_WAKE` waiters are keyed by (pid, workloop, ident). The ident is a thread port name,
unique only inside a process (the main thread has the same one in every process), so the ident alone is not enough: a
wake that arrives before its wait is stored, and another process could take it and go on as owner of a queue it does not
hold. Entries are removed when the process exits (`darwin_wl_sync_exit`). XNU keeps one knote per waiter in the
workloop of the process.

## ESTALE

`EV_DELETE` of a thread request without `NOTE_WL_IGNORE_ESTALE`, on a queue that has work again, is answered `ESTALE`
with fflags, mask and state filled in. When the change came with `WQOPS_THREAD_WORKLOOP_RETURN`, the same thread is
started again with the error events, as XNU does (libpthread `kern/kern_support.c`, `workq_handle_stack_events`). Only
errors of `EVFILT_WORKLOOP` are given back; errors of other filters are dropped, unlike XNU.

## Tests

`darwinator/tests/c/`:

* `wqreq.c`: updated requests are not lost (run by `tests/run.sh` with `wq_judge_delay_us=300`).
* `wqphantom.c`: a stress of 600 rounds of requests with busy threads: as many entries as requests, for each QoS and
  kind, and the right `WQ_FLAG_THREAD_REUSE`.
* `wqsyncwake.c`: a wake does not cross processes or workloops.
* `wqestale.c`: the ESTALE answer.

The tests run on x86-64; CI only builds them for arm64. That XNU does not wake a workloop for a changed state comes
from reading code, not from observing the Mac.

## Known crashes, not analysed

In a test that killed ControlCenter, NotificationCenter, WindowManager and `lsd` while they started, `lsd` still
crashed in `objc_release` and NotificationCenter in `CFRetain` once. This was with an older `lsd`.
