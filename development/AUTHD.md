# authd: the authorization daemon (2026-12-23)

Goal: `AuthorizationCreate`, `AuthorizationCopyRights`, `AuthorizationRightGet/Set/Remove` of Apple's own Security.framework work on pearOS the way they work on macOS 26.7.2, and `com.apple.secinitd.fileoperations` (symlink, replace file, set attributes of a sandboxed installer) reaches its success path.  Without `com.apple.authd` every one of these calls failed (`-60008`), and secinitd's file operations answered `Authorization failure.` always.

Branches (all `feat/authd` unless noted): `Security` (build, job, install, tests, CI), `d` (secinitd fix), `iso` (build.sh, entitlements), `darwinator` (`feat/authd-audit-session`: the audit session owner), `docs` (this page), `pearos-skill` (STATE).

## 1. What it is, on the Mac

`/System/Library/Frameworks/Security.framework/Versions/A/XPCServices/authd.xpc` (bundle id `com.apple.authd`, `XPCService ServiceType System`: one instance, root, started by launchd at the first look-up of `com.apple.authd`).  Version 61901.160.44.702.12 on macOS 26.7.2 (25G325, read from its Info.plist on the Mac VM).  Apple's source is open: `Security-61901.120.67`, folder `OSX/authd` (APSL 2.0), copied unmodified to `Security/upstream/apple-Security/OSX/authd` (PROVENANCE.md).  The Mac's program has 13 dependent libraries (Foundation, CoreFoundation, Security, libsqlite3, libbsm, IOKit, OpenDirectory, CoreAnalytics, SoftLinking, PlatformSSOCore and libEndpointSecuritySystem weak); its entitlements (read with `codesign -d --entitlements` on the Mac) are in `iso/entitlements/authd.plist` and are put on the program by `iso/tools/pcodesign.py`.

Clients: Security.framework's `Authorization*` calls send XPC messages to `com.apple.authd` (`AUTHORIZATION_SETUP`, `_CREATE`, `_COPY_RIGHTS`, `_MAKE_EXTERNAL_FORM`, `_RIGHT_GET`, ...).  Apple's client library is used as it is (from the Mac, until Security.framework is ours); the server is Apple's source built for pearOS, so the wire is the same by construction.

## 2. Build on pearOS (Security repository)

`build-authd.sh` (after `build.sh`, which makes the header tree): compiles Apple's `.c` and `.m` files with the flags of `build-secd.sh` and links one Mach-O (`ld64.lld`, `-undefined dynamic_lookup`, Foundation, CoreFoundation, Security, libsqlite3, libobjc, libbsm stubs), like secd and trustd.  Only one file is ours: `src/authd/prelogin.m`, the part of `PreloginUserDb.m` that authd needs; Apple's file reads the FileVault pre-login database of the APFS Preboot volume (DiskManagement, APFS, AppleKeyStore), pearOS has no APFS volume and no FileVault, so the four entry points keep their signatures and answer "unable to read db" (errAuthorizationInternal) as a Mac without the volume does.  The rest of what the Mac's SDK has and the open header tree does not (`compat/authd/*`: sqlite truncate file control, CoreAnalytics, LocalAuthentication, ES submit, IOKit power, bsm audit sessions, opendirectory) is declared in `compat/authd`, our headers, BSD-2-Clause.  Smaller additions to `compat/{libproc,sandbox,sqlite3_private,xpc/private}.h` and `LAPrivateDefines.h` (looked up at run time with `dlopen`, as the Mac's weak link).

Installed by `install.sh`: `/usr/libexec/authd`, `/System/Library/Security/authorization.plist` (Apple's file of the open source), job `com.apple.authd` (`launchd/com.apple.authd.plist`: Mach service `com.apple.authd`, `XPCService`, root, no `RunAtLoad`, stderr to `/var/log/authd.log` like Apple's asl rule).  `tests/install-check.sh` checks the files and the job; `iso/build.sh` builds it (`build-authd.sh`), installs it with the other Security programs, signs it with the Mac's entitlements.

## 3. The database

