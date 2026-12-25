# trustd (certificate trust)

Apple's `trustd` (`trust/trustd` of `upstream/apple-Security`, APSL 2.0, unmodified, in the `Security` repository) is
built as Mach-O on FreeBSD with no Mac. Apple's `Security.framework` from the shared cache talks to it unchanged. Where a
file needs a closed Apple class, a C or Objective-C port of the same behaviour is in `src/trustd/`, with the evidence in
its header. secd and securityd: [SECURITYD.md](SECURITYD.md), [SECURITYD-LEGACY.md](SECURITYD-LEGACY.md).

## In the image

`iso/build.sh` builds trustd with `Security/build.sh`; `install.sh` puts `/usr/libexec/trustd`,
`trustdFileHelper`, the certificate bundle and Apple's job plists in place. Account `_trustd` 282 (`/var/empty`,
`/usr/bin/false`). Data vault as on a Mac: `/private/var/protected` root 755, `trustd` `_trustd` 755, `trustd/private`
root 777, `private/<UUID>` 0700 per user (paths follow `trustdFileLocations.m`). The agent `com.apple.trustd.agent`
runs as the user, the daemon `com.apple.trustd` as `_trustd`, on demand. `tests/install-check.sh` runs in the build.

A client in the system context (uid 0, or launchd manager name System or LoginWindow) asks `com.apple.trustd`; every
other one asks `com.apple.trustd.agent`. Never run the agent as root in the folders of the system trustd: both open
the Valid database.

## Trust store

`Security/tools/certbundle.py` makes `/System/Library/Security/Certificates.bundle` from
apple-oss-distributions/security_certificates (`certificates/{roots,custom,platform,test-*}`, `constraints.json`,
`EVRoots.json`, `certificate_transparency/log_list.json`, `Pinning/CertificatePinning.plist`), the way Apple's
`CertificateTool` does, so the image needs no file of a Mac.

| against the bundle of macOS 26.7.2 (`tests/certbundle-compare.py`) | ours | Mac |
|---|---|---|
| `Anchors/*.cer` | 290 | 290 |
| `Anchors.plist` records | 314 | 314 |
| `TrustedCTLogs.plist` / `_nonTLS` | 57 / 33 | 57 / 33 |
| `EVRoots.plist` (policy, root) pairs | 142 | 144 (the published tag is older) |
| `CertificatePinning.plist` entries | 52 | 52, 2 differ for the same reason |

`certsTable.data`, `certsIndex.data`, `manifest.data`, `TrustStore.html` (trustd does not read them) and the Valid
snapshot are not made. With a Mac cache disk, `wsbsd_macdeps` links the Mac's bundle files over ours.

How trustd reads it (`OTATrustUtilities.m`, `SecAnchorCache.m`): `Anchors.plist` maps the hex SHA-1 of the normalized
subject to records `{type, oids, sha2, spki-sha2}`; the certificate is `Anchors/<sha2>.cer`. A policy without
constrained anchors (SSL, EAP, IPsec, basic X.509) takes `system` records; constrained policies take `custom` records
whose oids name the policy; Apple policies take `platform`; `test-*` anchors are never used. The six built-in Apple
roots of `SecAppleAnchor.c` override the table. On a Mac, 158 anchors are `system`, 119 are `custom` (Apple policy
OIDs) and 13 are `test-*`. `src/trustd/anchors.c` implements this.

The over-the-air asset `com.apple.MobileAsset.PKITrustStore` is used by Apple only when newer than the bundle
(`ShouldInitializeWithTrustStoreAutoAsset`); on 26.7.2 it is older, and pearOS does not fetch it.

## Over-the-air data

| data | how | notes |
|---|---|---|
| Valid database (revocation by CRLite filters and serials) | `src/trustd/validupdate.m`: `NSURLSession` to `https://valid.apple.com/g7/v<version>`, ingested by Apple's `SecValidUpdateVerifyAndIngest` into `valid.sqlite3` in the vault; interval 10800 s | Apple uses a background session (nsurlsessiond); pearOS uses the ephemeral one (the `ValidUpdateBackground` = false path). From an empty vault it reaches the current version in about half a minute |
| `PKITrustSupplementals` asset (CT logs, Apple CA list, pinning rules) | `src/trustd/asset.m`: catalog on `mesu.apple.com`, zip from `updates.cdn-apple.com`, `_CompatibilityVersion` 2, newer `_ContentVersion`, SHA-1 checked; first at start, then every 12 h | files identical to the Mac's |
| `SecExperiment` asset | same code, `SupplementalsAssets/SecExperimentAsset/` | same dictionary as macOS. A user's agent reads it from disk; the Mac's waits for a notification |

The catalog signature is checked as MobileAssetDaemon does it: the catalog without `Signature`/`SignatureRSA-SHA256`,
`Certificate`/`CertificateChain` and `SigningKey` is hashed (strings with their NUL; integers 4 bytes for -1 to 12,
else 8; array = H("array") XOR H(element)...; dictionary = H("dictionary") XOR H(H(key)||H(value))...), and the RSA
PKCS#1 v1.5 signature signs that hash. The certificate is judged by `SecPolicyCreateMobileAsset`. A catalog that does
not verify is ignored.

