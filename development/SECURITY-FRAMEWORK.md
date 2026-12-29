# Security.framework of our own

Goal: the `Security.framework` built from Apple's open source (Security-61901.120.67) replaces the one in the shared cache of the Mac.
Repository `Security`, folder `framework/`.

It loads in place of the cache's framework and is the image's default for the programs of the desktop (2026-12-29; `iso` main, not yet in a
built image).  Switch back: `wsbsd_security="mac"` in `pearos.conf`.

## Numbers (against macOS 26.7.2, x86_64)
| | before | now |
|---|---|---|
| exports of the Mac's framework (`framework/mac-exports-26.7.2.txt`) defined | 3196 of 4594 | 4504 of 4594 |
| names other libraries of the cache bind (`framework/mac-imported-26.7.2.txt`), missing | 417 of 1449 | 0 |
| our imports that no image of the cache exports (load failure) | 150 | 0 |
| source files / not compiling | 777 / 67 | 823 / 12 |

A defined name is **not** proof of behaviour.  Part of the 0 is made of names that answer "not available" (below); they are not implementations.

## What answers "not available" (`framework/src/absent.*`, not counted as done)
| part | why | what a caller sees |
|---|---|---|
| `MessageSecurity` shim of `SecCMS` | closed framework | `useMessageSecurityEnabled()` false, the `libsecurity_smime` path is used |
| CoreTrust certificate compression (MFi) | closed | error |
| smart card login (`TokenLogin*`, `TKAddSecureToken`) | needs AppleKeyStore smart card calls | error |
| app translocation (`SecTranslocate*`) | needs sandbox and LaunchServices SPI | nothing is translocated |
| lightweight code requirements, remote signing | AMFI's TLE library, MessageSecurity | every check fails closed |
| SFAnalytics rule classes (`SECSFA*`) | ProtocolBuffer's private reader | `init` gives nil |
| `KCSharing*` classes (password sharing) | no source published | empty classes |

## Proven
Load (`dlopen` `RTLD_NOW`, image list shows our file): Security, Foundation, AppKit, CFNetwork, Network, CoreServices, AuthenticationServices,
NetworkExtension, PassKit, LocalAuthentication, CloudKit, WebKit, SafariCore, FamilyCircleUI, PasswordManagerUI, PassKitCore, CoreIDVShared,
RemoteManagement, KeychainCircle, with `DYLD_FRAMEWORK_PATH`.

`framework/test/diff.c`, one program run with the system's framework and with ours (`DYLD_FRAMEWORK_PATH`), outputs compared, on the Mac (real
daemons; test data in `framework/test/data`, throwaway keys):

| group | result |
|---|---|
| error messages, certificates, trust (5 cases), RSA 2048 / P-256 / P-384 keys, PKCS#12 (3DES and PBES2), file keychain (`SecKeychain*`, `SecItem*`), SecureTransport against `openssl s_server` | identical |
| CMS (sign, encrypt, decode openssl's messages; each framework reads the other's) | identical |
| data protection keychain | identical, but only the unentitled error codes (-34018, -25300): the success path is NOT covered |
| `SecCode` / `SecStaticCode` (system binaries, a text file, requirements) | identical except two keys ours does not add: `ValidationCategory`, `default-designated-lwcr` |
| Authorization | NOT proven: `AuthorizationCreate` gives -60008 with ours from `/tmp`; launchd's log says the XPC service `com.apple.authd` of the framework bundle is not found for that process |

Copies of Apple's `security` (find-certificate, list-keychains, verify-cert, cms -D) and `codesign` (-d, -dvvv, --verify, ad-hoc signing: byte-identical
result) run with our framework with the same output (`--verify` of an app lists nested code in another order).

On darwinator (no login session, so no securityd / trustd / authd): all groups identical except CMS, where Apple's framework crashes and ours returns
an error.

## In place on pearOS
Test machine: the live desktop of `dv26.iso` with cache7, daemons of `Security` main and the dylib of this folder copied in before the first login.

* A framework is replaced with `DYLD_FRAMEWORK_PATH`.  `DYLD_LIBRARY_PATH`, which the other library switches use, does **not** replace it (the
  image list still shows the cache's file).
* Layout: `/usr/local/lib/pear-security/Security.framework/Versions/A/Security`, with `Resources`, `PlugIns`, `XPCServices`, `MachServices`,
  `_CodeSignature` linked to the system's.  `wsbsd_macdeps` writes the folder to `/tmp/big/dyld-framework-path` only when `dyldcheck` run with it
  lists our file (dyld takes the cache's without a word when the file is bad); `macdesktop`, `wsbsd_launchd`, `wsbsd_macstack` export it.
* Login window, Finder, Dock, menu bar, widgets, Notes, System Settings start and draw.
* Authorization through `authd`: `framework` test program `tests/authd/authtest.c`, as root all grants, as a user -60007 without interaction.
* Data protection keychain through `secd`: `tests/kmatrix.c`, signed with `tests/kcycle.entitlements` (`iso/tools/pcodesign.py` can sign), 53 of
  53 lines outside the access-control items equal the Mac's (`tests/kmatrix.expected`).  Items with an access control answer -26276: no `coreauthd`.
* `framework/test/dhenc.c`, one side with the cache's framework and one with ours: `SecDH*` agree on the shared secret;
  `SecCopyEncryptedToServerKey` / `SecCopyDecryptedForServer` work in all four combinations.  The ECIES option word (19) was found with
  `framework/test/eciesprobe.c` in a blob of the cache's framework.

## Not covered
No image has been built with it, so the `iso/build.sh` step has not run as part of an image.  The test machine's desktop scripts predate the other
library switches, so the combination with `wsbsd_libxpc`, `wsbsd_cachelibs` and the system SwiftUI is untested.  Programs not started by the
desktop (a shell over ssh) keep the cache's framework.  The parts above answer "not available"; iCloud Keychain, Gatekeeper and token code have no
test.  `SecTrustEvaluate` through `trustd` hangs on the test machine the same way with both frameworks.

## A trap found
`clang -w` also silences "call to undeclared function": the call returns int and a pointer loses its upper half.  `SecTrustEvaluate` crashed so when
`trustd` was not there (`xpc_connection_copy_invalidation_reason`).  `build.sh` now passes `-Werror=implicit-function-declaration`.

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
| `ECDSA` of the CSSM path is CryptKit's (`CRYPTKIT_CSP_ENABLE`), asserts are off in release | `SecKeyCreateRandomKey` of an EC key, `CMSDecoderFinalizeMessage` after a failed update: same answers as the Mac only with these |
| no `SystemKeychain` feature flag | `/System/Library/FeatureFlags/Domain/Security.plist` |

## CI
`.github/workflows/security-framework.yml`: FreeBSD build; fails when fewer than 4500 of the Mac's names compile, a bound name is missing or the dylib does not
link.  The differential test needs the Mac or the lab VM.
