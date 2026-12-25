# launchd bootstrap domains

Several launchd trees can run on one machine, each with its own bootstrap port, as on a Mac.

A Mac's bootstrap port is a special port of the task (`TASK_BOOTSTRAP_PORT`), inherited through fork, exec and
posix_spawn. launchd serves one port per domain (system, `user/UID`, `gui/UID`, `pid/PID`), and a task changes domain
with `task_set_special_port` (`launchctl bsexec PID cmd`, `launchctl asuser UID cmd`, `_vprocmgr_move_subset_to_user`).

## Kernel (`darwinator/src/mach_ipc.c`)

* The system domain: the first task of uid 0 that sets a bootstrap port of its own while no live launchd is the
  system's. Its port is `boot_global`; a task with no bootstrap port of its own gets a send right to it.
  `sysctl kern.darwinator.bootstrap_system_pid` is its pid (0: none).
* A private domain: any other task that holds the receive right of the bootstrap port it sets, root or not. Its tree is
  the tasks descending from it (also through a parent that is not Mach-O, such as `sh`); they never see the system's
  port. `sysctl kern.darwinator.bootstrap_domains` counts the serving launchds (at most 32).
* libxpc checks on every answer that the bootstrap port leads to pid 1 and uid 0. Messages of a domain's launchd
  therefore say pid 1. A private launchd of an unprivileged user answers as uid 0 only on the send-once reply rights of
  requests that came to it; everything else stays that user.
* A dead private port stays dead; its tree does not fall back to the system's launchd.
* `task_get_special_port` / `task_set_special_port` work on another task's port (same user or root), which `bsexec`
  needs.

## launchd (`d/darwin/launchd`)

* Domains in one launchd: system, `user/<uid>`, `gui/<uid>`, `pid/<pid>`. User and gui have their own port; a pid
  domain has none. A name lives in one domain and is found from that domain and those above it (pid, gui, user,
  system). A request on the system port goes into the domain of its sender's audit session (darwinator has one per
  user, 100000 + uid).
* `bootstrap_look_up_per_user` as Apple's libxpc sends it (from the library of macOS 26.7.2): with a name, routine
  `0xcf` with `{type 2, handle uid, name, flags 0x200}`; without, routine `0xd1` with `{type 1, handle 0, uid}`,
  answer `{port}`. A user may ask only for the own uid (else error 144); root for any.
* `bootstrap_get_root` (`0xd3`, answer `rootport`); `launchctl managername` (`Background` in a user domain, `Aqua` in a
  gui domain, else the domain of the job), `manageruid`, `managerpid` (always 1).
* A look-up of an unknown name answers error 1102 (`BOOTSTRAP_UNKNOWN_SERVICE`). Apple's library hands the `error` of
  the answer to the program unchanged.
* A job without `UserName` runs as the user of its launchd.
* Private launchd options: `-D DIR` own state directory; `-u UID plist...` and `-g UID plist...` load plists in
  `user/UID` and `gui/UID`; `-s plist...` back to the system domain.
* Test tools: `bsexec -p PID cmd` / `-u UID cmd` / `-r cmd`; `domjob` (a job that checks in and writes its uid and
  pid); `lookuptest -m | -u UID [NAME] | -r NAME`.

## Rule for test scripts

A script must kill only the launchd it started (keep its pid in a file). `pkill launchd` kills other trees. The
exception is the scripts `apps/*/pearos/iso-stack*.sh`, which replace the image's launchd on their own test VM.

## Tests

* `darwinator/tests/c/bootdomains.c` (CI, both architectures, no libSystem): a first launchd, a second while the first
  lives, a child of the second and a task below none; each message arrives only at the launchd of its own domain.
  `run.sh` skips it when a launchd already serves the system port.
* `d/darwin/launchd/test/domains.sh [DIR]` (pearOS VM, 25 checks): three launchds at once (one started by `nobody`),
  each starts its own on-demand job which checks in; a name of one tree is not found in another; a grandchild through
  `sh` stays in the tree; `managerpid` 1; `user/UID` services and visibility of system services; a user may not ask
  for uid 0; a name in the own pid domain is found by that process only; the system launchd is unchanged afterwards.

Both pass on an x86-64 VM. arm64 runs only in CI.

Not verified against a Mac: `launchctl print system|user/501|gui/501|pid/N`, the `managername` values and error 144.