These servers are Apple's public distribution points for trust data; only the user agent `com.apple.trustd/3.0` is sent.
The server name is the preference `ValidUpdateServer` and one constant in `asset.m`.

## What behaves as on macOS 26.7.2

`tests/e2e/cases.sh` (local PKI: valid, expired, wrong host name, untrusted root, AIA, OCSP good and revoked, pinning;
public chains with SSL policy, AIA, required OCSP, and `SecTrustCopyResult` EV, CT, revocation-checked, organization)
gives the same output as the Mac (`tests/e2e/evidence/mac-full-26.7.2.txt`; CI compares).

* **Revocation.** `ocspfetch.c` follows Apple's delegate: at most 10 responder entries and 3 requests, http only, GET
  below 256 bytes of URL else POST (RFC 5019), 3 s per request, cache time from max-age (1 h to 7 days, default 1 day),
  a host that timed out twice is skipped for a minute. No https, redirects or proxies. An unreachable responder with a
  required answer gives -67635, with Apple's text "certificates do not meet pinning requirements". CRL files are not
  fetched (Apple's trustd does not either).
* **CA issuer (AIA) fetch.** `caissuer.c`: cache first, at most 10 entries and 3 requests, http only, DER, CMS
  certs-only or PEM.
* **SSRF filter.** Apple sorts destinations into buckets (1 loopback, 2 link-local, 4 RFC 1918, 8 other reserved, for IP
  literals; ports other than 80 and 8080 add 0x50, or 0x30 for 81, 591, 8000, 8001, 8008, 8081, 8443, 8888) and skips
  them ("skipping SSRF-denied destination"). `ssrf.c` does the same. Tests therefore use host names and a fresh URL per
  run; macOS `openssl ocsp` (LibreSSL) cannot answer Apple's GET request.
* **Pinning.** `pinning.m`: `pinningrules.sqlite3` with Apple's schema (user_version 3), queried by policy name and host
  name with ICU regular expressions.
* **EV and CT.** `EVRoots.plist` as `OTATrustUtilities.m`; Apple's `CertificateTransparency.m` unchanged.
* **Allow and block lists** (`Allowed.plist`, `Blocked.plist`, `GrayListedKeys.plist`) are read as Apple's; the 26.7.2
  bundle has none, so this is not testable.
* **Trust settings.** `SecTrustSettingsSetTrustSettings` / `Remove` in the admin and user domain work with a client that
  has `com.apple.private.AuthorizationServices` = [`com.apple.trust-settings.admin`] or through the password window
  ([AUTHD.md](AUTHD.md)); an unsigned root client gets -60007. The vault files have the Mac's names and modes
  (`Admin.plist`, `TrustSettings.plist`, `TrustStore.sqlite3`, ...). The path needs securityd (certificate conversion,
  else -50), authd and powerd (authd waits for `com.apple.PowerManagement.control`) and notifyd.
* **Early anchor expiry** is off: trustd 26.7.2 applies it only when `SecIsInternalRelease()` is true, which is false on
  a customer Mac. A CA with 30 of 400 days left is trusted on both.
* **Flags.** `RemoveOldSystemAnchorSource` on, as on the Mac. CRLite, QWAC and `RemoveOldAppleAnchorSource` off
  (`UseCRLite` returns 0 on the Mac).

## Not done

* Analytics hooks are local no-ops (they change no result, and nothing is sent).
* `trustdFileHelper` starts on demand and refuses trustd, which is not signed with
  `com.apple.private.trustd.FileHelp`; the accepted path is not verified. `iso/build.sh` signs trustd with the
  entitlements of `iso/entitlements` (`pcodesign.py`), and whether that covers the helper has not been checked.
* `sandbox_init_with_parameters` succeeds without a sandbox.
* The `PKITrustStore` asset.
* Network.framework needs the `mdnsresponder` job for host names (the image builds it). `http.c` falls back to
  `/etc/hosts` and `/etc/resolv.conf`.

## darwinator: SQLite locks

The Mac's SQLite waits for the WAL write lock with `fcntl(F_OFD_SETLKWTIMEOUT)` (93, `struct flocktimeout`). A kernel
that answers `EINVAL` makes the second write transaction of every connection fail as "database is locked". darwinator
must implement commands 10 and 93; `src/trustd/sqlite_compat.c` also polls in the daemon for kernels without them. OFD
locks are mapped to POSIX locks of the process (FreeBSD 14.5 has no OFD locks), so two connections of one process do not
exclude each other in the kernel. Test: `tests/sqlbusy.c`.

## Test

```sh
sh build.sh out && sh tests/build.sh out
sh tests/revocation/vm.sh /path/launchd $PWD/out /work/dir      # root, darwinator, shared cache
sh tests/agent.sh /path/launchd $PWD/out /var/tmp/agent501 501  # the agent as a user
sh tests/caissuer.sh /path/launchd $PWD/out /var/tmp/aia
sh tests/e2e/vm-job.sh                                          # the comparison cases
```

The test launchd passes at most 6 arguments, and the Security client keeps a dead connection if it asked before the
daemon checked in: start the daemon with `RunAtLoad` and wait.
