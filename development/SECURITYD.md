# secd: the data protection keychain (`com.apple.securityd.xpc`)

Apple's `secd` (`keychain/securityd` and `OSX/sec/ipc/server.c` of `Security-61901.120.67`, APSL, unmodified, in
`upstream/` of the `Security` repository) is built on FreeBSD as a Mach-O program (`build.sh`, then `build-secd.sh`)
and runs as a launchd job with the Mach services of Apple's `com.apple.secd.plist`. Apple's `Security.framework` from the
shared cache does `SecItemAdd`, `CopyMatching`, `Update` and `Delete` against it
(`kSecUseDataProtectionKeychain`), and the answers equal those of macOS 26.7.2.

The file keychains are another daemon: [SECURITYD-LEGACY.md](SECURITYD-LEGACY.md). The kernel key store:
[APPLEKEYSTORE.md](APPLEKEYSTORE.md).

## Behaviour compared with macOS 26.7.2

| `tests/kcycle.c` | macOS and pearOS |
|---|---|
| add, copy, add again, attributes, update, copy, delete, copy, delete | 0, 0 (value), -25299, 0 (service, group, cdat, mdat), 0, 0, 0, -25300, -25300 |
| the same with an access group the program is not entitled for | every step -34018 |
| add in one secd, copy in the next secd process, delete, copy | 0, -25299, 0 (value), 0, -25300, -25300 |
| unsigned program | add, update, delete -34018; copy -25300 |

`tests/kmatrix.c` covers the seven `kSecAttrAccessible*` values, items, internet passwords, persistent references,
limits, a permanent EC key and the synchronizable flag: the lines without an access control are the same as the Mac's
(`tests/kmatrix.expected` is the Mac's output). The secret is not readable in `keychain-2.db` or `-wal`.

## Entitlements and access groups

* secd takes the client's entitlements from its audit token: `SecTaskCopyValueForEntitlement` calls
  `csops(CS_OPS_ENTITLEMENTS_BLOB / CS_OPS_DER_ENTITLEMENTS_BLOB)`. darwinator answers from the code signature
  (`kern.darwinator.entitlements`, default 1).
* An ad-hoc signed program with `keychain-access-groups` and `com.apple.application-identifier` may use that group.
  Without entitlements every write gets -34018 (`Client has neither com.apple.application-identifier nor
  com.apple.security.application-groups nor keychain-access-groups entitlements`).
* An unsigned client gets -25300 from a copy, not -34018, because of the feature flag `CryptoTokenKit/UseTokens`
  (on in macOS): `SecTaskCopyAccessGroups` (`server_entitlement_helpers.c`) then adds the read-only group
  `com.apple.token`, and `SecurityClientCopyWritableAccessGroups` removes it again for writes.
  `compat/featureflags/featureflags.h` has that flag on.
* Database access is by the Unix permissions of the user's home. secd runs per user (`LimitLoadToSessionType`).

## Database and key bag

* `~/Library/Keychains/<host uuid>/keychain-2.db` (with `-wal`, `-shm`) and `user.kb`, as on a Mac.
* The schema is 13.0, as the Mac's secd (`Security-61901.160.44.702.12`, newer than the published tag, which has 12.12).
  The one addition is `tlkshare.tlkOwnershipProof`. `src/secd/SecItemSchema-v13.patch` adds it to a copy of the upstream
  file (`v13_tlkshare_class`, `v13_schema`). A fresh database has the Mac's `.schema`
  (`tests/secd-schema-13.sql`); a 12.12 item is read after the upgrade (`tests/secd-upgrade.sh`).
* `hwaes_key_available()` answers yes; secd uses it only to choose the file name (`keychain-2.db`, else
  `keychain-2-debug.db`).
* `SFAESKeyBitSize` values 0, 1, 2 mean 16, 24 and 32 bytes; anything else raises.
* `user.kb` is in Apple's TLV key bag format (1472 bytes, same tags and lengths as the Mac's): `DATA` { `VERS` 5,
  `TYPE`, `UUID`, `HMCK`[40], `WRAP` 1, `SALT`[20], `ITER` 100000, `GRCE`, `CFGF`, `USID`, `GRID`, then per class `UUID`
  `CLAS` `WRAP` `KTYP` `WPKY`[40 or 32] (and `PBKY`[32] for class 2, curve25519) } then `SIGN`[20]. Classes 1, 2, 3,
  5 to 12; `WRAP` 3 (passcode and device key) except 8 and 11 (device key only).
* Bag cryptography: PBKDF2-HMAC-SHA1(passcode, SALT, 100000), class keys AES-CBC under the device key and (`WRAP` 2)
  RFC 3394 under the passcode key, `HMCK` and `SIGN` as HMAC-SHA1. How Apple tangles the hardware key and what `SIGN`
  covers could not be checked.
* A keychain made on a Mac does not open on pearOS, and the reverse: the class keys are wrapped by a hardware key of
  AppleKeyStore.kext that cannot be read. This is Apple's design.

The key store of the image's secd is `src/secd/aks.c`, a library inside the process (`Security/tests/aks-test.sh`:
RFC 3394 and RFC 7748 vectors, the format, lock, unlock, change secret, a flipped signed byte refused).
`AKS_KERNEL=1 sh build-secd.sh` instead uses Apple's libaks over the kernel service; `iso/build.sh` does not set it,
while the image's securityd does use the kernel service, so the two daemons do not share unlocked bags.

