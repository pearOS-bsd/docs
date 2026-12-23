# Security.framework of our own

Goal (cache removal, point 9): the `Security.framework` built from Apple's open source (Security-61901.120.67) replaces the one in the shared cache of the Mac.
Repository `Security`, folder `framework/` (in `main`).

**State (2026-12-23, second round): not a replacement yet.**  It builds and links, certificates, trust evaluation and RSA / EC keys answer as the Mac's
for the cases below, and it can NOT be put in place of the cache's (`DYLD_FRAMEWORK_PATH`): 417 of the names that other cached libraries bind are
missing and dyld would stop.  No image uses it.

## Numbers (against macOS 26.7.2, x86_64)
| | count |
|---|---|
| exports of the Mac's framework (`framework/mac-exports-26.7.2.txt`) | 4594 |
| defined by our build | 3196 |
| missing | 1398 |
| names other libraries of the cache bind (`framework/mac-imported-26.7.2.txt`, 642 images) | 1449 |
| of them missing | 417 |
| source files / not compiling | 777 / 67 |

A name that is defined is **not** proof of behaviour; only the cases below are proven.  The full dylib also imports names that the files which do not
compile would define (code signing, `AtomicFile`, ML-KEM / ML-DSA keys), so the whole library does not load on its own either: the tests link only
what a program reaches.

What is left, largest first:
* iCloud Keychain clients (SOS, Octagon, CKKS, sharing, escrow): the client files under `keychain/` are not in the source list.
* SecureTransport and `sec_protocol`: `sslContext.c` / `sslTransport.c` (dyld header clash, `msgtracer_client.h`); `sec_protocol` has no open source.
* Code signing: `AppleFSCompression`, `DiskImages`, `quarantine`, TLE, `MessageSecurity`, `syspolicy` codes, `xpc/connection.h`.
* `corecrypto` still undeclared: ML-KEM, ML-DSA, DH (`ccdh`), ECIES server support (`ccecies`).
* `AtomicFile.cpp`, `TokenLogin.mm` (smart card: `libaks_smartcard`), `SecXPC*` and telemetry utilities.

## Proven (lab VM, darwinator + the Mac's cache)
`framework/test/run.sh` links one program (`framework/test/sfcert.c`) twice, against the Mac's framework and against ours (another install name,
only what the program reaches, dead-stripped), and compares the output.
* Certificates: 9 DER files of the e2e PKI, 121 lines identical (summary, common name, e-mails, serial, normalized issuer / subject, SHA-256,
  SHA-256 of the public key info, subject key id, data round trip, equality, bad input).  `SecAccessControlCreateWithFlags` returns an object.
* Trust, client side, Apple's `trustd` built by us under a private launchd: good chain (TRUSTED, result 4, chain 3), wrong host name (-67602),
  expired leaf (-67818), leaf of an unknown root (-25318): each the same with our client library and with the Mac's.

* Keys (`framework/test/seckey-vm.sh`; `sfkey.c`): with the same RSA 2048 and P-256 keys 36 lines identical (external representations, block sizes,
  PKCS#1 v1.5 signatures byte for byte, ECDH secret, error codes of a wrong message); each framework verifies the other's RSA PKCS#1 / PSS and ECDSA
  signatures and decrypts the other's RSA OAEP / PKCS#1 and ECIES ciphertexts; new RSA 2048 and P-384 keys sign and verify.  This link has only
  `OSX/sec`, utilities and libDER, and the test program itself defines the six ML-KEM / ML-DSA constructors and one class that do not build
  (never called): the CDSA / file keychain half is NOT covered.

Not tested: `SecItem`, `SecKeychain`, `SecCode`, Authorization, CMS, TLS.  Not tested at all: Apple's programs against our framework.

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
| `TKTokenOperation` decapsulate = 1003, operation status 0 / 1, `LACredentialTypeSmartCardPIN` = -3 | `SecCTKKeyCopyOperationResult` (value table), `-[SecCTKKey shouldRetryOperationForRegisteredSmartcard:]` |
| libaks ACL keys `acl prp oa ock od dacl odel oe okd osgn` | the CFString constants `kAKSKey*` in the Mac's Security (lldb) |
| `amfi` constraint result: int code 0..5, 1024 byte message | `SecTaskValidateForLightweightCodeRequirementData` (buffer 0x404, OSStatus table) |
| `ccec` key context: curve pointer, units from offset 16: x, y, z, k | `framework/test/ccprobe.c` against libcorecrypto, P-256 / 384 / 521 |
| no `SystemKeychain` feature flag | `/System/Library/FeatureFlags/Domain/Security.plist` |

## CI
`.github/workflows/security-framework.yml`: FreeBSD build (green), fails when fewer than 3100 of the Mac's names compile or the dylib does not link.
