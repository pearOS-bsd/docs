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
| `_SecProtectLoginKeychainWithDP` | defined in the closed part of the framework | `src/securityd/features.cpp`: **returns false (macOS: true)**.  Deviation until a key store exists |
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
* Reading the secret of an item through the ACL prompt path (SecurityAgent): needs the agent.
* Concurrency, the notification hub (`SharedMemoryServer`) beyond the calls above, `SecKeychainSetSearchList`/default keychain, the login keychain, CMS/identities, `SecKeychainCopy*` of the system keychain, code-signing ACL subjects with real signed programs.
* The data protection keychain (`SecItem*`) is secd's job, not this daemon's.
* Started at boot by launchd, as the Mac's job: `launchd/com.apple.securityd.plist`, installed by `install.sh`, built by iso's `build.sh` (SECURITYD.md, section "In the image", 2026-12-23); no ISO built (rule: one ISO at the end).
* The CI job (`.github/workflows/securityd.yml`) has not run on GitHub; it fetches the extra source trees the way the VM has them.
* The `TDPROTOVERSION` value (3) is a guess and only goes to a tokend child process that cannot exist here.
* The darwinator change needs a reload of the module (done once on the lab VM); the branch is not merged.
