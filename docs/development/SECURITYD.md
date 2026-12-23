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
| unsigned program (no entitlements) | add/update/delete -34018, **copy -25300** | add/update/delete -34018, **copy -34018** (see below) |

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
* Difference found: on macOS 26.7.2 `SecItemCopyMatching` of an unentitled program answers -25300 and secd logs no error for it (`log show --predicate 'process == "secd"'`:
  the -34018 lines are only for delete, add, add, update, delete, delete; none for the four copies).  The open source we build (macOS 15 era) answers -34018 there
  (`SecServerItemCopyMatchingWithCustomDb`: `SecEntitlementError`).  Newer closed code; not copied.  Decision for the owner: keep Apple's source unmodified (current), or carry
  a one-line patch to answer errSecItemNotFound.  The decompile of `/usr/libexec/secd` (x86_64 slice, rea/Ghidra) is stripped: the string is at `0x10033f646`, only reached
  through a CFString table, so the exact check was not located statically.

## Not verified / open
* A client of ours against Apple's secd: not meaningful (the clients are Apple's framework); the database of Apple's secd is not read by ours (keys differ by design).
* The system keychain (`securityd_system`), the legacy file keychains (`securityd`, `com.apple.SecurityServer`: another agent), CKKS/SOS/Octagon (stay idle: no account),
  keychain sharing between users, access control (Touch ID/passcode prompts: ACMLib stubs), keychain migration/upgrade from older schema, backup/restore.
* secd runs as root in the tests; per-user launch in a real session not tried.  Startup is slow on a loaded VM (the client waits for `start com.apple.securityd.xpc`).
* Raising an Objective-C exception inside secd ended in SIGBUS in `__cxa_throw` (unwinding under darwinator): not investigated, avoided by fixing the bug above.
* The job plist is installed by `install.sh` but is not in the ISO manifest; no ISO was built.
