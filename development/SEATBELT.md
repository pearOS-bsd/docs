# Seatbelt (the sandbox)

How profiles are compiled, loaded, evaluated and enforced on pearOS, and where that differs from macOS.  The format is
Apple's: `darwinator` runs the byte code that `libsandbox` of macOS 26.7.2 makes.  (The older plan with a profile format of
our own, [SEATBELT-PLAN.md](SEATBELT-PLAN.md), is replaced by this; its section 1 stays valid.)

## 1. Parts

| part | where | what it does |
|---|---|---|
| compiler | `libsystem` `src/closed/libsandbox/sbpl.c` | SBPL rules to byte code (a subset, section 4) |
| apply | `libsystem_sandbox`, `__mac_syscall("Sandbox", 0)` | hands the byte code to the kernel |
| evaluator | `darwinator` `src/sb_eval.c` | plain C, no kernel calls: operation, request, byte code to allow or deny |
| enforcement | `darwinator` `src/sandbox.c` | the system calls of a process that has a profile, `sandbox_check`, extensions |
| mach-lookup | `d` `darwin/launchd/launchd.c` | asks `sandbox_check_by_audit_token` before it hands a port out, as launchd does on a Mac |

## 2. The compiled format (read from Sandbox.kext of macOS 26.7.2, checked on its kernel)

* Header, 16 bytes: `u16` type (0: one profile), `u16` number of nodes, `u8` number of operations (200), `u8` number of
  variables, 6 zero bytes, `u16` number of regular expressions, `u16` 0.
* `u16 regex[]` (pool offsets / 8), `u16 var[]` (pool offsets of the names), `u16 op[200]` (start node of each operation),
  padding to 8.
* Nodes, 8 bytes.  Filter: `{u8 0, u8 filter (0x80: argument is a regex index), u16 argument, u16 match, u16 unmatch}`.
  Decision: `{u8 1, u24 flags}` (bit 0 deny, 0x4 report, 0x8 no-report).  **A node's successors come after it**: the kernel
  answers wrong for a graph in the other order (found by the compiler test).
* Pool, entries on 8 byte boundaries: `{u16 length, bytes}`; network entries are 4 bytes.
* Path patterns are lower case (the volume is case insensitive); names are not.
* Patterns are a small backtracking machine (`_sb_fsa_evaluate`); the opcodes are listed in `sb_eval.c`.  Apple's compiler
  turns most regular expressions into this machine and keeps AppleMatch byte code (`{u32 3, u16 length, code}`) for the
  others; our compiler always emits the latter.

## 3. How it was checked

* `darwinator/tests/sandbox/sbdiff.c` (macOS CI): Apple compiles profiles, a child enters each, the Mac's kernel and our
  evaluator are asked the same questions: 2204 answers, 0 differ.
* `libsystem/test/sbpl_mac.c` (macOS CI): the same profile through Apple's compiler and ours, both entered on the Mac's
  kernel: 2898 answers, 0 differ.
* `darwinator/tests/c/sbxgate.c` (FreeBSD): a sandboxed Mach-O program tries the calls, in report and enforce mode.
* Test VM with a `PEAROS` kernel, enforce mode (2027-01-02): the desktop comes up and stays, TextEdit, Calculator, Notes,
  Calendar, System Settings, Terminal, Activity Monitor and Reminders start, no denial, no crash.  Of the running programs
  practically only `pboard` and `securityd` have a profile that restricts, so this says little about enforcing by default.

## 4. What the compiler takes

`version`, `allow`/`deny` (with `default`, operation names, `with no-report`/`report`), `define`, `if`, `when`, `unless`,
`begin`, `param`, `string-append`, `require-all`/`any`/`not`, the path, Mach name, POSIX IPC name, sysctl, preference domain,
XPC service, signing identifier, extension, entitlement, vnode type, target, socket and `local`/`remote` filters.

Not taken: `import`, procedures (`define (f)`, `let`, `lambda`, `for-each`), `home-subpath` and friends, every other filter.
A profile with any of these (Apple's own `.sb` files) becomes an opaque blob: **the process is not restricted**.

## 5. Modes

`sysctl kern.darwinator.sandbox`: 0 off, **1 report only (default)**: a line `Sandbox: name(pid) would-deny(1) operation what`
in the log and the call goes on; 2 enforce: `EPERM`.  `kern.darwinator.sandbox_denials` counts.  Enforce is not the default
until a full desktop boot with the app suite shows no wrong denial.

## 6. Differences from macOS

* The checks are at the system call boundary, not MAC hooks on locked vnodes: a path can change between the check and the
  call (TOCTOU).
* No platform profile, no named or built in profiles (`no-network` ...: `__mac_syscall("Sandbox", 1)`), no containers from
  the profile, no App Sandbox profile (entitlements give a profile that allows all).
* Not checked: `listen`, `accept`, `sendmsg`, calls on open descriptors, Mach operations other than the look-up in launchd,
  IOKit, preferences, sysctl by number.
* Extension release does nothing; terminal modifiers other than report/no-report are ignored.
* `sandbox_check` answers "allowed" in report mode.
* Variables of a profile: `HOME` and `TMPDIR` of the process environment only.
* Only the 200 operation format of macOS 26 is run.
