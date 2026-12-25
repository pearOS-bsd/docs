# securityd: the file keychains (`com.apple.SecurityServer`)

Apple's `securityd`, built from Apple's source on FreeBSD, runs under darwinator and serves Apple's
`Security.framework` from the shared cache. `tests/{kclegacy,syskc,kcfull}.c` give the same lines on macOS 26.7.2 and on
pearOS. The data protection keychain (`SecItem*`) is another daemon: [SECURITYD.md](SECURITYD.md).

## What it is on the Mac

* Job `com.apple.securityd`: Mach service `com.apple.SecurityServer` (`ResetAtClose`), `/usr/sbin/securityd -i`,
  `RunAtLoad`, `__CFPREFERENCES_AVOID_DAEMON=1`, `SECURITY_CSP_PAGE_ISOLATE_ALLOCATIONS=1`. It speaks the MIG protocol
  `ucsp` (`OSX/libsecurityd/mig/ucsp.defs`).
* Of its 505 imports only 81 come from Security.framework (CSSM, MDS, SecCode, `checkpw`); the `Security::` C++ classes
  are linked into securityd itself. So it is built from source.
* macOS 26 has no tokend support in securityd (no `PCSCMonitor`, `TokenDaemon`, `TokenCache` or `Reader`; the sandbox
  profile lets it exec a tokend only with `LEGACY_TOKENS_ENABLED=YES`, and it enters the profile with `NO`). Smart cards
  go through CryptoTokenKit.
* The feature flag `ProtectLoginKeychainWithDP` is on.

## Source and build

`upstream/apple-Security` (tag `Security-61901.120.67`; the Mac has 61901.160.44, not published): `securityd/`, `cssm/`,
`OSX/libsecurityd`, `OSX/libsecurity_*`; `upstream/openbsm` for two headers. `securityd/fetch-sources.sh` and
`securityd/build.sh` compile it (clang++ for `x86_64-apple-macosx14.0`, `ld64.lld`, flat namespace).
`tests/symcheck-sd.c` checks that every undefined symbol exists in the system libraries. `build.sh` reuses an object
that exists: after changing a file of `src/securityd` delete its `.o` or set `FORCE=1`. Header gaps are filled in
`securityd/compat/`.

## What works

* `SecKeychain*`: create, add, find, lock, unlock (wrong password -25293), delete, search lists, `SecKeychainLogin`,
  8 processes adding to one keychain at once (40 of 40 items).
* A keychain made by the Mac opens and unlocks with our securityd, and one made by ours opens on the Mac.
* Item ACLs, including code-signed subjects (`CS verify passed`, `-67050`) and the prompts: in a user session the
  Allow / Deny / Always Allow window and the unlock window appear (`apps/securityagent`, [AUTHD.md](AUTHD.md)). Deny
  gives -128, Always Allow is remembered, a wrong password asks again. New keychain and change password windows work.
  Without graphic access (`-i` job, ssh) the answer is -25308, as on a Mac. The windows need `SecurityInterface`
  resources from the Mac (macdeps) and AppKit's `StandardKeyBinding.dict`.
* The system keychain. Apple's `systemkeychain` (`security_systemkeychain-55214.100.2`) is built by
  `securityd/build.sh`; the job `com.apple.systemkeychain` runs `systemkeychain -C` when
  `/Library/Keychains/System.keychain` is missing. Modes as on the Mac: `System.keychain` 0644, `/var/db/SystemKey`
  48 bytes 0400. `tests/syskc.c` gives the Mac's lines.
* `_SecProtectLoginKeychainWithDP` reads the feature flag, and securityd checks the passphrase of a `login.keychain`
  against the user's key bag, as the Mac's build does (the published tag returns true). `/var/db/SystemKeys/<hex salt>`
  has the Mac's format.
* Routine 1106 is `changeDbPassphraseAndReturnHandle(db, salt, passphrase) -> handle` as in the Mac's build (it changed
  after tag 120.67).

## Files and parts of ours

| part | what |
|---|---|
| `src/securityd/keybag.c` | the `kb_*` calls over libaks and the AppleKeyStore kernel service; bag in `~/Library/Keychains/<host uuid>/user.kb`; `kb_wrap_key` answers `KB_Unsupported` as Apple's. applekeystored itself is not made. The stash is a root-only file |
| `src/stasher/KeychainStasher.m` | `com.apple.security.KeychainStasher`, written from the decompiled agent; needs entitlement `com.apple.private.securityd.stash-agent-client`. Built and installed, never run end to end |
| `csparser/` | `Security.framework/Versions/A/PlugIns/csparser.bundle`, the code requirement parser, built from Apple's source and ANTLR 2.7.7. Without it `SecRequirementCreateWithString` answers -50 and securityd aborts on a new item. 1690 requirement strings give Apple's blobs and errors (`tests/csparser`) |

## Stubs

| stub | Mac | here |
|---|---|---|
| sandbox (`compat/sandbox.h`) | enters `com.apple.securityd` | success, no profile |
| power (`powerwatch.cpp`) | IOKit root domain | inert, so no lock on sleep ([IOKit `POWER.md`](https://github.com/pearOS-bsd/IOKit)) |
| audit sessions | `au_sdev_open` | fails; sessions are made on first use, one per user |
| tokend client (`tdclient.cpp`) | cannot start a tokend | "function not available" |
| CoreAnalytics | sends events | dropped |
| dtrace probes | dtrace | empty macros |

## What the system must provide

* sysctl `security.mac.sandbox.sentinel` (darwinator): libsystem_sandbox's `_amkrtemp` reads it; without it
  `SecKeychainCreate` answers -25294.
* `vm_deallocate(0, 0)` and deallocating `MACH_PORT_NULL` succeed, as on XNU (libsecurityd does both).
* Writable `/private/var/db` (`mds` 1777, `keybags` 755, `SystemKeys` 700), `/private/var/protected` and
  `/Library/Keychains`. On a read-only root `wsbsd_overlay` puts them in memory (`iso/test/live-keychains.sh`); without
  that securityd dies with SIGSEGV.
* The MDS data of Security.framework (`mdsDirectory.db`, `mdsObject.db`, `*.mds`, `*.mdsinfo`), brought from the Mac by
  macdeps `framework-resources.sh`. Without them securityd aborts in `Server::loadCssm`.
  `/private/var/db/mds/system` is not needed (the Mac has none).
* Under our launchd the daemon takes its parent named `launchd` as process 1 (`compat/pearos_ppid.h`), so it does not
  fork.

## Test

`tests/securityd-run.sh` runs the job under a private launchd. CI (`.github/workflows/securityd.yml`) checks that the
build works on a fresh tree.

## Not done

Lock on sleep, the sandbox profile, the KeychainStasher run, the socket-activated system keychain check of the Mac
(`/var/run/systemkeychaincheck.socket`; our launchd has no socket activation), opening a Mac's `System.keychain` with its
`SystemKey`, a test on a booted image of the current build.