authd makes `/var/db/auth.db` (the Mac's path and schema) at the first start from `/System/Library/Security/authorization.plist`.  Checked against the Mac's own `/var/db/auth.db` (macOS 26.7.2, read with `sqlite3` after `sudo cp`: tables `rules`, `delegates_map`, `mechanisms`, `mechanisms_map`, `prompts`, `buttons`, `config`, `rules_history`, the same `CREATE TABLE` text):

| item | Mac | pearOS |
|---|---|---|
| `/System/Library/Security/authorization.plist` | 149 rights + 55 rules | the same file (all 204 entries equal) |
| rows of `rules` | 205 | 205 |
| mechanisms (`mechanisms_map` joined) | 60 | 60, identical |
| delegates | 162 | 156 + 1 test right; the 7 missing are the two rows below |
| differences | `com.apple.wifi` (added at run time by airportd's `AuthorizationRightSet`) and `system.privilege.taskport.debug` (class rule with `is-admin` / `authenticate-developer`: set by `DevToolsSecurity -enable` on that VM; the plist has it as `_developer` group) | none other |

The values are facts of the Mac's file, not our design.

## 4. Verified both ways with Apple's real client

`tests/authd/authtest.c`: the same source built on the Mac VM and as a Mach-O on pearOS; one line per call; output of the Mac in `ev/mac-root.txt`, `ev/mac-user.txt` (`sh tests/authd/run.sh LAUNCHD OUTDIR WORKDIR USER`, `compare.sh`).  Run on a private pearOS VM (darwinator with the change of section 6, Apple's Security.framework from the cache, our launchd with the job, our authd), as root and as the user `alex` (501):

| call | root, Mac | root, pearOS | user, Mac | user, pearOS |
|---|---|---|---|---|
| `AuthorizationCreate` | 0 | 0 | 0 | 0 |
| `CopyRights system.preferences` ExtendRights, no interaction | 0, 1 right | same | -60007 | same |
| `CopyRights` ExtendRights + PreAuthorize | 0 | same | -60007 | same |
| unknown right, no interaction / defaults | -60007 / -60005 | same | -60007 / -60005 | same |
| `RightGet system.preferences`, `system.privilege.admin` (keys) | 0, `allow-root authenticate-user class comment created group modified session-owner shared timeout tries version` | same | same | same |
| `RightGet` a new right | -60005 | same | -60005 | same |
| `RightSet` (class allow) | 0 | 0 | -60007 | -60007 |
| `RightGet` after set (keys) | `class created default-prompt modified rule version` | same | -60005 | -60005 |
| `CopyRights` the new allow right | 0 | 0 | -60007 | -60007 |
| `RightRemove`, `RightGet` after | 0, -60005 | same | 0, -60005 | same |
| `MakeExternalForm`, `CreateFromExternalForm`, `CopyInfo`, `Free` x2 | 0 | 0 | 0 | 0 |

The two outputs are byte for byte equal (`diff` empty) for root and for the user.  The user's -60007 is the rule `authenticate-admin` that needs an answer: without `kAuthorizationFlagInteractionAllowed` authd cannot ask (`errAuthorizationInteractionNotAllowed`), as on the Mac over ssh.

### secinitd file operations

`d/darwin/secinitd` `fileoperations` (root job) with authd behind it.  `tests/authd/fileop.c` makes an authorization with Apple's `AuthorizationCreate` + `MakeExternalForm`, signs itself with `com.apple.developer.security.privileged-file-operations` (pcodesign), asks the service to set the mode of a file (type 3): root, default rules: `-60007 Authorization failure.` (the right `com.apple.app-sandbox.set-attributes` is `authenticate-admin-nonshared`); user: the same; root after `AuthorizationRightSet(right, "allow")`: `FILEOP_REPLY_OSSTATUS 0`, the mode of the file changes 644 -> 640, the right is put back.  The reply keys are those of Apple's service.  Found on the way and fixed in `d`: secinitd read `struct stat` with the plain `lstat` symbol of libSystem (the old 32 bit inode layout; its mode offset is another), so every target was "not a regular file"; now `lstat$INODE64`.  Apple's own service cannot be compared on the success path (it closes the connection of an ad hoc signed client that claims the entitlement, see SECINITD.md).

## 5. Session owner and the audit session

authd decides `session-owner` / `is-root` rules from the owner of the audit session: it asks `auditon(A_GETSINFO_ADDR)` with the session id of the client.  On the Mac an ssh session of the user 501 is `auid 501, asid 101064` (measured with `getaudit_addr` and `auditon`, `tests`: a probe built on the Mac VM).  darwinator had no `auditon`: syscall 351 (`SYS_auditon` in the SDK's `sys/syscall.h`; 350 is `audit`) was registered as `audit_session_join` and returned the session id as a result, so authd saw "failed to get session info", `auid 0`, and every client was the owner of a session of root: a user could change the rights database.  Fixed in darwinator `feat/authd-audit-session`: 351 is `auditon` (A_GETSINFO_ADDR fills `ai_auid`: the user of the session `100000 + uid`, `AU_DEFAUDITID` for root's session; other commands keep the old answer), 429 is `audit_session_join`, `getaudit_addr`, `getauid`, the audit token of a task and the trailer of messages carry the same auid.  Test `tests/c/auditsession.c` (as root and as any user).

## 6. What is not done (open items, with the reason)

| item | state |
|---|---|
| Authentication with a password (`authenticate-admin` with `kAuthorizationEnvironmentUsername/Password`) | NOT working: authd calls `checkpw`, which is PAM (stack `checkpw`, Apple's `pam_opendirectory.so` -> OpenDirectory.framework -> opendirectoryd); pearOS has no such PAM module, `checkpw()` returns -3 and the call answers -60008 (Mac: wrong password -60005, right password 0; the three results are in `tests/authd/authcred.c`, Mac output: `AuthorizationCreate 0`, no credentials -60007, wrong password -60005, the password 0, again without credentials 0, from the external form 0).  Needs a PAM module for the accounts of pearOS (FreeBSD master.passwd hashes) or password verification in our opendirectoryd with the same OD wire |
| SecurityAgent (`com.apple.security.agent`) and `authorizationhost` (`com.apple.security.authhost`) | not present: authd's mechanisms (`builtin:authenticate`, the sheets) need them; "Error creating mechanism agent" -> -60008.  Apple's SecurityAgent is not in the open Security tag subset we copied; not started |
| `/dev/auditsessions` monitor (credentials of a session are dropped when it ends) | the device does not exist: sessions are never reported as ended (authd logs `could not open /dev/auditsessions`) |
| audit trail (`au_close()` fails: "record not committed") | no audit subsystem; harmless |
| `SecCodeCheckValidity` of the client (-67062 for unsigned clients) | logged, not enforced as on the Mac for unsigned programs |
| LocalAuthentication / coreauthd (sheets, smart card, Touch ID) | the framework is looked up at first use; no coreauthd |
| FileVault pre-login database, Platform SSO, EndpointSecurity submit | not applicable (no APFS, no FileVault, no ES) |
| aarch64 | the program is x86_64 like secd and trustd (the Mac's cache is x86_64 for now) |

## 7. How to repeat

* Build (lab VM or CI): `sh build.sh out && sh build-authd.sh out && sh tests/authd/build.sh out` in the Security repository.
* Run (a pearOS VM with darwinator, as root; **one launchd per VM**): `sh tests/authd/run.sh LAUNCHD out WORKDIR alex` (authtest as root and as the user), `PROG=authcred ARGS='alex pear' sh tests/authd/run.sh ...`, `sh tests/authd/fileop-run.sh LAUNCHD out/authd secinitd out/tests/fileop WORKDIR alex` (fileop signed first with `iso/tools/pcodesign.py -e ent.plist -i id fileop`; `kern.darwinator.entitlements=1`).
* Mac: `clang -framework Security -framework CoreFoundation authtest.c` and run it as the user (root needs `sudo`); `sqlite3 /var/db/auth.db` after `sudo cp` of the db and its `-wal`.
* CI: Security workflow `authd` (build, install, install-check), darwinator `build and test` (auditsession).

## Password authentication: what the Mac's path needs (read 2026-12-24, not built)

`checkpw` (`libsecurity_checkpw/lib/checkpw.c`) is PAM, stack `checkpw` (`/etc/pam.d/checkpw` on macOS 26.7.2: `auth required pam_opendirectory.so use_first_pass nullok`, `account required pam_opendirectory.so no_check_home no_check_shell`).
The module is open (apple-oss-distributions/pam_modules, `modules/pam_opendirectory/pam_opendirectory.m`) and calls only OpenDirectory.framework: `ODNodeCreateWithNodeType`, `ODNodeCopyRecord`, `ODRecordCopyValues`, `ODRecordVerifyPassword`, `ODRecordAuthenticationAllowed`, `ODRecordChangePassword`,
and membership (`mbr_set_identifier_ttl`).  The framework talks to `opendirectoryd` on its API service, which `d/darwin/opendirectoryd` does not serve yet (it has `libinfo` and `membership` only).  So the work is: the wire of that API (session, node, record query, record values, verify password) measured on the Mac
and served by our opendirectoryd, password check against FreeBSD's `master.passwd`, then the module built from Apple's source and the two `pam.d` stacks.  The same is needed for the SecurityAgent path (`builtin:authenticate`).

