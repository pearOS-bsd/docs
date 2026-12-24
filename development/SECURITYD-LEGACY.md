# Legacy securityd (com.apple.SecurityServer, file keychains)

Branches: `Security` `feat/securityd-legacy`, `darwinator` `feat/sandbox-sentinel`.  Date of the work: 2026-12-23.  Apple's own source, built on FreeBSD, runs under darwinator and serves Apple's real `Security.framework` (from the Mac's shared cache): the same test program gives the same lines as on macOS 26.7.2.

## What it is, from the evidence
* `/System/Library/LaunchDaemons/com.apple.securityd.plist` (Mac VM): one Mach service, `com.apple.SecurityServer`, `ResetAtClose`, `ProgramArguments: /usr/sbin/securityd -i`, `RunAtLoad`, environment `__CFPREFERENCES_AVOID_DAEMON=1`, `SECURITY_CSP_PAGE_ISOLATE_ALLOCATIONS=1`.  The data protection keychain (`SecItem*`, `com.apple.securityd.xpc`) is another daemon (secd); this one speaks the MIG protocol `ucsp` (`OSX/libsecurityd/mig/ucsp.defs`) with the file keychains.
* `dyld_info -imports` of the Mac's `/usr/sbin/securityd` (x86_64 slice, 505 imports): only **81 symbols come from Security.framework**: `CSSM_*` (module load, contexts, encrypt, sign, derive, wrap, ACL calls, `CSSM_DL_Data*`), `MDS_*`, `SecCode*`, `SecRequirement*`, `checkpw`, `cssmErrorString`, the CSP/DL GUIDs.  Everything else (the `Security::` C++ classes: utilities, cdsa_utilities, cdsa_client, libsecurityd, the ACL subjects) is **linked into securityd itself**; the RTTI names in the binary show it.  So securityd is built from source and binds to the framework of the cache for the rest.
* The same binary has no `PCSCMonitor`, `TokenDaemon`, `TokenCache` or `Reader` class, only `TokenDatabase`, `TokenKey`, `TokenAcl`: smart card (tokend) support is compiled out on macOS 26.
* `/System/Library/FeatureFlags/Domain/Security.plist`: `ProtectLoginKeychainWithDP` is `FeatureComplete` (on).

## The source and the build
* `upstream/apple-Security` gained `securityd/`, `cssm/`, `OSX/libsecurityd` and all `OSX/libsecurity_*` of tag `Security-61901.120.67` (the Mac has 61901.160.44; no newer tag is published).  `upstream/openbsm` (two headers).
* `securityd/build.sh` (clang++ for `x86_64-apple-macosx14.0`, libc++ headers, `ld64.lld`, flat namespace as trustd): compiles `securityd/src/*.cpp` (all but `pcscmonitor.cpp`, which does not match its own header in Apple's tree), the four static libraries, `OSX/utilities/*.c`, the MIG output of `ucsp.defs`, `ucsp_old.defs`, `self.defs` and `libsecurity_utilities/lib/mach_notify.defs`; links `securityd` (about 0.4 MB).  `SOURCES=` compiles single files.  `tests/symcheck-sd.c` shows that every undefined symbol (459) exists in the libraries of the system (0 missing after the stand-ins below).
* Header gaps filled in `securityd/compat/` (ours): `prelude++.h` (the C++ form of `CF_ENUM`/`CF_OPTIONS`, `extern "C"` around the C-only SDK headers, audit token calls, XPC SPI), `bsm/audit_session.h`, `CommonCrypto/CommonDigestSPI.h` and `CommonHMAC.h`, `PCSC/winscard.h`, `security_tokend_client/tdclient.h`, `SecurityTokend/SecTokend.h`.  The public Mach headers `mach_port`, `mach_vm`, `task`, `thread_act`, `vm_map` are made again with `LIBSYSCALL_INTERFACE` (the SDK tree has the `_kernelrpc_` flavour).

## Blockers found, and what was done (nothing is hidden)
| blocker | cause | answer |
|---|---|---|
| tokend client | `libsecurity_tokend_client` and `SecurityTokend/SecTokend.h` are not in the open source | `tdclient.h` declares the calls securityd/src makes; they answer "function not available" (`src/securityd/tdclient.cpp`).  macOS 26 has no tokend either (no class above in the binary) |
| keybag | `keybag_helpers.c` calls applekeystored / AppleFDEKeyStore | `src/securityd/keybag.c`: every `kb_*` call answers failure.  Used for the login keychain with data protection and for stashing; a keychain with its own password does not use it |
| `_SecProtectLoginKeychainWithDP` | defined in the closed part of the framework | `src/securityd/features.cpp`: (replaced 2026-12-23: now the feature flag, true as on the Mac, see "Complete securityd") |
| keychain stasher agent | NSXPC user agent | `stashKeyWithStashAgent`/`loadKeyFromStashAgent` answer -36 (errSecIO), what Apple's code returns when the agent cannot be reached |
| CoreAnalytics | `SecCoreAnalyticsSendLegacyKeychainUIEvent` | report dropped |
| power management | `IORegisterForSystemPower` fails (no IOPMrootDomain in IOKit/darwinator) and Apple's `IOPowerWatcher` throws, so `Server` could not be made | `src/securityd/powerwatch.cpp` (copy, "Modified for pearOS"): the watcher stays inert, listening on a port nobody sends to.  No sleep event will arrive (the lock-on-sleep feature is idle).  The right fix is a power service in IOKit |
| `_amkrtemp` | libsystem_sandbox reads sysctl `security.mac.sandbox.sentinel`; darwinator had none, so no temporary file could be named and `SecKeychainCreate` failed with -25294 | darwinator `feat/sandbox-sentinel`: the sysctl, `.sb-` and 8 hex digits made at load.  Evidence: `lldb` disassembly of `_amkrtemp` on the Mac (`sysctlbyname("security.mac.sandbox.sentinel")`, then `"%s%s-XXXXXX"` and `mktemp`); value on the Mac `.sb-1892896f` |
| `/private/var/db` | `MDS` and the shared memory notification hub use `/private/var/db/mds/` | the lab VM has no `/private/var/db`: a link to `/var/db` made by hand.  The ISO layout has to provide it (macOS: `/var -> private/var`) |
| MDS data | `mdsDirectory.db`, `mdsObject.db`, `*.mdsinfo` are resources of Security.framework | copied from the Mac to `/System/Library/Frameworks/Security.framework/Resources` of the VM (development only, not in a repository) |
| sandbox | `sandbox_init_with_parameters` | the stub of `compat/sandbox.h` (trustd's) answers success: securityd runs without a sandbox profile |
| audit | `au_sdev_open` (audit session device) fails: "could not open audit device: 2, retrying" | no effect on the keychain calls; sessions are one per user as darwinator's `getaudit_addr` |

## Result on the pearOS VM (darwinator, the Mac's shared cache)
`tests/kclegacy.c` (Apple's `SecKeychain*` API) against `securityd`, launched as the job `com.apple.securityd` in a private launchd (`tests/securityd-run.sh`).  The output is **identical, line by line, to the same program on the Mac VM** (macOS 26.7.2, its own securityd):

    SecKeychainCreate: 0 / status unlocked / SecKeychainAddGenericPassword: 0 / SecKeychainFindGenericPassword: 0, value: secret (6 bytes)
    SecKeychainLock: 0 / status locked / SecKeychainUnlock(wrong password): -25293 / SecKeychainUnlock: 0 / Find after unlock: 0 / SecKeychainDelete: 0 / file left: no

Both directions with the files:
* a keychain made by the **Mac** (`mac-made.keychain`, 21776 bytes) is opened by **our securityd**: `SecKeychainOpen 0`, `SecKeychainUnlock 0` (the password is verified against the file), the item is found and its account attribute reads `tester`.
* a keychain made by **our securityd** (21788 bytes) is opened by the **Mac's securityd**: `SecKeychainOpen 0`, `SecKeychainUnlock 0`.

The secret of an item made by another program is refused on both: the item's ACL names the program that made it (a different path and hash), so securityd asks the SecurityAgent for a prompt (Mac over ssh: -25308; ours: "user did not approve", no SecurityAgent) .

## Not verified / open
* (done 2026-12-24) reading the secret of an item through the ACL prompt, see the end of this file.
* Concurrency, the notification hub (`SharedMemoryServer`) beyond the calls above, `SecKeychainSetSearchList`/default keychain, the login keychain, CMS/identities, `SecKeychainCopy*` of the system keychain, code-signing ACL subjects with real signed programs.
* The data protection keychain (`SecItem*`) is secd's job, not this daemon's.
* Started at boot by launchd, as the Mac's job: `launchd/com.apple.securityd.plist`, installed by `install.sh`, built by iso's `build.sh` (SECURITYD.md, section "In the image", 2026-12-23); no ISO built (rule: one ISO at the end).
* CI (`.github/workflows/securityd.yml`, green since 2026-12-23, failures fail the run): the build works on a fresh tree. `securityd/fetch-sources.sh` uses dyld's `tools/sdk/libcxx-headers.sh` (LLVM 21.1.8 libc++ headers and `__config_site`) and `securityd/build.sh` adds dyld's `tools/sdk/extend-sdk.sh` headers to its own copy of the SDK tree. Running securityd is still tested on the VM only.
* The `TDPROTOVERSION` value (3) is a guess and only goes to a tokend child process that cannot exist here.
* The darwinator change needs a reload of the module (done once on the lab VM); the branch is not merged.

## Complete securityd (2026-12-23, branches `Security` `feat/securityd-full`, `IOKit` `feat/power-rootdomain`, docs `docs/securityd-full`)

What the task asked for, one item at a time.  "Both ways" = Apple's program against our daemon and our program against Apple's, or the same program on the Mac VM (macOS 26.7.2) and on pearOS.

### Status list

| item | state |
|---|---|
| tokend client / token daemons | **done, same as the Mac** (by design: nothing to run).  `main.cpp` enters the sandbox profile `com.apple.securityd` with the parameter `LEGACY_TOKENS_ENABLED=NO`; the profile (`securityd/etc/com.apple.securityd.sb`) allows `process-exec` of `/Library/Security/tokend` only when it is `YES`, so macOS 26's securityd cannot start a tokend at all; the string `LEGACY_TOKENS_ENABLED` is in the Mac's binary, its link list has no CryptoTokenKit, `/Library/Security` has no `tokend` folder (only SecurityAgentPlugins and Trust Settings), no `TokenCache`/`TokenDaemon`/`Reader`/`PCSCMonitor` class.  Smart cards on macOS 26 go through CryptoTokenKit (`ctkd`, `/private/var/db/ctkd`) in the client side and secd, not through securityd.  Ours: no tokend folder, no exec; `src/securityd/tdclient.cpp` answers "function not available" for the calls that cannot be reached (the guessed `TDPROTOVERSION` goes nowhere).  Not compared: `openToken` for an unknown subservice id |
| keybag (`kb_*`) | **done** (superseded 2026-12-23: now over libaks and the AppleKeyStore kernel service, Apple's bag format; host test `tests/keybag-test.sh` uses `src/secd/aks.c`). Earlier version: not Apple's file format.  `src/securityd/keybag.c`: create / load / save / unload / unlock / lock / change_secret / is_locked / reset and the one-time stash, PBKDF2-HMAC-SHA256 (20000) + AES-256-GCM, the KB_* codes of `keybag_helpers.h`, `kb_wrap_key` / `kb_unwrap_key` answer `KB_Unsupported` like Apple's file (Apple: "applekeystored wont support wrap/unwrap").  Files `/private/var/db/keybags/user-UID.kb` and `stash-UID.kb` (root 0600, in the folder where the Mac keeps `persona.kb`).  Host unit test `tests/keybag-test.sh`: 35 checks pass (CI runs it).  On the lab VM the login keychain path creates the bag.  Differences that cannot be removed: Apple's bag is wrapped by the hardware UID key; the unlocked state is in securityd, not in a kernel key store, so secd cannot see it (a shared key store service = the AppleKeyStore / applekeystored role is still to be made, with the secd key store `src/secd/aks.c`; contract in `src/securityd/keybag.c` header); uid: darwinator's `getaudit_addr` answers `ai_auid` -1, so the bag of the lab VM is `user-4294967295.kb` (the Mac has the uid) |
| keychain stasher | **agent written from the decompiled one, built, NOT run end to end**.  `src/stasher/KeychainStasher.m`: Mach service `com.apple.security.KeychainStasher`, refuses root, entitlement `com.apple.private.securityd.stash-agent-client`, key = item of the data protection keychain (class key, label `loginstash`, group `com.apple.security.KeychainStasher`, WhenUnlockedThisDeviceOnly, sysbound), add / update on duplicate, load then delete, the error texts and the status codes (rea / Ghidra of `/usr/libexec/KeychainStasher`: addresses in the file header).  Apple's `keychainstasherinterface.m` is compiled into securityd (`build-stasher.sh`, `stasher-iface.o`), the weak stand-ins of `support.c` only remain for a build without it.  Job `launchd/com.apple.security.KeychainStasher.plist` (the Mac's keys), installed for the console user.  Left out: the LocalKeychainAnalytics events and the sandbox profile.  Run needs: secd of the same user, the entitlements seen by the process (`kern.darwinator.entitlements=1`) and an agent signed with the Mac's entitlements (`com.apple.private.keychain.sysbound`, keychain access group) |
| `_SecProtectLoginKeychainWithDP` | **done, true as on the Mac**: the Mac's `/System/Library/FeatureFlags/Domain/Security.plist` has `ProtectLoginKeychainWithDP` = FeatureComplete and `/var/db/SystemKeys/<hex salt>` exists there for each login keychain (233 bytes, mode 0666, folder 0700, a plist `<data>` of 32 bytes: `derivedentropy.cpp`).  `features.cpp` now reads the flag (`_os_feature_enabled_impl`), so client and daemon agree.  Verified on the lab VM: the same file in the same format is made.  **Difference found**: the Mac's securityd is build 61901.160.44, newer than the published tag we compile (120.67): its `validatePassphraseAgainstKeybag` is active (`validating passphrase against keybag returned 1 ... password failed to validate to keybag`), the tag's returns true.  So a keychain named `login.keychain*` unlocks on the Mac only with the password of the user's keybag; ours (tag) does not enforce it.  Also open: `SecKeychainUnlock` with the right password of a login-named keychain ends with -67671 on the lab VM (the closed `_SecAssociateIndirectUnlockKey` needs secd, which was not running in that test) |
| power watcher | **proposal written, not implementable here**: `IOKit` branch `feat/power-rootdomain`, `POWER.md` (the call `IORegisterForSystemPower`, the Mac's registry entries, what `darwinator` must add: IOPower plane nodes, `RootDomainUserClient` selectors 3 and 4, interest notifications fed by FreeBSD suspend / resume).  Our `powerwatch.cpp` stays inert until then |
| SecurityAgent prompt / ACL flow | **decision path identical up to the agent, one defect left**.  Cause of the old abort: our run scripts started securityd with `-d`, which gives its root session graphic access and a terminal, so the SecurityAgent is tried.  The image's job is `-i` only: the session has no graphic access and `SecurityAgentXPCConnection::activate` throws `CSSM_ERRCODE_NO_USER_INTERACTION` (224), the Mac's -25308 over ssh (same unsigned-client ACL path: `displaying keychain prompt ... activate ... user did not approve`).  The scenario `kcfull acl` (a second program reads an item that names the first) on ours: the copy case is identical to the Mac (`read acl: 0`); the other-program case reaches the same `ObjectAcl REJECTS`, but the client process dies with `MACH_SEND_INVALID_DEST` (0x10000003, an uncaught `MachPlusPlus::Error`) instead of getting -25308: an IPC error on the error-reply path (securityd logs `received error: 268451843` after the request).  Not solved |
| login keychain creation, default / search list | the logic is in the client library of the cache (Apple's); `kcfull domains` prints the default, login, system and common domain lists.  Mac: user domain -> `login.keychain-db`, system and common -> `System.keychain`.  Ours: see "Scenarios" below.  The creation at first login (`SecKeychainLogin` by loginwindow) is the job of the login component of pearOS, not run here |
| concurrency | `kcfull concurrent`: 8 processes add 5 items each to one keychain, read back: Mac 40 of 40 (see below for ours) |
| signed-app ACL subjects (SecCode) | **blocked by darwinator**: `csops` answers a process as unsigned (`CS_OPS_STATUS` 0, `CS_OPS_CDHASH` EBADEXEC, `CS_OPS_BLOB` ENOENT), so securityd's `CS verify failed OSStatus=-67063` (errSecCSGuestInvalid) for every signed client; the code requirement of an ACL cannot match.  What SecCode asks (libsecurity_codesigning `cskernel.cpp`, `piddiskrep.cpp`): `CS_OPS_STATUS` with `CS_VALID`, `CS_OPS_CDHASH` (the first 20 bytes of the CodeDirectory hash), `CS_OPS_BLOB` (the signature of the running image), `CS_OPS_PIDOFFSET`.  The unsigned-client path (legacy hash of the file) works and equals the Mac (see the acl scenario).  Needs a darwinator change that reads the signature of the executable (the code that reads blobs, `darwin_cs_entitlements`, exists) and checks its page hashes; not made here: the module cannot be reloaded from this work |
| system keychain | **done for the file keychain** (2026-12-24): see "The system keychain" below |
| stubs | listed below |
| packaging | `/private/var/db` comes from iso's layout (`manifest/layout.txt`, a plain folder); `install.sh` makes `mds` (1777), `keybags` (755) and `SystemKeys` (700).  **`/private/var/db/mds/system` is not needed and the Mac has none**: `MDSSession.cpp` uses the prebuilt `mdsDirectory.db` / `mdsObject.db` of `Security.framework/Resources` (`g_mds_use_static_databases`), the Mac's `/private/var/db/mds` holds only `messages`.  The MDS data and `*.mdsinfo` come from the Mac through macdeps `framework-resources.sh` (already there).  `install-check.sh` now checks this.  On the lab VM `/var` and `/private/var` are different folders (the Mac and the image have `/var -> private/var`), so `/var/db/SystemKeys` (the path in `derivedentropy.cpp`) and `/private/var/db/keybags` are two places there |

### Findings that apply to every agent on the lab VM (not only securityd)

* **darwinator has one system bootstrap port** (`mach_ipc.c`: "the bootstrap port of the system: the receive right that the task which acts as launchd sets"; `launchd_pid`: libxpc checks that the sender of the answers is process 1).  While another launchd is started on the lab VM, the answers of the first come from a process that is no longer "the launchd": `bootstrap_check_in` fails with kr 22 (the same for look-ups).  With several agents starting launchds all the time (observed: mds every ~13 s) a test only works in a quiet moment.  The runs of this work are repeated until one passes (`tests` do not hide it: a failing check-in is `-50` / `-25291` at the first call).  Only one launchd at a time is a property of the kernel module, not of securityd.
* **The sysctl `security.mac.sandbox.sentinel`** is needed by every program that writes a keychain file (`_amkrtemp`); the lab VM's loaded module (a build without darwinator `feat/sandbox-sentinel`) answers ENOENT, so `SecKeychainCreate` gives -25294.  `tests/sentinel-interpose.dylib` (DYLD_INSERT_LIBRARIES, test aid) answers it for a run; the real fix is the darwinator branch (not merged, not touched here).
* **securityd daemonised itself** under pearOS' launchd: `main()` forks unless `getppid() == 1` (launchd is process 1 on the Mac).  Fixed: `main.cpp` is compiled with `getppid` -> `pearos_getppid` (`securityd/compat/pearos_ppid.h`, `support.c`: 1 when the parent is named launchd).  Without it the job exited at once and the next look-up started a second securityd.
* `build.sh` of securityd reuses an object when its file exists (names from the path): after changing a file of `src/securityd` delete its `.o` (or `FORCE=1`).
* `getaudit_addr` of darwinator: `ai_auid` is -1 (AU_DEFAUDITID) for every process; securityd's keybag and the login keychain code use the uid of the session.  Proposal for darwinator: `ai_auid` = the real uid of the process (one session per user already: `ai_asid` = 100000 + uid).

### Stubs of the build (every one, with what the Mac does)

| stub | where | Mac | here |
|---|---|---|---|
| sandbox | `compat/sandbox.h` | `sandbox_init_with_parameters` enters `com.apple.securityd` | success, no profile |
| CoreAnalytics | `support.c` `SecCoreAnalyticsSendLegacyKeychainUIEvent` | AnalyticsSendEvent | dropped |
| localisation | `support.c` `DisableLocalization` | util.m | same call through the ObjC runtime (not a stub) |
| audit sessions | `AuditMonitor` | `au_sdev_open` | fails ("could not open audit device"), sessions are made on first use: one per user |
| power | `powerwatch.cpp` | IOKit root domain | inert (POWER.md) |
| tdclient | `tdclient.cpp` | tokend not startable (sandbox) | function not available |
| keybag | `keybag.c` | applekeystored + AppleFDEKeyStore | own file bag (above) |
| stasher | `support.c` weak stand-ins | KeychainStasher agent | agent built, see above; the stand-ins answer -36 |
| pcscmonitor.cpp | left out of the build | not in the Mac's binary | same |
| dtrace probes | `securityd_dtrace.h` | dtrace | empty macros |

### Scenarios (`tests/kcfull.c`, expected: `tests/kcfull.expected`)
Same Mach-O on the Mac VM and on the lab VM.  Mac results are in the expected file (acl copy, acl other, concurrent, system).  
Ours (lab VM, securityd as the image's job `-i`, repeated until the launchd contention above did not hit):

* `concurrent`: identical to the Mac (`children failed: 0`, `items found: 40 of 40`).
* `acl` (a copy of the program at another path): identical to the Mac (`read acl: 0`).  `acl` with a second program: ACL path identical, the client dies instead of -25308 (see the SecurityAgent row).  With code-signed programs: blocked by `csops` (signed-app row).
* `domains` on an account without a login keychain (root of the lab VM): `default: error -25307`, `login: error -25294`, user domain empty; system and common domain: `System.keychain` listed (the file does not exist: `system status -25294`).  The Mac's account has `login.keychain-db`; making it for a new account is `SecKeychainLogin` of the login window (scenario `login`).
* `login` (`SecKeychainLogin`, the login window's first-login call): the call did not return within 70 s on the lab VM and securityd saw no request: not verified.
* `system`: `System.keychain` named, no file, status -25294 (the Mac: file there, locked, version 256).

## The system keychain (2026-12-24)

Apple's `systemkeychain` (`security_systemkeychain-55214.100.2`, `Security/upstream/apple-security_systemkeychain`) is built by `securityd/build.sh`, installed as `/usr/sbin/systemkeychain`; the job `com.apple.systemkeychain` runs `systemkeychain -C` at load when
`/Library/Keychains/System.keychain` is missing.  The files have the Mac's modes: `System.keychain` 0644, `/var/db/SystemKey` 48 bytes 0400.  securityd unlocks it with that key; `Security/tests/syskc.c` (as root: default of the system domain, status, unlock, add, find, delete)
gives the Mac's lines (`tests/syskc.expected`), on the lab VM with securityd under a launchd of d.

Differences: the Mac starts the check from a socket (`systemkeychain -d`, `/var/run/systemkeychaincheck.socket`) and its script recreates a keychain that cannot be unlocked with `security(1)`: launchd of d has no socket activation and pearOS has no `security` tool.
Not verified: opening a Mac's System.keychain with its SystemKey (that file holds the owner's secrets, not copied), a boot of an image.


## Closing pass (2026-12-24, second): every scenario gives the Mac's lines

`tests/{kclegacy,syskc,kcfull}.c` (kcfull: acl copy, acl other, concurrent, system, login, domains), same Mach-O on macOS 26.7.2 and on the lab VM.

| difference | root cause | fix |
|---|---|---|
| "locked System.keychain" add answered -25291 | not the locking: securityd **aborted** on the first new item, `SecRequirementCreateWithString("anchor apple")` answered -50.  The requirement parser is `Security.framework/PlugIns/csparser.bundle`, loaded from disk and not in the dyld cache: it was never brought.  Every program on pearOS had the same -50 | since 2026-12-24 we build the bundle ourselves (Security `csparser/`, in the image by default, below); macdeps no longer copies Apple's |
| a program refused by an item's ACL died with `MachPlusPlus::Error` instead of -25308 | the Mac's libsecurityd frees the empty out-of-line data of an error reply; darwinator answered `vm_deallocate(0, 0)` with an error, XNU with success | darwinator 7cb3c85 (verified on the lab VM with an interposed `vm_deallocate`; the shared VM's module was not reloaded) |
| `SecKeychainLogin` ended in a Mach error | routine 1106 changed after tag 120.67: the Mac has `changeDbPassphraseAndReturnHandle(db, salt, passphrase) -> handle` (Ghidra on 61901.160.44: handler strings, MIG table argc 17, the only one of 113 routines whose shape differs) | added to `ucsp.defs` and securityd; `changeDbPassphraseWithHandle` is gone as on the Mac |
| keybag check of the login keychain passphrase was off | the tag returns true (rdar://170642778), the Mac's build checks | checks again |
| `kcfull login` crashed | test bug: `SecKeychainLogin` takes user name and password (it crashes on the Mac too) | test fixed |

Signed-program ACL subjects, listed above as blocked by `csops`, now work: ad-hoc signed `kcfull`/`kcfull-b` give `CS verify passed` / `-67050` and the Mac's answers.

Windows, 2026-12-24 (`apps/securityagent`, AUTHD.md section 10): with securityd as the image starts it, a user session now shows the Allow / Deny / Always Allow window and the unlock window: Deny -128, Always Allow is remembered, a wrong keychain password asks again, the right one unlocks. The second question of one securityd used to abort it (`ServerChild` deallocates `MACH_PORT_NULL`; XNU answers success, darwinator did not: darwinator 4e15657, test `tests/c/nullport.c`).

New and change password windows (SecurityAgent, apps `securityagent`) tried on a pearOS test VM 2026-12-24: new keychain (mismatch, weak password, success), password change (wrong old password, success). securityd sends the `reason` hint also with the first question (newDatabase 11, changePassphrase 12): only values from 21 up are retries. They need `SecurityInterface.framework` resources from the Mac (macdeps), and Escape needs AppKit's `StandardKeyBinding.dict`.

Still missing (the component is **not** complete): lock on sleep (no power messages), the sandbox profile is not applied, the KeychainStasher agent was never run end to end, no image boot.

## csparser.bundle: our own (2026-12-24)
`Security.framework/Versions/A/PlugIns/csparser.bundle` is built from Apple's open source (Security repository, `csparser/build.sh`): the ANTLR 2 parser of `requirements.grammar`, `Requirement::Maker` and the static helpers, x86_64 Mach-O bundle, one export (`_findAntlrPlugin`), the same four libraries as Apple's (CoreFoundation, Security, libc++, libSystem).  ANTLR 2.7.7 is public domain; the generated parser is the one Apple publishes, checked against the grammar in CI, so the build needs no Java.

Facts from macOS 26.7.2: identifier `com.apple.security.csparser`, universal x86_64 + arm64e, from Security only `_SecAbsoluteTimeFromDateContent` is imported.

Differential test (Security `tests/csparser`): 1690 requirement strings, every entry of the plugin table, Apple's bundle against ours on the Mac, and ours on pearOS: the same blobs and error strings (11830 lines).  `SecRequirementCreateWithString` / `CopyData` / `CopyString` on pearOS with our bundle give the Mac's 5210 lines.  Not tested: an image boot (no ISO built), arm64.

iso `build.sh` builds and installs it; `rc.d/wsbsd_macdeps` does not let an older cache disk lay Apple's bundle over it.

