# secd: the keychain daemon (`com.apple.securityd.xpc`) running on pearOS

Repository `Security`, branch `feat/secd-run` (not merged).  Earlier rounds: [TRUSTD-SECD.md](TRUSTD-SECD.md).

## Result
Apple's `secd` (`keychain/securityd` + `OSX/sec/ipc/server.c` of `Security-61901.120.67`, APSL, unmodified, in `upstream/`) is built on FreeBSD as a Mach-O program
(`build.sh` then `build-secd.sh`) and runs as a launchd job with the Mach services of Apple's `com.apple.secd.plist`.  The **real `Security.framework` from the Mac's
shared cache** (the client) does `SecItemAdd`, `SecItemCopyMatching`, `SecItemUpdate`, `SecItemDelete` against it, through the data protection keychain
(`kSecUseDataProtectionKeychain`), and every answer equals the answer of macOS 26.7.2 for the same program.

| step (tests/kcycle.c) | macOS 26.7.2 | pearOS secd |
|---|---|---|
| add / copy / add again / copy attributes / update / copy / delete / copy / delete | 0, 0 (value), -25299, 0 (service, group, cdat, mdat), 0, 0, 0, -25300, -25300 | same |
| the same with `-g other.group` (an access group the program is not entitled for) | every step -34018 | same |
| the same with `-g pearos.kcycle` (its own group) | as the first row | same |
| add in one secd, copy in the next secd process, delete, copy | 0, -25299, 0 (value), 0, -25300, -25300 | same |
| unsigned program (no entitlements) | add/update/delete -34018, copy -25300 | same (since the CryptoTokenKit flag, see below) |

`sh tests/secd-e2e.sh LAUNCHD OUTDIR WORKDIR SIGNED_KCYCLE` runs the first four rows and also checks that the secret is not readable in `keychain-2.db`/`-wal`
(items are encrypted by Apple's V7 code with our key store).  Expected files in `tests/*.expected` are the Mac's output.

## What was needed
* `compat/` headers and `src/secd/stubs.c`: what secd calls and pearOS does not have (CoreAnalytics, ACMLib access control contexts, the memory watchdog, the keychain
  control endpoint) answer as a Mac where the feature is off.  `src/secd/aks.c`: our key store behind `libaks.h` (RFC 3394 key wrap, class keys, passcode; host test).
* **Bug found by running it**: our guess of `SFAESKeyBitSize` (128/192/256) made `-[_SFAESKeySpecifier keyLengthInBytes]` raise.  Measured on the Mac with a
  program calling the real class: 0, 1, 2 give 16, 24, 32 bytes; anything else raises.  `compat/objc/SecurityFoundation/SFKey.h` now has 0, 1, 2.
* `hwaes_key_available()` answers yes: the only use in secd is the database file name (`use_hwaes()`: `keychain-2.db`, else `keychain-2-debug.db`).  The Mac VM (x86_64,
  no Secure Enclave) has `~/Library/Keychains/<host uuid>/keychain-2.db` (+ `-wal`, `-shm`, `user.kb`).  pearOS has the same layout; its key bag is our file (`AKS_DIR`,
  default `/var/db/pearos-aks/system.bag`), not Apple's `user.kb` format (private, not needed by anything but secd).
* `PEAROS_CRASHBT=1`: backtrace on a fatal signal (darwinator writes no core files); that is how the bug above was found.

## The access group / entitlement question (evidence)
* secd takes the client's entitlements from its audit token: `SecTaskCopyValueForEntitlement` calls `csops(CS_OPS_ENTITLEMENTS_BLOB / CS_OPS_DER_ENTITLEMENTS_BLOB)`.
  darwinator answers from the code signature of the executable only with `kern.darwinator.entitlements=1` (default 0, because apps with `app-sandbox` then ask
  `secinitd`, which pearOS does not have).
* The Mac: an ad-hoc signed program (`codesign --force -s - --entitlements kcycle.entitlements`, AMFI relaxed on the Mac VM) with `keychain-access-groups` and
  `com.apple.application-identifier` = `pearos.kcycle` may use that group; without entitlements every write gets -34018 `Client has neither
  com.apple.application-identifier nor com.apple.security.application-groups nor keychain-access-groups entitlements`; an explicit group it is not entitled to gets
  -34018 on every call.  secd of pearOS gives the same, with the signature made on the Mac (the VM has no signing tool; a signing tool of our own is open).
* Access to the database file is by Unix permissions of the user's home, as on the Mac; secd runs per user (`LimitLoadToSessionType`), the system keychain
  (`securityd_system`, `system-keychain-2.db`) is a second build of the same sources (`SECURITYD_SYSTEM=1`), not done.
* **The -25300 vs -34018 difference: found and closed.**  It was a feature flag, not a different check.  Evidence:
  * `log show --predicate 'process == "secd"'` on the Mac: -34018 lines for delete, add, add, update, delete, delete; none for the four copies.
  * rea/Ghidra on the x86_64 slice of `/usr/libexec/secd` of macOS 26.7.2 (sha256 `f0180fb1...fadbb`, stripped, kept outside the repos in `~/.pear/tmp/secd/`):
    the string `Client has neither %@ entitlements` is at `0x10033f646`, its CFString at `0x1003bc410`, referenced from 5 places (inlined `SecEntitlementError`).  The one at
    `0x10023ee7d` is in `FUN_10023ed80`, the copy-matching server function (`SecServerItemCopyMatchingWithCustomDb`: kdebug codes `0x2b520060/64`, reports "SecItemCopyMatching").
    Its condition is the open source's: `client->accessGroups` (`param_3+8`) NULL or empty gives `SecError(-34018 = 0xffff7b1e)`.  So on the Mac the unsigned client's groups were NOT empty.
  * Open source `OSX/sec/ipc/server_entitlement_helpers.c` (`SecTaskCopyAccessGroups`, TARGET_OS_OSX): unless the client has an application identifier but no valid groups, it appends
    the read-only group `com.apple.token` when `os_feature_enabled(CryptoTokenKit, UseTokens)`.  `SecurityClientCopyWritableAccessGroups` removes `com.apple.token`, so add/update/delete
    have no writable group (-34018) and copy has one group and finds nothing (-25300).
  * The flag: `/System/Library/FeatureFlags/Domain/CryptoTokenKit.plist` of the Mac, `UseTokens` `Enabled = true`.  Our `compat/featureflags/featureflags.h` had every flag off.
  Fix: that flag on (only that one), a value in our compat header, no change to Apple's source (owner decision: source unmodified).  Result: the unsigned row equals the Mac's, `tests/secd-e2e.sh` has the case.
  The Security.framework client does not decide this (the request reaches secd as `copy_matching`).  The Mac VM was off at the end of the round, so the compare run on the Mac is the earlier one.

## Not verified / open
* A client of ours against Apple's secd: not meaningful (the clients are Apple's framework); the database of Apple's secd is not read by ours (keys differ by design).
* The system keychain (`securityd_system`), the legacy file keychains (`securityd`, `com.apple.SecurityServer`: another agent), CKKS/SOS/Octagon (stay idle: no account),
  keychain sharing between users, access control (Touch ID/passcode prompts: ACMLib stubs), keychain migration/upgrade from older schema, backup/restore.
