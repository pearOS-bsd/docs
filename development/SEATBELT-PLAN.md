# Seatbelt (App Sandbox): plan for the profile engine

**Replaced by [SEATBELT.md](SEATBELT.md)** (2027-01-02): the engine runs Apple's compiled format.  This page stays for the evidence in section 1.

No code of the engine exists yet. It is required before the project is finished (decided 2026-12-29); it comes after the 18 cache-disk points.  This page is the plan and the evidence behind it; `SECINITD.md` has what already runs (the wire of secinitd, the containers, the extension tokens).  Today `__mac_syscall("Sandbox", 0)` accepts any profile, remembers that the process has one (`darwinator` `src/macpolicy.c`, `libsandbox` in `libsystem`, [USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md)) and nothing is enforced.

## 1. What the Mac does (measured / read)

* **Two halves.**  Userland `libsandbox.1.dylib` (564 KB in the cache) holds a TinyScheme interpreter (`scheme.c`), a prelude written in Scheme (`(define (syscall-group-write) SYS_pwrite ...)`, `sysctl-write`, `%extends-builtin`, `%notify-file-open` ...) and the compiler (`compile.c`): profile source (SBPL, a Scheme dialect) to bytecode.  The kernel half, `Sandbox.kext` (a TrustedBSD MAC policy named "Sandbox"), evaluates the bytecode at every hook.  `libsystem_sandbox` (in libSystem) only calls `__mac_syscall("Sandbox", call, args)`: 0 apply profile, 2 check, 5 issue extension, 6 consume, and so on.
* **Bytecode.**  `SandboxProfileData` of TextEdit is 23 643 bytes, of an empty probe 22 451 bytes (so the base profile alone is about 22 KB), header `0000 1101 c801 0000 0000 0000 0600 0000 ...` (the second word differs by profile: 0x0801, 0x1101, 0x3801).  The format is private; pearOS only needs a format that its own compiler and kernel agree on, because the Apple libsandbox is not in the product (the Mac's libsandbox is a cache-disk file).
* **Source.**  `/System/Library/Sandbox/Profiles` has 512 `.sb` files (about 138 KB for the five that an app profile imports: `application.sb` 44 KB, `appsandbox-common.sb` 32 KB, `system.sb` 12 KB, `frameworks.sb` 45 KB, `contacts.sb` 5 KB).  They are Apple files: they are read for analysis, never copied into a repository.  secinitd's request to AppSandbox lists the snippets it used with their modification dates (`SystemProfiles` in the container metadata): application, frameworks, system, appsandbox-common, contacts for TextEdit.
* **What a profile contains** (counted over the profiles): about 243 operations (`file-read*`, `file-write*`, `mach-lookup`, `iokit-open-user-client`, `sysctl-read`, `user-preference-read`, `network-outbound`, `process-exec`, `ipc-posix-shm-read*`, `authorization-right-obtain` ...), filters `global-name` (7 843 uses), `subpath` (3 016), `param` (2 448), `literal` (2 400), `preference-domain` (2 189), `home-subpath` (1 600), `regex` (1 387), `extension-class` (565), `home-literal`, `require-all/any/not`, `extension`, `prefix`, `iokit-registry-entry-class`, `right-name`, `sysctl-name`, `vnode-type`, `xpc-service-name`, `mac-policy-name`, `process-attribute`, `entitlement-value`; Scheme control flow (`if`, `when`, `let`, `define`, `import`, `entitlement`, `param`) evaluated at compile time with the parameters secinitd passes (`_HOME`, `_UID`, `application_bundle_id`, `application_container`, `application_dyld_paths`, ...).  `(deny default file-link)` as the base, then allow rules, `(with report)`, `(with telemetry)`, `(with no-log)` modifiers.
* **What the kernel needs to offer a compiled profile:** the per-process (credential label) profile pointer, inheritance across fork and exec, the extension table (issue/consume/release; done for tokens), path canonicalization for `subpath`/`literal`/`regex` (the volume is case insensitive), entitlement lookup for `(entitlement ...)` at compile time, `sandbox_check` answers for the same operations, the logging of denials (`sandbox: deny(1) file-read-data /path` in the log), and the mach-lookup and iokit hooks.

## 2. Where enforcement can sit on pearOS

darwinator runs Mach-O processes by translating their Darwin syscalls and Mach traps; FreeBSD's own MAC framework does not see Darwin semantics (operation names, extension classes, `global-name`).  So the enforcement points are ours:

| operation family | hook |
|---|---|
| file-* (open, stat, unlink, rename, link, chdir ...) | the Darwin syscall wrappers in `darwinator/src/syscalls*.c` (every path syscall already goes through translation functions) |
| mach-lookup, mach-register, mach-task-name | `mach_ipc.c` bootstrap look-up path (launchd gets the name; the check happens before the port is handed out) |
| iokit-open*, sysctl-*, ipc-posix-shm*, signal, process-fork/exec, network-* | the respective syscalls / traps |
| user-preference-read, authorization-right-obtain, distributed-notification-post | not kernel on the Mac either: the `cfprefsd`/`authd`/`distnoted` daemons ask `sandbox_check_by_audit_token` (libsystem), which is op 2: the engine answers |

The FreeBSD side (native processes) is out of scope.

## 3. Components, in order

1. **Evaluation oracle (no engine yet).**  A differential test harness on the Mac VM: a sandboxed probe (signed with entitlements) asks `sandbox_check(pid, "file-read-data", SANDBOX_FILTER_PATH, path)` for thousands of (operation, filter value) pairs derived from the public lists below and records the answers; the same harness runs against our engine.  Output: a corpus (our own data, facts about behaviour), usable as a regression test.  Needs: only `sandbox_check` (public API).
2. **Profile sources of our own.**  Written from observed behaviour and public documentation, not from Apple's `.sb`: (a) the *App Sandbox entitlement list* (public developer documentation: `files.user-selected.*`, `files.downloads.*`, `network.client/server`, `device.*`, `personal-information.*`, `application-groups`, `temporary-exception.*`, `print`, `scripting-targets` ...) gives the semantics of each entitlement; (b) the oracle of step 1 gives the exact allow/deny set per entitlement combination for the paths, Mach services, IOKit classes, sysctls and preference domains that real programs touch (found by running TextEdit, Calculator, QuickLookUIService, Safari-like helpers under `log stream --predicate 'subsystem == "com.apple.sandbox"'` and by the denial log); (c) the rules are written as data in our own syntax; a rule that matches Apple's allow set for the corpus is accepted.  Only facts (which names are allowed) are carried over, never the text or structure of Apple's files.  Mach service names and paths are API facts.
3. **Profile language and compiler.**  Our own, small: a rule list (operation set, action, filter tree with the filters listed in section 1, `param` substitution, `entitlement` conditionals) in a format of our choosing; the compiler lives in userland in `d` (or a library) and is what secinitd calls instead of `profile_blob`.  SBPL compatibility for third-party profiles (`sandbox_init` with a custom string, `sandbox-exec -f`) is a later, separate item: it needs a TinyScheme-compatible reader (TinyScheme is BSD-licensed and could be vendored into `upstream/` with PROVENANCE; the prelude would be our own).
4. **Kernel engine in darwinator.**  `__mac_syscall("Sandbox", 0)` parses our bytecode into a per-process structure; hooks of section 2; `sandbox_check` (op 2) answers from it; the denial log line.  Default posture first `report-only` (log would-deny, allow), then enforce per entitlement, so that the Finder, QuickLookUIService, TextEdit keep running while the rules are completed.
5. **Differential acceptance:** the corpus of step 1 passes both ways, then the real applications (TextEdit, Calculator, QuickLookUIService, Dock, Finder helpers) run enforced for a full end-to-end scenario (the e2e of the Finder).

## 4. Effort and risks

* Step 1 and the oracle: days.  Step 2 is the long one (the Mac's base profile is 22 KB of bytecode: hundreds of rules for dyld, frameworks, Mach services, fonts, ICU, sysctls); it is mostly measurement, and every missing rule shows up as a crashed or silent application, so report-only mode is mandatory.  Step 3: days to weeks.  Step 4: weeks.
* Risk: an enforcing engine that is wrong breaks the desktop; only turn it on per profile and keep `kern.darwinator.sandbox` (0 off, 1 report, 2 enforce) as the switch.
* Licence: Apple's `.sb` files and the bytecode are Apple's; the plan never copies them.  TinyScheme (BSD) is allowed in `upstream/`.  Public documentation and observed behaviour are the sources.

## 5. Open questions

1. Start with steps 1 and 4 in report-only mode, or leave the sandbox unenforced for now?
2. Is SBPL compatibility for third-party `sandbox_init` strings wanted, or only the application sandbox and the system daemons' profiles?
