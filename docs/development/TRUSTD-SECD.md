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
