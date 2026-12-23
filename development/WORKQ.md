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