## System keychain

`SYSTEM=1 sh build-secd.sh` builds `securityd_system` (`SECURITYD_SYSTEM=1`); the image has Apple's job
`com.apple.securityd.system` (`com.apple.securityd.systemkeychain`). It makes
`/Library/Keychains/system-keychain-2.db` (0600) and answers an unknown operation with `{error: -909}`, as the Mac's.
Item operations are not tested: the Mac's client uses it only with the feature flag `SecSystemKeychainAlways` (off) or
from CryptoTokenKit.

## Jobs in the image

`iso/build.sh` builds secd, `securityd_system`, securityd, KeychainStasher and trustd; `install.sh` puts the programs at
the Mac's paths and the jobs into `/usr/libexec/pearos/jobs`; `tests/install-check.sh` checks them. secd is started on
demand as the console user (`UserName @USER@`, filled by `wsbsd_macstack`). `tests/keychain-jobs-e2e.sh` runs the cases
above with the installed job plists under the launchd of `d`. The boot test of an image uses the three daemons (next section).

## Keychain use in images (2027-01-02)

Two faults of the image's layout, both fixed:

| symptom | cause | fix |
|---|---|---|
| securityd aborted (SIGABRT) on the first item of any file keychain; the client saw -25291, then -25300 | `Security.framework/PlugIns` was a copy of a directory (`macfs.py` turns the Mac's symlinks into copies), made before `install.sh` put `csparser.bundle` into `Versions/A/PlugIns`; securityd loads the top-level path and found it empty | `iso/tools/macfs.py fwlinks`: `Security.framework` has the Mac's five symlinks |
| authd refused the right password of an administrator (-60005) | no `/etc/pam.d/other` and no `pam_deny.so.2`, so `pam_start("checkpw")` answered 4 | `Security/install.sh` installs both, as on the Mac |

Measured on a pearOS VM (kernel of base 14.5p5-8, `kern.darwinator.sandbox=2`) against macOS 26.7.2 with the same
programs: `kclegacy`, `kcycle` (entitled and not), `authcred` and the non-ACL lines of `kmatrix` are equal line for line.
`Security/tests/keychaincheck.c` answers `OK` on both.

Boot test: `iso/build.sh` builds `keychaincheck` into `/usr/libexec/pearos` (a test program; a Mac has no such file),
signed with `iso/entitlements/keychaincheck.plist`. In a test run `macdesktop` runs it as the account of the image and
writes the answer to the serial port; `iso.yml` fails without `keychaincheck: OK` or when a keychain daemon dies.
`pearos-skill/scripts/testimage/desktopcheck.sh` runs it too.

Open, seen on the same VM:

* `AuthorizationRightSet` from an unsigned program of the signed-in user: macOS (ssh session) answers -60007 at once;
  pearOS starts SecurityAgent, no window appears and the call does not return. darwinator gives the ssh session graphic
  access, which the Mac does not.
* One `kmatrix` run, the first after a boot, died with SIGSEGV in the client; ten later runs did not.
* The key store said once at a boot that it could not keep its device key in `/var/db/AppleKeyStore.uid` (items would
  not survive the next boot); not examined.
* The other frameworks of the image still have copies in place of the Mac's symlinks.

## Not done

* Access control items (`kSecAttrAccessControl`). On a Mac without Touch ID: none, UserPresence, DevicePasscode and Watch
  add with 0; a copy without UI is -25308 or -25293; Biometry is refused at add with -25293. On pearOS every such add is
  -26276: it needs `com.apple.CoreAuthentication.daemon` (coreauthd, closed), the ACM calls behind secd (stubs in
  `src/secd/stubs.c`) and the ACL-bound reference keys of the key store.
* Escrow and backup bags (`aks_kc_backup_*` answer `kAKSReturnNotFound`), keychain backup.
* The keychain control endpoint (`SecServerCreateKeychainControlEndpoint` returns NULL).
* CKKS, SOS and Octagon are idle, as on a Mac without an account. Their services are registered; they need CloudKit,
  ApplePushService and AuthKit.
* Analytics calls are no-ops.

## Traps

* An Objective-C exception cannot leave a block run by `dispatch_sync`: Apple's x86_64 libdispatch cannot be unwound
  through (the CIE of `_dispatch_client_callout` has a bad personality pointer). macOS 26.7.2 crashes the same way
  (SIGSEGV; on FreeBSD the same fault is SIGBUS). Test `tests/exctest.m`.
* darwinator has one bootstrap launchd (`launchd_pid` in `mach_ipc.c`): while a second launchd runs for another test,
  look-ups go to it and `Security.framework` answers -25291. The test scripts repeat.
* `PEAROS_CRASHBT=1` prints a backtrace on a fatal signal (darwinator writes no core files).

## Build and test

```sh
sh build.sh out && sh build-secd.sh out
sh tests/secd-e2e.sh LAUNCHD out WORKDIR SIGNED_KCYCLE
SECD_ONLY=1 sh tests/keychain-jobs-e2e.sh LAUNCHD ROOT USER WORKDIR BINDIR
```
