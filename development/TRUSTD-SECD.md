# trustd and secd (Security)

Repository: `Security`, branch `feature/trustd-secd` (not merged).  Apple's own sources (`upstream/apple-Security`, APSL 2.0, unmodified) built as Mach-O
daemons on FreeBSD with no Mac; the Security.framework of the Mac's shared cache talks to them unchanged.  Round 1 of 2026-12-15.

## What is real, in numbers

`trust/trustd` of Apple has 30 551 lines.  Compiled **unchanged**: 20 785 lines of C (14 files: path building, policies, trust store, revocation,
OCSP request / response / cache, Valid database, name constraints, the XPC server) + `policygraph.m` (746) = **70 %**.  Replaced by our code
(`src/trustd`, plain C, about 900 lines): the Objective-C half, 9 020 lines in Apple's tree (OTA assets, pinning DB, certificate transparency, trust-store
settings migration, NSURLSession plumbing, file locations, variants).  Of those, **not implemented** (answers "none"): over-the-air assets, pinning rules,
certificate transparency, CRLite, trust exceptions of CT / revocation additions, telemetry, the Valid database *update* from the network, fetching
missing intermediates (AIA CA issuers).

## The sqlite "busy" problem: solved (cause: darwinator)

Symptom: the Valid database (`valid.sqlite3`), the OCSP cache and the TrustStore stayed "database is locked" for ever; the first agent left the owner
off.  A small WAL program worked, so the cause was unknown.

Root cause, found with `Security/tests/sqlbusy.c` (the open sequence of SecDb, then two `BEGIN EXCLUSIVE` in a row, with the system's SQLite):

* The SQLite of the Mac (in the cache) takes its locks with **open-file-description locks** and waits for the WAL write lock with
  `fcntl(F_OFD_SETLKWTIMEOUT)` (command 93, `struct flocktimeout`).  Evidence: the VFS system-call table of that SQLite replaced by a tracing `fcntl`
  (`sqlite3_vfs.xSetSystemCall`): commands 90 (F_OFD_SETLK), 92 and then 93 on the shm file; the call with 93 returns -1.
* darwinator knew 90..92 (mapped to POSIX locks) but not 93 (and not 10, F_SETLKWTIMEOUT): `EINVAL`.  SQLite takes that as "the lock is busy",
  without waiting: **the second write transaction of every connection fails**, in any process.  The first one worked (no lock to wait for), which is why a
  one-transaction test passed.
* The same program on the VFS `unix-flock`, `unix-dotfile` or `unix-excl` works; `unix-posix` and `unix-none` fail like the default.
* With a shim that does the wait itself (the same fcntl 90, polled), all transactions pass (`sqlbusy -s`).

Fixes:

1. **darwinator `fix/fcntl-ofd-timeout`** (7027c63): commands 10 and 93, `struct flocktimeout`, poll with a 1 ms sleep until the lock is free or the
   timeout (EAGAIN).  Test lines in `tests/c/syscalls.c`; CI "build and test" green (module built and loaded on FreeBSD, 284 + 13 checks passed).
   NOT loaded on the shared build VM (another agent's stack runs on its module; no kldunload).
2. Until the module of an image has it: `Security/src/trustd/sqlite_compat.c` (a constructor in the daemon, same fcntl, polled; the real call is tried
   first, so nothing changes with a fixed kernel).  secd needs the same line.

Also learned: OFD locks are mapped to POSIX locks of the process, so two connections of one process do not exclude each other in the kernel (SQLite's
own in-process bookkeeping covers WAL; a rollback-journal database shared by two connections of a process would not be protected).  A real OFD lock in
darwinator is the complete answer (FreeBSD 14.5 has none).

With this, the system trustd owns the Valid database (`SecOTAPKIIsSystemTrustd` is true for root, as on the Mac) and the real `SecOCSPCache` and
`SecCAIssuerCache` are built (they were stubs).

## Revocation: OCSP works, a revoked certificate is refused

* `Security/src/trustd/ocspfetch.c` replaces `SecRevocationNetworking.m` for OCSP: same rules as Apple's delegate (at most 10 responder entries, 3 requests,
  http only, GET when the URL is below 256 bytes else POST (RFC 5019), 3 s per request, next responder when an answer does not validate, Cache-Control
  max-age bounds the cache time to 1 h .. 7 days (default 1 day), a host that timed out twice is skipped for a minute).  `src/trustd/http.c` is a small
  HTTP/1.1 client over BSD sockets (NSURLSession is not usable: no nsurlsessiond yet).  Not there: https (Apple rewrites ocsp.apple.com to https
  ocsp2.apple.com, which a plain-http client cannot do), redirects (Apple refuses them too), proxies.
* Test PKI `Security/tests/revocation/pki.sh` (CA, good leaf, revoked leaf, OCSP in the AIA), responder `openssl ocsp`.  `tests/trusteval.c -R` adds
  `SecPolicyCreateRevocation(OCSP | RequirePositiveResponse)` and allows the network.

Same program, same files, Apple's client library on both sides (`tests/revocation/expected.txt`):

| case | pearOS (VM, our trustd) | responder saw |
|---|---|---|
| good leaf | `evaluate: TRUSTED, result 4, chain 2` | 1 request; a second run: 0 (answer from the OCSP cache database) |
| revoked leaf | `evaluate: not trusted, result 6, chain 2`, `error -67820: "test.pearos.example" certificate is revoked` | 1 request |

Real certificates: `www.apple.com` (chain of 3) with `-R`: our trustd resolved `ocsp.apple.com`, fetched Apple's real OCSP response over http, validated it
(responder certificate "Apple Public EV Server RSA CA 1 - G1 OCSP Responder", path checked) and answered TRUSTED with "revocation valid until" set.  Name
resolution: Apple's `getaddrinfo` in the cache asks mDNSResponder, which does not run on the VM (-2); `http.c` falls back to /etc/hosts and a UDP A query
to the servers of /etc/resolv.conf.  When the responder cannot be reached and a positive answer is required, ours answers
`-67635 ... certificates do not meet pinning requirements` -- the same number and the same (mislabelled) text as Apple's trustd (-67635 is
errSecIncompleteCertRevocationCheck).

