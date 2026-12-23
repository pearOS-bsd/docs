# launchd bootstrap domains

Status 2026-12-23 (branches `feat/bootstrap-domains` in darwinator, d, tests, research, Security, SwiftUI, docs, pearos-skill; not merged until CI is green).

## Why

darwinator used to have ONE global bootstrap launchd (`launchd_pid` in `src/mach_ipc.c`): the last task that set a bootstrap port won.  A second launchd (an agent testing its own job tree on the shared lab VM) took the check-ins and look-ups of every client of the first one: Security.framework answered -25291, xpc "Connection invalid", and the stack scripts that ran `pkill launchd` killed the launchd of other agents.  Agents could not test in parallel.

A Mac has no such limit.  The bootstrap port is a special port of the task (`TASK_BOOTSTRAP_PORT`), inherited from the parent by fork, exec and posix_spawn; launchd serves one port per domain (system, user/UID, gui/UID, pid/PID) and a task changes its domain with `task_set_special_port` (`launchctl bsexec PID cmd`, `launchctl asuser UID cmd`, `_vprocmgr_move_subset_to_user`).

## Kernel (darwinator, `src/mach_ipc.c`)

* **The system domain**: the first task of uid 0 that sets a bootstrap port of its own while no live launchd is the system's.  Its port is `boot_global`: a task that has no bootstrap port of its own (it did not descend from any launchd) gets a send right to it.  `sysctl kern.darwinator.bootstrap_system_pid` is its pid (0: none).
* **A private domain**: any other task that serves its own bootstrap port (it holds the receive right of what it sets), started by anybody (root or not).  Its tree is the tasks that descend from it: they inherit its port (fork, exec, posix_spawn, also through a parent that is not a Mach-O file, such as `sh`) and never see the system's.  `sysctl kern.darwinator.bootstrap_domains` counts the launchds that serve a port (the system's and the private ones; at most 32).
* **"process 1"**: libxpc checks on every answer that the bootstrap port leads to PID 1 and uid 0 ("bootstrap port must lead to PID 1").  The messages of a domain's launchd therefore say pid 1; a private launchd that runs as an unprivileged user answers as uid 0 (only the send-once reply rights of requests that came to it, so it can speak to nobody that did not speak to it first; every other message and call of that task stays that user).
* A private domain's port that dies stays dead: a task of that tree does not fall back to the system's launchd.
* `task_get_special_port` / `task_set_special_port` work on another task's port (the task port from `task_for_pid`, for the same user or root): that is what `bsexec` needs.
* Nothing else changed for a machine with one launchd: the image's launchd is the system domain as before.

## launchd (d, `darwin/launchd`)

* Domains inside one launchd: system, `user/<uid>`, `gui/<uid>`, `pid/<pid>`, each with its own port (user and gui; a pid domain has none).  A name lives in one domain and is found from that domain and the ones above it (pid, gui, user, system), so a daemon of the system is seen by everybody and an agent of a user only by that user's processes.  A request that comes on the system port is put in the domain of its sender (the audit session of the sender: darwinator has one per user, 100000 + uid).
* `bootstrap_look_up_per_user` as Apple's libxpc sends it (decompiled with rea from the library of macOS 26.7.2: `_bootstrap_look_up_per_user`): with a name, routine `0xcf` with `{type 2, handle uid, name, flags 0x200}`; with no name, routine `0xd1` with `{type 1, handle 0, uid}` and the answer `{port}`.  A user may ask only for the own uid (else the error 144); root for any.  `bootstrap_get_root` (`0xd3`, answer `rootport`), `launchctl managername` (`Background` in a user domain, `Aqua` in a gui domain, else the domain of the job), `manageruid`, `managerpid` (always 1).
* A look-up of a name that does not exist answers the error 1102 (`BOOTSTRAP_UNKNOWN_SERVICE`).  Measured on the Apple library of the dyld cache: it hands the `error` of the answer to the program unchanged (2, 3, 78, 113 and 1102 came back as 2, 3, 78, 113 and 1102); before, the look-up of an unknown name was a success with no port.
* A job without `UserName` runs as the user of its launchd (root for the system's, the user for a private launchd of that user).
* Options for a private launchd: `-D DIR` own state directory (the system's one is not touched), `-u UID plist...` / `-g UID plist...` load the plists in `user/UID` / `gui/UID`, `-s plist...` back in the system domain.
* Test tools: `bsexec -p PID cmd` / `-u UID cmd` / `-r cmd` (what `launchctl bsexec` / `asuser` do), `domjob` (a job that checks in and writes its uid and pid), `lookuptest -m | -u UID [NAME] | -r NAME` (managername / uid / pid, per-user look-up, a name in the own pid domain).

## Stack scripts

Scripts that ran `pkill -9 launchd` / `pkill -x launchd` or killed `/launchd( |$)` by pattern kill only the launchd they started (a pid file in `/tmp`, written next to the start): `d/session/stack-dock*.sh`, `d/darwin/mdnsresponder/test/labtest.sh`, `d/darwin/launchd/test/{many-jobs,multi-instance}.sh`, `tests/webkit/stack.sh`, `research/tools/{opendirectory,dock-services,dock-services-2}/labtest.sh`, `Security/tests/e2e/vm.sh`, `SwiftUI/tools/pearos-stack.sh`.  The scripts of `apps/*/pearos/iso-stack*.sh` run on the ISO test VM (their own VM, where the image's launchd is the one to replace) and are unchanged.

## Tests

* `darwinator/tests/c/bootdomains.c` (CI, both architectures, no libSystem): a first launchd, a second one while the first lives, a child of the second, and a task below none: each message arrives at the launchd of its own domain and at no other.  `run.sh` skips it when a launchd already serves the system's port.
* `d/darwin/launchd/test/domains.sh [DIR]` (a pearOS VM with the new darwinator; 25 checks): three launchds at the same time (one started by `nobody`), each starts its own on-demand job and the job checks in with that launchd; a name of one tree is not found in another (1102); a child of a child (through `sh`) stays in the tree; `managerpid` 1; `user/UID` with its own services, system services visible from it, a user may not ask for uid 0; a name registered in the own pid domain is found by that process only; the launchds the test started are gone and the system's one is still the same.  Nothing is killed but the processes the script started.

## Verified

* Private VM (FreeBSD 14.5 x86-64, 16 GB host, own darwinator build from the branch): `domains.sh` ALL PASSED; `bootdomains` 5 of 5 ok.
* Apple side: the wire format of `bootstrap_look_up_per_user` and the pass-through of the error code are from Apple's own library (rea decompile + a run of the Apple library against our launchd).

## Not verified

* The real Mac VM was not available in this run: `launchctl print system|user/501|gui/501|pid/N`, `managername` (`Background` / `Aqua` / `System`) and the answer 144 for a user that asks for uid 0 come from the first part of the work (notes of the earlier run, the output files were lost with its session).  Run `mac1.sh` of the work folder again against a Mac VM to record them.
* The lab VM (shared; its darwinator is the old build): the proof with two launchds there waits for a quiet window (`pgrep` showed another agent's launchd).
* arm64 runs only in CI (no arm64 VM).
