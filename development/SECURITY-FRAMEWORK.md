# Security.framework of our own

Goal (cache removal, point 9): the `Security.framework` built from Apple's open source (Security-61901.120.67) replaces the one in the shared cache of the Mac.
Repository `Security`, branch `feat/security-framework`, folder `framework/`.

**State (2026-12-23): not a replacement yet.**  It builds and links, certificates and trust evaluation answer as the Mac's for the cases below, and it can
NOT be put in place of the cache's (`DYLD_FRAMEWORK_PATH`): 657 of the names that other cached libraries bind are missing and dyld would stop.  No
image uses it.

## Numbers (against macOS 26.7.2, x86_64)
| | count |
|---|---|
| exports of the Mac's framework (`framework/mac-exports-26.7.2.txt`) | 4594 |
| defined by our build | 2733 |
| missing | 1861 |
| names other libraries of the cache bind (`framework/mac-imported-26.7.2.txt`, 642 images) | 1449 |
| of them missing | 657 |
| source files compiled / not compiling | 669 / 107 |

A name that is defined is **not** proof of behaviour; only the names in the tests below are proven.  Some files that define names compile against
declarations of ours whose values were not checked at run time.

Missing names by area (second column: how many another cached library binds):

| area | missing | bound by the cache |
|---|---|---|
| iCloud Keychain clients (SOS, Octagon, CKKS, sharing, escrow) | 597 | 87 |
| SecureTransport and `sec_protocol` | 333 | 192 |
| keys (`SecKey`) | 199 | 121 |
| CSSM | 167 | 67 |
| code signing, assessment, translocation | 127 | 41 |
| keychain, identities, import / export | 85 | 42 |
| certificates, trust, CMS | 33 | 20 |
| `SecTask` | 15 | 11 |
| transforms | 2 | 0 |
| other | 303 | 76 |

Why they are missing:
* `corecrypto` headers that are not open (`ccec25519`, `ccec448`, `ccdh`, `ccrsa_priv`, `ccecies`, `ccpbkdf2`, `cckem`, `ccmldsa`, `ccmd5`,
  `ccec_priv`, `ccder_decode_eckey`): `SecKey*`, RSA, EC, DH.  Apple publishes corecrypto only under an evaluation licence: our own declarations are
  needed, checked against the Mac by differential tests.  This is the next step (keys and signing).
* Closed headers not yet declared: `CryptoTokenKit_Private` (`SecItem.m`), `AppleFSCompression`, `DiskImages`, `quarantine` (code signing),
  `msgtracer_client` and the dyld header clash (SecureTransport), `ocspd` MIG headers, `libaks` ACL constants.
* SOS / Octagon / CKKS / sharing: the client files under `keychain/` are not in the source list yet.
* Parts that have no open source at all (`sec_protocol` / boringssl glue among them) must be written from the Mac's behaviour.

## Proven (lab VM, darwinator + the Mac's cache)
`framework/test/run.sh` links one program (`framework/test/sfcert.c`) twice, against the Mac's framework and against ours (another install name,
only what the program reaches, dead-stripped), and compares the output.
* Certificates: 9 DER files of the e2e PKI, 121 lines identical (summary, common name, e-mails, serial, normalized issuer / subject, SHA-256,
  SHA-256 of the public key info, subject key id, data round trip, equality, bad input).  `SecAccessControlCreateWithFlags` returns an object.
* Trust, client side, Apple's `trustd` built by us under a private launchd: good chain (TRUSTED, result 4, chain 3), wrong host name (-67602),
  expired leaf (-67818), leaf of an unknown root (-25318): each the same with our client library and with the Mac's.

Not tested: `SecItem`, `SecKeychain`, keys and signing, `SecCode`, Authorization, CMS, TLS.  Not tested at all: Apple's programs against our framework.

## What replacing the cache's framework implies
642 images of the cache bind `Security`; most missing names are bound by CFNetwork (114), Network (75), SecurityFoundation (69), EAP8021X (53),
NetworkExtension (48), libboringssl (46), CoreCDP (45), DiskImages (43), CryptoTokenKit (40).  Those include private SPI, so "the public API is
there" is not enough: all 1449 bound names must exist with Apple's ABI (the CF types are shared: a `SecCertificateRef` or `SecKeyRef` made by our
library is read by theirs), before the framework can be loaded in place.  Until then no process can run with it instead of Apple's.

## How it is built
Apple's tree has no Xcode project, so `framework/sources.sh` takes the sources by folder and `framework/build.sh` compiles them in the two worlds
Apple has: `OSX/sec` (iOS code: `SEC_IOS_ON_OSX`, `SECITEM_SHIM_OSX`, iOS header symlinks) and `libsecurity_*` (macOS headers).  `framework/link.sh`
exports the Mac's names that exist and writes `missing.txt`.  Upstream stays unmodified; the changes beside it:
* the libDER `subjectPubKey` item (a generated copy of `DER_CertCrl.c`): the published libDER saves the whole DER, today's code reads the content;
* OIDs that the published libDER lacks (`framework/src/oids.c`);
* declarations for closed headers (`framework/compat/`).

## Evidence taken from the Mac
| fact | how |
|---|---|
| `kLAOptionAuthenticationReason` = 2, `kLAOptionCallerName` = 1021, `kLAOptionNotInteractive` = 1000 | `disassemble -n SecItemAuthDoQuery` (lldb, a process with Security loaded): the constants passed to `CFNumberCreate` after the reads of `u_OpPrompt`, `u_CallerName`, `u_AuthUIF` |
| ACL constraint names `cpo`, `cup`, `cbio`, `ckon`, `cwtch`, `pbioc`, `pbioh`, `pkofn`, `DeviceOwnerAuthentication` | the CFString references in `SecAccessConstraintCreate*`, `SecAccessControlCreateWithFlags` |
| OID bytes (Ed25519, Ed448, OCSP no-check, QC statements, SHAKE256) | `memory read` of the `DERItem` symbols of the Mac's Security |
| no `SystemKeychain` feature flag | `/System/Library/FeatureFlags/Domain/Security.plist` |

## CI
`.github/workflows/security-framework.yml`: FreeBSD build, fails when fewer than 2700 of the Mac's names compile or the dylib does not link.