**Apple's side of the same test (macOS 26.7.3 runner, job `revocation-mac`, `tests/revocation/mac.sh`)**: the identical PKI and responder, but Apple's trustd
never contacted the responder (0 requests with the URL as `http://127.0.0.1:8888`, `http://localhost:8888` and `http://localhost.localdomain:8888`) and
answered -67635 for both leaves.  Its own log shows it fetching other OCSP responders over port 80 in the same minutes, so the fetch machinery runs;
a loopback / local responder is not used on that runner (cause not known: not in the source we have, which has no address filter; the sandbox profile
allows all outbound).  So the "revoked certificate is refused" proof against Apple's trustd is still missing; our side is proven (above), and
`expected.txt` is what a reachable responder gives.  Next: Mac VM (reims) with the flock, `log stream` of trustd while the test runs, a responder on
the host's address (10.0.2.2) instead of loopback, and a real revoked certificate from a public CA.

Not done in revocation: the Valid database as a *source* of revocation data (the code runs: owner, schema v8 created, queries answered; there is no
update source, so it is empty), CRLite, CRL files (Apple's trustd does not fetch CRLs; "CRL" data comes through the Valid database and CRLite), OCSP
stapling is Apple's code (untested), CA issuer fetch is written (below) but its run is pending.

## The agent job (`com.apple.trustd.agent`): works, also as a user (round 2: the cause was d/launchd, not darwinator)

Client side (Apple's `client.c`): a process in the system context (uid 0, or launchd manager name System / LoginWindow) asks `com.apple.trustd`, every
other one asks `com.apple.trustd.agent`.  `d/darwin/launchd` answers `VPROC_GSK_MGR_NAME` "Aqua" only for a program whose last argument is the word
`agent`; every other process counts as System (test launchd only).

Round 1 saw a job with `UserName` 501 start, "check in" and receive nothing.  Round 2 traced it with a trivial service (`Security/tests/portrecv.c`,
`tests/userjob.sh`: the job checks in a name and receives, a client sends "ping" and gets "pong"):

* `UserName` = `nobody` (a real account): works.  `UserName` = `501`: `bootstrap_check_in` answered **kr 1**, the job never got its port.
* Cause: `user_uid()` in `d/darwin/launchd/launchd.c` looks the name up in /etc/passwd; the test VM has no account 501, so the job's uid was -1 and the
  check-in rule "the sender's uid equals the job's uid" refused the job's own check-in.  `chroot -u 501` accepted the number, so the process ran as 501.
  trustd ignores a failed check-in and went on to receive on a port nobody could send to.  Not a darwinator or trustd fault.
* Fix: `d` branch `fix/launchd-numeric-user`: a name that is only digits and has no passwd entry is the uid (and gid) itself.  CI "launchd" and
  hygiene green.  (A real account always worked.)

With the fixed launchd (`tests/agent.sh`, uid 501 Aqua client): the agent job as uid 501 gets both `trust_evaluate` calls, answer TRUSTED, the system trustd gets
none; with the Aqua faked off and the system job as 501 the system trustd answers (2 calls).  Still open for the product: the real `_trustd` account and
`UserName` in `com.apple.trustd.plist` (no such user in the image yet), and where an agent keeps its files (nothing was written under `$HOME/Library/trustd`).

## CA issuer (AIA) fetch: implemented, test written, run blocked (see the incident below)

`Security/src/trustd/caissuer.c` replaces the stub of `SecCAIssuerCopyParents` (Apple: `SecCAIssuerRequest.m`, NSURLSession).  Same rules: cache first
(non-expired entries whose normalized subject is the normalized issuer of the certificate), nothing for a certificate without caIssuers, at most 10 entries,
at most 3 requests, http only, the next URI when an answer has no parent, a DER certificate / a certs-only CMS message (`SecCMSCertificatesOnlyMessageCopyCertificates`,
weak) / PEM, Cache-Control max-age 1 h .. 7 days (default 1 day) as cache time, the expired cache entries when nothing was found, the callback on the path
builder's queue.  The "host timed out twice" table is shared with the OCSP code (`pear_host_skipped`).  Builds with trustd (compile proven on the VM).
Test: `tests/caissuer.sh` (root -> intermediate -> leaf; the leaf alone is sent, the intermediate is only at `http://127.0.0.1:8889/int.cer`; expected
TRUSTED chain 3 with the server up, chain 1 with it down).  **Not run to the end**: see below.

## Incident of this round: Mach look-ups fail on the shared build VM (kr 22) after about 11:05

After the agent and the user-job tests passed (10:58-11:00), every run of a private launchd on the build VM got `kr 22` (KERN_INVALID_HOST) from
`bootstrap_look_up` / `bootstrap_check_in`, with every launchd I have (also the old ones), as root, with a trivial program that does nothing but those
two calls; the launchd log shows the request arriving.  Load was low (1.0) by then.  Other agents' `t_foundation` / `timeout` processes died of signal 11
in the same period (dmesg).  I did not touch the module (no kldunload).  Suspect: the loaded `darwinator.ko` lacks `c6a5568` (no-more-senders requests
limited to 32 and scanning every name): a global table that fills up over many runs.  A reload of darwinator from the current main (and
`fix/fcntl-ofd-timeout`) by the owner should clear it; then run `tests/caissuer.sh`, `tests/revocation/vm.sh` and `tests/userjob.sh` again.

## secd / keychain (SecItemAdd): round 3, the C half compiles, the Objective-C half is the wall

`SecItemAdd` still answers -25291 (no `com.apple.securityd.xpc`); nothing of secd runs yet.  What changed this round (Security `feature/trustd-secd`, `tests/secd-survey.sh`):

* The missing folders of tag Security-61901.120.67 are fetched (sparse checkout, no `ckks` / `ot`: the Mac's `server.c` guards them with `#if OCTAGON` / `SECUREOBJECTSYNC`, which are
  xcconfig settings, so they are simply off here).  Added to `upstream/apple-Security` (APSL, unmodified): `Analytics`, `OSX/sec/SharedWebCredential`, `tests/secdmockaks`.
  `tests/secdmockaks` is Apple's own **mock AppleKeyStore** (aks_* over software keys, with the ref-key protobufs): the exact semantics the key store of pearOS has to have.
* **All 11 C files of secd now compile** (`OSX/sec/ipc/server.c`, `keychain/securityd/{SecDbItem,SecDbQuery,SecItemBackupServer,SecItemDataSource,SecItemDb,SecItemSchema,SecItemServer,SecKeybagSupport,spi}.c`,
  `OSX/utilities/SecAKSWrappers.c`) on the FreeBSD VM against the open header tree.  New in `compat/`: `libaks.h` with every aks_* call, type and constant these sources use (prototypes taken from the uses;
  the key class numbers and AKS return codes are our own choice, the Mac's are private and only compared inside secd), `CommonCrypto/CommonDigestSPI.h` (CCDigest), `unicode/uclean.h`,
  `login/SessionAgentStatusCom.h`, `corecrypto/ccec.h`, `os/lock_private.h` (scoped guard).  `build.sh` got `SURVEY=1` (compile only) and `EXTRA_DEFS`.  trustd still builds (checked).
* `server.c` is the whole `secd` (`main`: ICU zone, sandbox profile `com.apple.secd`, `_SecDbServerSetup`, `securityd_xpc_init_listener(com.apple.securityd.xpc)`); with `SECURITYD_SYSTEM=1` it is
  `securityd_system` (only add / copy / update / delete for the system keychain).  Either is a candidate for the first run.
* **The wall**: the 14 Objective-C files (`server_xpc.m`, `server_endpoint.m`, `util.m`, `SecDbKeychainItem.m`, `SecDbKeychainItemV7.m`, `SecDbKeychainMetadataKeyStore.m`, ...) need Apple's *private*
  headers that are not open: `Foundation/NSXPCConnection.h`, `NSError_Private.h`, `NSXPCListenerDelegate`, `ProtocolBuffer/PBCodable.h` (the generated protobuf classes are in the tree), `SecurityFoundation/SFKey.h` /
  `SFEncryptionOperation.h` (the V7 item and metadata-key AES-GCM), `AppleFeatures`, `TribecaXPC.h`.  Ok today: `SecAKSObjCWrappers.m`, `SecItemServer+SWC.m`, `SecLogSettingsServer.m`.
  Ways through (next round, in this order): (1) headers taken from the Mac by macdeps (development only; the classes themselves are in the Mac's shared cache and bind at run time, as trustd does with
  Security / CoreFoundation); (2) our own minimal interface declarations for the dozen NS/PB/SF classes used (BSD-2, in `compat/`), which keeps the product free of Apple files.  Option 2 is the
  product answer; option 1 shows quickly whether secd then runs.
* Key store (round 4): `USE_KEYSTORE=0` is Apple's bridge/simulator setting and stores items *without encryption* (a pad of 8 bytes); we do not ship that.  `src/secd/aks.c` is now written
  (all calls of `compat/libaks.h`; behaviour of `tests/secdmockaks/mockaks.m`, not its code): system bag file `/var/db/pearos-aks/system.bag` (env `AKS_DIR`), created without passcode on first use,
  32 class keys sealed under a PBKDF2-SHA256 key (20000 rounds), lock / unlock / change passcode / save / load, `aks_wrap_key` = AES key wrap RFC 3394 (wrapped = key + 8, as secd's size checks expect),
  reference keys (blob = class + wrapped key, 41 bytes; encrypt/decrypt AES-256-GCM, wrap/unwrap AES-KW).  Backup-bag calls answer "not found".  Not Apple's on-disk bag format (it is bound to the
  hardware UID, so no other machine can read it either).  Proof: `sh tests/aks-test.sh` on the FreeBSD VM with libcrypto (`AKS_OPENSSL`): the RFC 3394 4.1 vector matches, wrap/unwrap,
  wrong class and tampered key refused, locked bag answers NotReady, wrong passcode refused, bag save/unload/load/unlock, change secret, ref key blob turns back into the key, GCM tamper refused,
  system bag survives a second process.  The Mach-O build (`SURVEY=1 ... SOURCES=src/secd/aks.c`) compiles; there the crypto is CommonCrypto at run time (CCCrypt, CCKeyDerivationPBKDF,
  CCCryptorGCMOneshot*, CCRandomGenerateBytes) - **not yet run** (needs the Mac's libcommonCrypto on the VM; an Apple-file dependency to remove later with an own AES/GCM).
* Fraction really done for secd: compiles 11 of 25 files + our key store (about 50 %), key store unit-tested on the host (RFC vector), secd itself runs 0 %.  Keychain: 0 % working.

## How to reproduce

```
# FreeBSD VM (llvm21, header tree of dyld/tools/sdk in /root/oss)
sh build.sh out && sh tests/build.sh out
sh tests/revocation/vm.sh /path/launchd $PWD/out /work/dir     # needs darwinator + the Mac's cache, root
sh tests/agent.sh /path/launchd $PWD/out /var/tmp/agent501 501 # the agent as a user (needs d with fix/launchd-numeric-user)
sh tests/userjob.sh /path/launchd out/tests/portrecv 501       # a UserName job gets its messages
sh tests/caissuer.sh /path/launchd $PWD/out /var/tmp/aia       # AIA caIssuers fetch
out/tests/sqlbusy -s                                           # the sqlite finding (-s: with the shim, without: shows the failure)
```
Traps: the test launchd passes at most 6 arguments (`@file` and `-R` exist for that), and the Security client keeps a dead connection if it asked before
the daemon checked in (start the daemon with `RunAtLoad` and wait; `vm.sh` retries); never run the agent as root in the same folders as the system
trustd (both open the Valid database).


## 11. trustd in the image and end to end against macOS (2026-12-23)
Branches: Security `feat/trustd-iso`, iso `feat/trustd-iso`.
* Image: `iso/build.sh` builds trustd with Security's `build.sh`, `install.sh` puts `/usr/libexec/trustd`, the anchors and Apple's two job plists (agent with `UserName @USER@`) in place; account `_trustd` 282 (macOS: dscl `_trustd` 282, /var/empty, /usr/bin/false); vault as on the Mac (ls -leO): `/private/var/protected` root 755, `trustd` _trustd 755, `trustd/private` root 777, `private/<UUID>` 0700 per user.  Paths follow `trustdFileLocations.m` (Valid db in the trustd folder, no `valid/` subfolder).  `tests/install-check.sh` runs in the build.
* On demand: with the jobs in a launchd of d, a plain Mac program (Apple's Security.framework from the cache) asks `com.apple.trustd`, launchd starts trustd as `_trustd`.  Verified on the lab VM (not in an ISO: no ISO was built).
* Cases (same script, `tests/e2e/cases.sh`), macOS 26.7.2 vs pearOS: valid chain, expired, hostname mismatch, untrusted root, basic X.509, AIA fetch, OCSP good and revoked, real chains of www.apple.com and the badssl set: identical.  Only revoked.badssl.com differed; first reading was the anchor set (158 vs 290, ISRG Root X2 "missing"): that was wrong, see section 12 (ISRG Root X2 is in our 158; the cause is the Valid database).  Evidence: `Security/tests/e2e/evidence/`.
* New Apple behaviour found (decompiled `TrustURLSessionDelegate fetchNext:context:`, confirmed on the Mac with 6 cases): destinations are sorted into buckets (1 loopback, 2 link-local, 4 RFC 1918, 8 other reserved, for IP literals only; ports other than 80 and 8080 get 0x50, or 0x30 for 81, 591, 8000, 8001, 8008, 8081, 8443, 8888) and skipped when enforced ("skipping SSRF-denied destination for CAIssuerDelegate / OCSPFetchDelegate (buckets 0x..)"); both feature flags were on.  pearOS does the same (`src/trustd/ssrf.c`); this is why the earlier loopback OCSP comparison never reached Apple's trustd.  Host names pass the check; Apple caches issuer fetches by URL and skips a host after repeated timeouts, so the tests use a fresh URL per run and a host name for the servers.  The macOS `openssl ocsp` (LibreSSL) cannot answer Apple's GET request: the servers run on the Linux host.  A root client on macOS got no network fetches; a user client did.
* Not done: pinning DB and the over-the-air Valid database (Apple data; the bundle's snapshot is read since section 12), user/admin trust settings files (Admin.plist, TrustSettings.plist), `trustdFileHelper`, the ISO itself.

## 12. The trust anchors: what macOS 26 has, what we have, what loads them (2026-12-23)
Branches (not merged, no ISO built): Security `feat/trustd-anchors` (from `feat/trustd-iso` 092c7ff), iso `feat/trustd-anchors`, macdeps `feat/trustd-anchors`, docs `docs/trustd-anchors`.

**Where macOS 26.7.2 keeps its trust store** (Mac VM, `Security/tests/e2e/evidence/trust-store-layout-macos-26.7.2.txt`):
* `/System/Library/Security/Certificates.bundle/Contents/Resources` (sealed system volume): `Anchors/<SHA-256>.cer` (290 files), `Anchors.plist` (the anchor table), `EVRoots.plist`, `CertificatePinning.plist`, `TrustedCTLogs*.plist`, `AssetVersion.plist` (VersionNumber 2026062400), `ValidUpdate.plist` (Version 46, Format 3, Generation 7) and `valid.sqlite3` (12 MB snapshot of the Valid database), `certsIndex.data` / `certsTable.data` / `manifest.data`, `TrustStore.html`.
* The over-the-air asset `com.apple.MobileAsset.PKITrustStore` in `/System/Library/AssetsV2/...` (VersionNumber 2024051501) is OLDER than the bundle and has no `Anchors/` folder: trustd uses it only if its version is higher (OTATrustUtilities.m `ShouldInitializeWithTrustStoreAutoAsset`), so on this Mac the bundle is in use.
* `/private/var/protected/trustd/` (`_trustd`): `valid.sqlite3` (75 MB; version 71, updated from `valid.apple.com` every 10800 s), `pinningrules.sqlite3`, `AutoAsset.plist`, `SupplementalsAssets/`.

**How trustd loads it** (Apple's open `trust/trustd/OTATrustUtilities.m`, `SecAnchorCache.m`, `SecCertificateSource.c`): the anchor table is `Anchors.plist`: key = hex SHA-1 of the normalized subject, value = records `{type, oids, sha2, spki-sha2}`; the certificate is read from `Anchors/<sha2>.cer`.  `anchorRecordsPermitttedForPolicy` decides what a record is good for: a policy that does not use constrained anchors (SSL, EAP, IPsec, basic X.509 ...) takes `system` records (no oids, or the policy among the oids); constrained policies take `custom` records whose oids contain the policy; Apple policies take `platform`; `test-*` never (`allowTestAnchors` is false).

**The 290 against our 158, by SHA-256** (`tests/e2e/anchors-compare.py`, listing in `evidence/anchors-mac-26.7.2.txt`):
* All 158 of Apple's open `security_certificates` are on the Mac; no root is only ours.  The 158 are exactly the Mac's `system` set (145 system, 11 system+platform, 2 system+custom).
* The other 132 are NOT general anchors: 119 `custom` (limited to Apple policy OIDs 1.2.840.113635.100.1.108/115/121/122/123/128, which the open sources do not name; mostly EU qualified-web CAs, sub-CAs of QWAC / eIDAS issuers, VMC roots, Google/Android and Apple service roots), 13 `test-*` (Test Apple Platform roots, never used on a production system).  So for TLS the two stores are the same.
* **ISRG Root X2 is not missing**: it is in the open 158 (69729B8E...).  The first report of this gap was wrong.
* Public sources (nothing imported, `PROVENANCE.md`): of the 132, 51 are public (Mozilla/CCADB intermediate reports, MPL-2.0 data, and crt.sh by fingerprint), 28 are listed in the CCADB but no certificate was fetched, 53 are not public (Apple's own test and service roots, others).  A plain copy of the public ones into `Anchors/` would make them trusted for TLS (wider than Apple), because their `custom` type and oids exist only in Apple's `Anchors.plist`.  So they are not put into a repository.

**What the real difference of revoked.badssl.com was.**  The chain is leaf, YE1, Root YE, ISRG Root X2 (Let's Encrypt generation Y).  Configurations run on the lab VM with the same cases (58 lines each, `evidence/`):
| trust store of our trustd | lines different from macOS 26.7.2 |
|---|---|
| open 158 (the image), no Valid data | 11 (revoked.badssl.com only) |
| Mac's 290 + `Anchors.plist` | 11 (the same) |
| Mac's 290 + bundle Valid snapshot (version 46, Oct) | 11 (the snapshot does not know this certificate) |
| open 158 or Mac's 290, + the Mac's current `valid.sqlite3` (version 71) | **0** |
So the revoked answer (-67820, result 6, from the Valid database: CRLite filters and serials) needs the current Valid database; the anchors play no part.  Two new cases with ISRG Root X2 chains (letsencrypt.org, ecc256.badssl.com) are identical on the Mac and on pearOS.

**What was implemented.**
* `Security/src/trustd/anchors.c`: reads `Anchors.plist` when present (records as Apple's; type and policy filter of SecAnchorCache.m, test anchors refused, platform lookups, the apple-anchor dictionary for the XPC call), else one `system` record per file (the open 158, as before).  The e2e results of the 158 did not change (regression run: identical to the earlier evidence).
* `src/trustd/stubs.c`: `SecOTAPKICopyCurrentOTAPKIRef` is no longer NULL; `ValidUpdate.plist` and `valid.sqlite3` of the bundle are the snapshot (Apple's `SecRevocationDb` copies it into the vault: seen in the log, "will copy data from .../valid.sqlite3").
* macdeps `system-resources.sh` brings the Mac's `Certificates.bundle/Contents/Resources` (22 MB) onto the cache disk; iso `wsbsd_macdeps` links those files over the image's open ones (so trustd has 290 + `Anchors.plist` + the Valid snapshot when the disk is there).  Apple files never go into a repository.
* **Absent without the Mac's files** (the product runs without them): the 119 custom anchors (no Apple-policy trust through them), the 13 test anchors (unused anyway), `Anchors.plist` (types of the 158 stay "system", the 11 platform ones are not marked platform), EV roots, pinning, CT logs, and the Valid database (revocation by CRLite/serials: revoked certificates that OCSP does not catch are accepted).
* Tests: `tests/e2e/vm-bundle.sh` (cases with a chosen trust store, runs from a world-readable folder because `_trustd` cannot enter /root, never kills another launchd), `anchors-compare.py`, `REAL_ONLY` in cases.sh; CI checks the scripts and the evidence files.

**Not done / not verified.**  The Valid database update over https from `valid.apple.com` (our `http.c` is http only; this is what would give the current database without the Mac); the asset lists (EV mapping `EVRoots.plist`, distrusted/allow lists, pinning, CT logs) stay stubs; hard-coded Apple anchors (`SecGetAppleTrustAnchors`) are not added; the macdeps and rc.d changes were not run on a real cache disk or inside an ISO (shell syntax only; the same files were tested through `vm-bundle.sh`); the image path of the 290 was tested with a copy of the Mac's files in a VM folder, not from the cache disk mount.


## 13. trustd complete: pinning, EV, CT, Valid update over https, assets, helper (2026-12-23, Security `feat/trustd-full`)
Branches (not merged, no ISO built): Security `feat/trustd-full`, docs `docs/trustd-full`, pearos-skill `skill/trustd-full`.  Rule of this round: use Apple's own Objective-C files as they are
(`upstream/apple-Security/trust/trustd`, compiled by `build.sh` against the open Foundation headers plus our declarations of Foundation API that those headers lack:
`compat/foundation_additions.h`, `compat/nsurlsession_decl.h`, `compat/Foundation/NSXPCConnection*.h`, `compat/tls_types.h`); where a file needs a closed Apple class, a C or Objective-C port
of the same behaviour in `src/trustd/` with the evidence in its header.

### What was compared, and how
The same 103 output lines (`tests/e2e/cases.sh`: local PKI with valid / expired / hostname / untrusted / AIA / OCSP good and revoked, the pinning cases, and public chains evaluated with
the SSL policy, with AIA, with a required OCSP answer and with `-v` = `SecTrustCopyResult` EV / CT / revocation-checked / organization) on macOS 26.7.2 (client as the user, Apple's trustd) and on
pearOS (our trustd under d's launchd, client a job of the same launchd, the Mac's Resources next to it as macdeps puts them on the cache disk): **identical, `diff` empty**
(`tests/e2e/evidence/mac-full-26.7.2.txt` = `pearos-full.txt`; CI compares them).  Runs: `tests/e2e/vm-job.sh` (no other launchd is killed; it repeats the run when another agent's launchd took the bootstrap port).

### Status list
| item | state | evidence |
|---|---|---|
| Valid database over the air, https from valid.apple.com | **done, verified**: the system's `NSURLSession` (TLS 1.2+, gzip/deflate/br, the server judged by our own trustd), `https://valid.apple.com/g7/v<version>`, file `update-current` in the vault, Apple's `SecValidUpdateVerifyAndIngest`.  A vault with the bundle's snapshot (v46) became v71 in 26 s (generation 7, interval 10800, db_version 8, size 72 MB as the Mac's 75 MB); a vault with no snapshot at all (open image) started from version 0 and also reached v71.  Deviation: Apple uses a background session (nsurlsessiond, discretionary, only on power) unless the preference `ValidUpdateBackground` is false: pearOS has no nsurlsessiond, so the ephemeral session (the preference's own code path) is always used | `src/trustd/validupdate.m` (port of the Valid Update half of `SecRevocationNetworking.m`), log lines "update started / finished ... version: 71" |
| pinning rules | **done, verified both ways**: `pinningrules.sqlite3` with Apple's schema (user_version 3, `admin`, `rules`), filled from `CertificatePinning.plist` (or the asset's), queried by policy name then host name with ICU regular expressions (`NSRegularExpression`).  Mac cases: gateway.icloud.com -67612, www.apple.com -67835, -67635 for the badssl / letsencrypt revocation cases: same on pearOS | `src/trustd/pinning.m`, `evidence/pinning-macos-26.7.2.txt`, `mac-full-26.7.2.txt` |
| EV mapping | **done, verified**: `EVRoots.plist` (33 policies) read as OTATrustUtilities.m does; paypal.com, digicert.com, www.apple.com give ExtendedValidation true + organization name on both | `src/trustd/otapki.c` |
| CT log lists, SCT checks | **done, verified**: Apple's `CertificateTransparency.m` compiled as it is, lists from `TrustedCTLogs*.plist` (bundle, or the newer supplementals asset), kill switches and check-in staleness from `OTAPKIContext.plist` as on the Mac; CertificateTransparency true on both for the real chains | `otapki.c`, `compat/tls_types.h` |
| allow lists, revoked / distrusted key lists | code reads `Allowed.plist`, `Blocked.plist`, `GrayListedKeys.plist` exactly as Apple's; **the macOS 26.7.2 bundle has none of them** (Resources listing in `evidence/trust-store-layout-macos-26.7.2.txt`), the lists come with the Valid database; not testable | `otapki.c` |
| hard-coded Apple anchors | **done**: the six roots of `SecCopyBuiltInAppleTrustAnchors` (compiled in from Apple's `SecAppleAnchor.c`) get a platform and a system record and override the table, as `loadBuiltInAppleAnchors` does; no case changed | `anchors.c` |
| `Anchors.plist`, 290 anchors, Valid snapshot of the bundle | done in section 12 | |
| Admin.plist, per-user TrustSettings.plist | **server done, set path not exercisable**: Apple's `SecTrustStoreServer.c/.m` and `SecTrustSettingsServer.c` are in with the variant flags of a Mac (`AllowsKeychain` and `AllowsAnalytics` follow `AllowsFileWrite`; they were false before, which switched trust settings off: "Trust settings not implemented in this environment").  The vault files appear with the Mac's names, sizes and modes: Admin.plist 266 (0666, `trustList {}`, `trustVersion 1`), CARevocation / CTExceptions / TransparentConnectionPins 181, TrustStore.sqlite3 16384, TrustSettings.plist 266, exception_reset_counter 284.  Setting a setting needs an Authorization (authd) dialog: on the Mac itself `SecTrustSettingsSetTrustSettings` from ssh answers -60007 (`tests/tsettings.c`); pearOS has no authd | log "created empty trust settings at .../Admin.plist" |
| trustdFileHelper | **built and started on demand** (Apple's `main.m` + `trustdFileHelper.m`, job = Apple's plist, installed by `install.sh`, checked by `install-check.sh`).  trustd's `FixTrustdFilePermissions` (Apple's `trustdFileLocations.m`, now compiled as it is) reaches it through `NSXPCConnection`; the helper refuses the client because trustd has no code signature with `com.apple.private.trustd.FileHelp`: the same answer Apple's helper gives an unsigned client ("rejecting client ... due to lack of entitlement").  Not done: signing trustd with Apple's `macOS/entitlements.plist` at build time (needs `codesign` on a Mac) and the accepted path | log of `vm-job.sh` |
| trustd asset (PKITrustSupplementals) update | **done, verified against the Mac's files**: catalog `mesu.apple.com/assets/macos/com_apple_MobileAsset_PKITrustSupplementals/...xml` (plist), asset with `_CompatibilityVersion` 2 and a newer `_ContentVersion` (1014), zip from `updates.cdn-apple.com`, SHA-1 measurement checked, `TrustedCTLogs.plist`, `TrustedCTLogs_nonTLS.plist`, `AnalyticsSamplingRates.plist`, `AppleCertificateAuthorities.plist` written (827 / 499 / 9646 / 5399 bytes = the Mac's files), pinning list into the database, `OTAPKIContext.plist` with `MobileAssetContentVersion`, `MobileAssetLastCheckIn`, `MobileAssetLastRequest-...`; first check at start, then every 12 h (`PKITrustSupplementalsUpdatePeriod`, 5 min minimum), other trustds re-read the file when it changes.  **Not done**: the signature of the catalog (`Certificate` + `Signature` of "Asset Manifest Signing": how MobileAsset checks it was not decompiled; https and the measurement protect the download), the SecExperiment asset, kill-switch attributes were not seen in this catalog (the code applies them when present) | `src/trustd/asset.m`, `evidence/mesu-catalog-PKITrustSupplementals.txt` |
| PKITrustStore asset (AutoAsset, the trust store itself) | **not done**: on the Mac it is older (2024051501) than the bundle (2026062400) and is never used (`ShouldInitializeWithTrustStoreAutoAsset`); its catalog is not at the mesu path of the supplementals (404), AutoAsset.framework is closed | |
| analytics / diagnostics hooks | the hooks do not change a result (all `TrustdHealthAnalytics*`, `TrustAnalytics`, `SecNetworkingAnalyticsReport` only report): kept as local no-ops, nothing is sent to Apple (a pearOS decision, no Apple server may receive reports from a pearOS machine); `TAGetAnchorSource`, `TACopySigningIdentifier` are the only ones whose value is read by the policy code, see below | `src/trustd/stubs.c` |
| early anchor expiration | **not done**: the Mac enables it (`FeatureFlags/Domain/Security.plist`: EarlyAnchorExpiration FeatureComplete); it needs `TAGetAnchorSource` (user / admin / system anchor) and the signing identifier of the client, closed TrustAnalytics code, not decompiled; it only matters for a first-party client and an anchor that expires within 60 days.  Flag stays off | `stubs.c` |
| `RemoveOldSystemAnchorSource` | now on as on the Mac (same Security.plist); no case changed | `stubs.c` |
| CRLite, QWAC, `RemoveOldAppleAnchorSource` flags | off.  macOS 26.7.2's trustd contains CRLite (SwiftCRLite.framework, tables `crlitefilters`) newer than the open source tree; the three flags are not in any `FeatureFlags/Domain` plist of the Mac (so they come from compiled defaults); the e2e results with the Mac's Valid database are identical with CRLite off, which is the only evidence | decompile of trustd 26.7.2 (strings `UseCRLite`, `UseCRLiteEnforcement`) |
| root client without network ("observation") | **not reproduced, explained**: on macOS 26.7.2 a root client (system trustd, `_trustd`, pid 222) and a user client (its own trustd) both fetched the AIA issuer (port 8080) and the OCSP answer (port 80) and gave the same results (`evidence/mac-root-client-26.7.2.txt`).  The earlier observation came from the per-URL caches (macOS caches failed and good issuer fetches by URL, separately for the system trustd and each user) and the slow first resolution of a name: a root run made first with a name that was not yet resolvable had cached the failure.  Apple's source has no rule that stops a root client | |
| every other stub of `stubs.c` | what is left there: `SecCRLiteInfoCopyInfo` (CRLite off), `sandbox_init_with_parameters` (darwinator has no Seatbelt), the feature flags, the `TrustdHealthAnalytics*` no-ops, `TAGetAnchorSource` / `TACopySigningIdentifier` / `TAAnchorSourceCopyDescription`, `DisableLocalization`, `SecAutoreleaseInvokeWithPool`, `SecTrustServerGetWorkloop`, the unused ObjC-only `SecOTAPKI*` asset functions (`SecOTASecExperimentGetNewAsset`, `SecOTASecExperimentCopyAsset`) | |

### Behaviour without Apple files (the image alone)
The image has the 158 open roots and no `Certificates.bundle` resources.  What trustd does then (run: `open158`, `evidence/pearos-open-image.txt`, diff against the Mac `evidence/diff-open-image-vs-mac.txt`): no `Anchors.plist` (every file is one system anchor, no custom / platform
types), no `EVRoots.plist` (no EV treatment: ExtendedValidation absent), no bundle CT lists or pinning list; **after the first start the over-the-air paths fill what they can**: the Valid database
(revocation data, from valid.apple.com, ingested in about half a minute), and the supplementals asset (CT logs, Apple CA list, pinning rules).  The data that Apple ships only in the OS image
(EV roots, the 132 further anchors) stay absent unless macdeps brings them from the owner's Mac.  **Measured** (VM, fresh vault, the 158 open roots only, no `Anchors.plist`, no EVRoots, no CT / pinning lists; the first start ran the two over-the-air updates, then the same 103-line case run): pinning database = version 131, 133 rules, user_version 3 (the Mac's own numbers); Valid database version 71, generation 7 (update started at version 0, ingested in 29 s); supplementals asset 1014 installed; **the case output equals macOS 26.7.2 except 6 lines**: ExtendedValidation and OrganizationName of the three EV sites (EV roots are OS-image data: `diff-open-image-vs-mac.txt`).  Before this round the same image failed pinning, CT, revocation by the Valid database and the EV cases.

### What needs the owner
* Signing trustd (and the other Mach-O of the image) with Apple's entitlements on a Mac at build time (the helper's `FileHelp` entitlement, the XPC checks): `codesign` exists only on the Mac; decide whether iso's build does it on the Mac VM.
* The image needs d's `mdnsresponder` job (name resolution for Network.framework / NSURLSession): trustd's https needs it; it is in d main, not yet in the image's job list.
* Whether pearOS may contact Apple's update servers (valid.apple.com, mesu.apple.com, updates.cdn-apple.com) on its own: these are Apple's own distribution points for public trust data, the same files any Mac downloads; no identifier is sent except the user agent `com.apple.trustd/3.0` (Apple's string).  If the owner wants pearOS to use its own mirror instead, the server name is the `ValidUpdateServer` preference and one constant in `asset.m`.

## 14. The whole trust store from Apple's open source (2026-12-24, Security `feat/open-trust-store`)

Correction of sections 12 and 13: the 132 "Mac only" anchors, `Anchors.plist`, the EV roots, the CT log lists and the pinning list are **not** closed data.  apple-oss-distributions/security_certificates publishes
`certificates/{roots,custom,platform,test-*}`, `constraints.json`, `EVRoots.json`, `certificate_transparency/log_list.json` and `Pinning/CertificatePinning.plist`; only `roots` had been imported.
`Security/tools/certbundle.py` (BSD-2-Clause, Python) makes `/System/Library/Security/Certificates.bundle` from them the way Apple's `CertificateTool` does, and `build.sh` uses it, so the image has it by default.

| against macOS 26.7.2's bundle (`tests/certbundle-compare.py`) | ours | Mac | difference |
|---|---|---|---|
| `Anchors/*.cer` | 290 | 290 | none |
| `Anchors.plist` records (normalized subject, type, SHA-256, SPKI, policy OIDs) | 314 | 314 | none |
| `TrustedCTLogs.plist` / `_nonTLS` | 57 / 33 | 57 / 33 | none |
| `EVRoots.plist` (policy, root) pairs | 142 | 144 | the open tag (store 2026040100) is older than the Mac's (2026062400) |
| `CertificatePinning.plist` entries | 52 | 52 | 2 differ, same reason |

Public chains (6 sites, SSL, AIA, required OCSP, EV) with this bundle and no file of a Mac give the lines of macOS 26.7.2, `ExtendedValidation` included (`tests/e2e/evidence/open-bundle-real.txt`): the six EV lines that the image lacked in section 13 are closed.
Not made: `certsTable.data`, `certsIndex.data`, `manifest.data`, `TrustStore.html` (trustd does not read them), the Valid snapshot (fetched over the air).

## 15. User trust settings: the set path works (2026-12-24)

`SecTrustSettingsSetTrustSettings` / `Remove` in the admin domain, then an evaluation of a server certificate of a private CA (`Security/tests/e2e/tsettings-cases.sh`, `tsettings-vm.sh`): with a client that holds the entitlement
`com.apple.private.AuthorizationServices` = [`com.apple.trust-settings.admin`] the lines of pearOS equal those of macOS 26.7.2: not trusted, set 0, **trusted**, remove 0, not trusted (`tests/e2e/evidence/tsettings-admin.txt`).

What the path needs, each found by it failing (all are jobs of the image already):
* **securityd**: Security.framework's client converts the certificate with the CDSA CL module; without `com.apple.SecurityServer` it answers -50 before anything else.
* **authd** (section 13 said pearOS had none) and **powerd**: authd takes a power assertion and waits for ever when `com.apple.PowerManagement.control` has no server.
* **notifyd**: trustd reads the new settings after the notification; without it the certificate stays untrusted.

An unsigned root client gets -60007, as on a Mac with SIP on (the Mac VM, SIP off, takes `config.modify.trust-settings` for root instead: `tsettings-admin-unsigned-mac-sipoff.txt`).
The password window is there since 2026-12-24 (`apps/securityagent`, AUTHD.md section 10): a change of the user domain was authorized with the password in it, `SecTrustSettingsSetTrustSettings` 0 (VM, parts copied over an image; the vault `/private/var/protected/trustd` must be writable).

## 16. Early anchor expiry, catalog signature, SecExperiment (2026-12-25)

* **Early anchor expiry** (section 13 listed it as not done): decompiling trustd of macOS 26.7.2 (x86_64, sha256 `d6b9b7db…ab66`, `FUN_1000390f6`) shows that the check of
  the open source is reached only when the feature flag is on **and `SecIsInternalRelease()`** is true.  On a customer Mac it is false (observed: 0; the flag is 1), so a
  Mac never expires an anchor early.  Keeping it off is the Mac's behaviour.  Differential: a CA with 30 of 400 days left is TRUSTED on both, also for the platform binary
  `/usr/bin/security` on the Mac (`Security/tests/e2e/early-expiry-pki.sh`, `evidence/early-expiry-secexperiment.txt`).  TrustAnalytics (`TAGetAnchorSource`) is only read there and by telemetry.
* **Signature of the asset catalogs** (was not verified).  MobileAssetDaemon (`_MobileAssetVerifyAssetMapSignature`, `_MAHashDictionary`): the catalog without
  `Signature`/`SignatureRSA-SHA256`, `Certificate`/`CertificateChain`, `SigningKey` is hashed (strings with their NUL, integers as 4 bytes for -1..12 else 8, data and booleans
  as bytes; array = H("array") XOR H(element)...; dictionary = H("dictionary") XOR H(H(key)||H(value))...), and that hash is what the RSA PKCS#1 v1.5 signature signs
  (SHA-1, or SHA-256 for the `-SHA256` key).  The certificate is judged by the open `SecPolicyCreateMobileAsset`; the intermediate "Apple iPhone Certification Authority"
  comes from the upstream Security sources.  Both live catalogs verify; a catalog that does not is ignored.
* **SecExperiment asset** (was a stub): downloaded and installed like the supplementals asset (`SupplementalsAssets/SecExperimentAsset/`).  Root client: version 2 and the
  same dictionary on macOS 26.7.2 and pearOS.  Small difference: a user's agent trustd on the Mac has no asset until the system trustd posts its notification; ours reads it from disk.
* **CRLite**: `UseCRLite` is off on the Mac (`_os_feature_enabled_impl` returns 0), so nothing is missing there.
* Public chains: 73 lines equal macOS 26.7.2 run the same hour (with the Mac's `valid.sqlite3` in the vault, as in section 12; the lab VM's own download had not finished).