* secd runs as root in the tests; per-user launch in a real session not tried.  Startup is slow on a loaded VM (the client waits for `start com.apple.securityd.xpc`).
* Raising an Objective-C exception inside secd ended in SIGBUS in `__cxa_throw` (unwinding under darwinator): not investigated, avoided by fixing the bug above.
* The job plist is installed by `install.sh` and iso's build installs it (section "In the image"); no ISO was built.

## In the image: secd, securityd and trustd started by launchd (2026-12-23)
Branches: `Security` `feat/keychain-jobs`, `iso` `feat/keychain-jobs`, `d` `feat/keychain-jobs` (launchd limits), `macdeps` `feat/keychain-jobs`.  No ISO was built.
* **Build and install** (`iso/build.sh`, the Security block): `build.sh` (trustd + the shared objects), `build-secd.sh` (secd), `securityd/fetch-sources.sh` + `securityd/build.sh` (securityd, into `sec-out/securityd-out`), then `install.sh` puts the programs at the Mac's paths (`/usr/libexec/secd`, `/usr/sbin/securityd`), the job plists in `/usr/libexec/pearos/jobs`, and the folders.  secd and securityd are optional: if one fails the build prints why and goes on.  `tests/install-check.sh` checks files, jobs, accounts and folders (`KEYCHAIN=1` = all three required); CI (`securityd.yml`) runs it on a FreeBSD build.
* **Jobs, as the Mac has them.**  `com.apple.secd`: Apple's plist unchanged (8 Mach services, no `RunAtLoad`: started on demand when Security.framework asks `com.apple.securityd.xpc`); on the Mac it is a per-user agent, so the installed copy gets `UserName @USER@` (the console user, as the trustd agent; iso's `wsbsd_macstack` fills it).  `com.apple.securityd`: label, `ProgramArguments` (`/usr/sbin/securityd -i`), Mach service `com.apple.SecurityServer` (`ResetAtClose`), `RunAtLoad`, root, the keys of `upstream/apple-Security/securityd/etc/com.apple.securityd.plist` plus `SECURITY_CSP_PAGE_ISOLATE_ALLOCATIONS=1` (from the Mac's file, see SECURITYD-LEGACY.md; the Mac VM was off, the file itself was not read again).  The Mac's label is `com.apple.securityd`; `com.apple.SecurityServer` is its Mach service.
* **Folders.**  `/private/var/db/mds` root 1777 and `mds/system` root 755 (the layout comment of `libsecurity_mds/lib/MDSSession.cpp`; the code names `/private/var/db/mds` itself, and iso's layout of the Mac has `/private/var/db` as a real folder, so no link is needed; the lab VM's hand-made link to `/var/db` was removed for the test), `/Library/Keychains` root 755.  `~/Library/Keychains/<host uuid>/` (secd's database) is made by secd for the user.
* **Resources.**  securityd's MDS code reads (it does not install anything: the Mac has no `/private/var/db/mds/system`, see SECURITYD-LEGACY.md "Complete securityd") `mdsDirectory.db`, `mdsObject.db`, `*.mds`, `*.mdsinfo` and plists from `Security.framework/Resources`: macdeps `framework-resources.sh` now brings them from the Mac (top level of `Versions/A/Resources`, 0.2 MB) and iso's `wsbsd_macdeps` links them into the image's framework like the other resources.  Apple files stay out of the repositories.  NOT run against a Mac in this round (the Mac VM was off): the list is the one the lab VM already had (copied by hand earlier) and the script passes `sh -n`.
* **secd as the user: a change of ours.**  The key store (`src/secd/aks.c`) wrote `/var/db/pearos-aks`, which a user cannot create.  For a daemon that is not root it is now `~/Library/Keychains/pearos-aks` (root keeps `/var/db/pearos-aks`; `AKS_DIR` still wins), next to the database as the Mac's `user.kb`.
* **launchd limits (d).**  The launchd of d read at most 64 job plists and 99 command line items; the image has about 65 plists before these jobs (about 70 with them).  Now 128 jobs and 299 items (instance slots 128..191).  `darwin/launchd/test/many-jobs.sh` (120 plists): old launchd read 32 and logged `cannot read the job` 7 times, the new one reads 120 and a look-up of the last service starts the last job.
* **End to end on the lab VM (jobs started by launchd, not by hand).**  `tests/keychain-jobs-e2e.sh` loads the installed plists (@USER@ = `pearuser`, uid 1100) into the built launchd of d, and Apple's Security.framework (from the Mac's cache) in plain Mac programs run as `pearuser` as a job of that launchd:

| case | result |
|---|---|
| secd: kcycle signed (entitled), unsigned, `-g other.group`, `-g pearos.kcycle` | same as `kcycle-*.expected` (the output of macOS 26.7.2): PASS x4 |
| secd: add in one secd, copy in the next, delete, copy; secret not readable in `keychain-2.db`/`-wal` | PASS (secd was started by launchd on the first look-up, as `pearuser`; database and `pearos-aks/system.bag` in `/home/pearuser/Library/Keychains`, mode 0700/0600) |
| securityd: `kclegacy` (SecKeychainCreate, add, find, lock, unlock with a wrong and the right password, delete) | the 14 lines of `kclegacy.expected` (SECURITYD-LEGACY.md: the Mac's output): PASS; securityd running as root since load |
| trustd: www.apple.com chain with the system anchors | `evaluate: TRUSTED, result 4, chain 3` as on the Mac: PASS |

  `kern.darwinator.entitlements` was 1 during the secd cases only and is 0 again (the default).  The module of the lab VM is darwinator without the sysctl `security.mac.sandbox.sentinel`; the same sysctl came from a small separate module (`/root/securityd/sentinel`, written in the securityd round) loaded for the test, not from darwinator's `feat/sandbox-sentinel` (not merged; darwinator main was not touched).
* **Not verified.**  An ISO boot (no ISO built): the order of jobs in `wsbsd_macstack`, `@USER@` of a real console user, securityd at the real boot, the `framework-resources.sh` addition on a Mac, `iso/build.sh` end to end (its Security block was run by hand as `/root/keychain-jobs/vm-build.sh`, same commands, and `sh -n`), fetch-sources.sh without the clones already present, CI on GitHub (new steps).  Not done: the system keychain (`securityd_system`), reading a secret through the ACL prompt (SecurityAgent), the MDS user databases beyond the calls kclegacy makes (`/private/var/db/mds/system` stays empty in these runs; a folder `messages/<uid>` appears), per-user secd for more than one user (one console user).

* **Update 2026-12-23 (feat/securityd-full).**  securityd now keeps a user keybag (`/private/var/db/keybags`), reads the feature flag for `_SecProtectLoginKeychainWithDP`, no longer daemonises under pearOS' launchd, and has the keychain stasher agent (`com.apple.security.KeychainStasher`, built, not yet run end to end): the job and the install of it are in `install.sh` / `install-check.sh`.  What is open (system keychain, SecCode of signed clients, power events, SecurityAgent error reply): SECURITYD-LEGACY.md, section "Complete securityd".
