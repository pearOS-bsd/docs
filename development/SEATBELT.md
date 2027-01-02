# Seatbelt (the sandbox)

How profiles are compiled, loaded, evaluated and enforced on pearOS, and where that differs from macOS.  The format is
Apple's: `darwinator` runs the byte code that `libsandbox` of macOS 26.7.2 makes.  (The older plan with a profile format of
our own, [SEATBELT-PLAN.md](SEATBELT-PLAN.md), is replaced by this; its section 1 stays valid.)

## 1. Parts

| part | where | what it does |
|---|---|---|
| compiler | `libsystem` `src/closed/libsandbox/sbpl.c`, `sbpl.scm`, `tinyscheme/` | the profile runs in TinyScheme 1.42, as in Apple's libsandbox; the rules become byte code (section 4) |
| App Sandbox profile | `d` `darwin/secinitd` | the Mac's `application.sb`, compiled from the program's entitlements at libsecinit time |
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

* Base 14.5p5-8 and iso main, test VM built from iso main with the release kernel (2027-01-02), report and enforce:
  desktop up with GPU; all seven profiles of the image compile and apply, with the `libsandbox` of the Mac's shared
  cache and with the one built on FreeBSD; clipboard copy and paste with `pboard` sandboxed; data protection keychain
  (`SecItemAdd`, `SecItemCopyMatching`, `SecItemDelete`, `kSecUseDataProtectionKeychain`) with `secd` sandboxed.  The
  file keychain does **not** work: `securityd` and `authd` abort on first use, also with the sandbox off and on the
  14.5p5-7 kernel.

### App Sandbox (2027-01-02)

`secinitd` calls `sandbox_compile_entitlements` as `-[AppSandboxRequest compileSandboxProfileWithError:]` of
AppSandbox.framework does: `/System/Library/Sandbox/Profiles/application.sb`, the parameters `_HOME`, `_UID`, `_USER`,
`application_bundle`, `application_bundle_id`, `application_container`, `application_container_id`,
`application_darwin_user_dir`/`temp_dir`/`cache_dir`, `ENABLE_PATTERN_VARIABLES=1`.  The profile files are Apple's and come
from the user's Mac (macdeps); without them the program is **not confined**.

Checked on macOS 26.7.2, same sources built next to Apple's libsandbox:

* `libsystem/test/sbpl_app_mac.c`: Apple's and our byte code of `application.sb`, 6 entitlement sets, Mac kernel:
  12042 answers, 0 differ.
* `libsystem/test/sbpl_ops_mac.c`: which operation covers which: 158800 decisions, 0 differ; 663 more involve a filter
  one of the two compilers adds by itself.
* The same byte code on darwinator (`app -d`): differences only for paths that do not exist (the Mac's `sandbox_check`
  denies them, ours evaluates the name).
* Network calls (`listen`, unconnected receive, `sendto`, `connect`, `bind`): as the Mac, except the errno of `listen` on a
  unix socket (39, Mac 22).

Behaviour measured on the Mac's kernel: `system-socket` is not asked for unix, inet and inet6 sockets; `readlink` is
`file-read-metadata`; `accept` and receiving on a connected socket are not asked.

Test VM, enforce mode, Apple's apps copied from the Mac: TextEdit, Calculator, Chess and Stickies start and stay, each in
its container.  Preview needs a private framework the cache disk lacks.  **Wrong denials remain**, so enforce is not the
default:

* preferences: our `cfprefsd` takes containers as the client gives them and never looks up the client's sandbox, and the
  programs still reach `~/Library/Preferences` of the real home (denied: Stickies cannot save its settings).  Apple's
  `cfprefsd` resolves the container and checks `user-preference-read`/`write` itself.  This is the next piece of work.
* `mach-lookup com.apple.touchbarserver.mig` is denied; not compared with a Mac.

Not tested in enforce mode: open and save panels, copy and paste and the keychain from a sandboxed app, Preview.

### Profiles of the image

A daemon that calls `sandbox_init` exits when no file of that name is found, so `iso/data/sandbox` has one of our own for
each: `com.apple.pboard`, `com.apple.securityd`, `com.apple.secd`, `com.apple.securityd_system`, `com.apple.authd`,
`com.apple.security.KeychainStasher`, `com.apple.trustdFileHelper`.  **This differs from macOS**: they are much wider than
Apple's (every read, every Mach look-up).  The Mac's files, when the cache disk has them, are linked over ours.

With a cache disk, `/usr/lib/libsandbox.1.dylib` of the running programs is the one of the Mac's shared cache; the
FreeBSD-built `libsandbox` is the one used without the Mac's files.

## 4. What the compiler takes

The whole language of the profile runs in TinyScheme (`define`, procedures, `let`, `import`, `param`, `entitlement`).  The
prelude `sbpl.scm` is ours, not Apple's.  Filters that never match in the kernel: syscall, fsctl, fcntl, MIG and MAC
numbers, system attributes; `require-entitlement` ignores the value.  A rule with a value that is not understood fails the
compilation, and the program is not confined.

## 5. Modes

`sysctl kern.darwinator.sandbox`: 0 off, **1 report only (default)**: a line `Sandbox: name(pid) would-deny(1) operation what`
in the log and the call goes on; 2 enforce: `EPERM`.  `kern.darwinator.sandbox_denials` counts.  Enforce is not the default
until a full desktop boot with the app suite shows no wrong denial.

## 6. Differences from macOS

* The checks are at the system call boundary, not MAC hooks on locked vnodes: a path can change between the check and the
  call (TOCTOU).
* No platform profile, no named or built in profiles (`no-network` ...: `__mac_syscall("Sandbox", 1)`), no containers from
  the profile.
* App Sandbox: AppSandbox.framework's redirected/redirectable paths, system frameworks, `application_dyld_paths` and the
  system profiles are not added; `secinitd` opens libsandbox with `dlopen`; no cache of compiled profiles in the container.
* `cfprefsd` does not apply the client's sandbox (section 3).
* Not checked: Mach operations other than the look-up in launchd, IOKit, sysctl by number, `sendmsg_x`/`recvmsg_x`,
  `listen` on a unix socket, `freadlink`.
* Extension release does nothing; terminal modifiers other than report/no-report are ignored.
* `sandbox_check` answers "allowed" in report mode.
* Variables of a profile: `HOME`, `TMPDIR` and `ANY_UUID`.
* Only the 200 operation format of macOS 26 is run.
