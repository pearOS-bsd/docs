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
| Authentication with a password | done 2026-12-24, section 8 |
| SecurityAgent (`com.apple.security.agent`: the password windows) | ours since 2026-12-24 (section 10): `builtin:authenticate`, `confirm-access-password`, `unlock-keychain`, new and changed keychain passwords, generic passphrases; third-party plug-ins are not served |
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

## 8. Password authentication (2026-12-24)

The Mac's path, built for pearOS:

| step | Mac | pearOS |
|---|---|---|
| authd calls `checkpw()` (Security.framework) | PAM stack `checkpw` | the same, `/etc/pam.d/checkpw` with the Mac's two lines (`Security/pam.d`) |
| `/usr/lib/pam/pam_opendirectory.so.2` | Apple's | Apple's source (`pam_modules` 217.0.1, APSL) built by `Security/build-pam.sh` |
| `/usr/lib/pam/pam_permit.so.2` | Apple's OpenPAM | the same source. libpam completes a stack from `/etc/pam.d/other`; FreeBSD's names pam_permit, without it `pam_start` answers 4 |
| OpenDirectory.framework | arguments of each call from `/System/Library/OpenDirectory/request-schema.plist` | the same framework; our schema of the served calls (`d/darwin/opendirectoryd/request-schema.plist`), else every call fails with 4100 before anything is sent |
| `com.apple.system.opendirectoryd.api` | opendirectoryd | ours (`od_api.c`), passwords against `/etc/master.passwd` (FreeBSD's SHA-crypt), SHA-2 from CommonCrypto loaded at run time |
| wrong password: authd asks `com.apple.security.authhost` | authorizationhost | ours (`Security/src/authorizationhost`): `builtin:authenticate` and `builtin:reset-password` |
| group `admin` (gid 80) | yes | made by `iso/build.sh`, before FreeBSD's `www` (same number) |

### The wire of the API service (recorded from the framework on macOS 26.7.2)

XPC connection (flags privileged). Message: `node` (uuid), `request` (binary plist with `funcname`), `reqtype` 0, `session` (uuid), `client_id`. Answers are plain messages on the connection: `data` (binary plist), `error` (uint64, an ODError), `client_id`, `complete`.

| funcname | request keys | answer |
|---|---|---|
| `ODNodeCreateWithNameAndOptions` | `node name` | `node` (16 bytes); unknown name: error 2000 and zeros |
| `ODNodeCopyUnreachableSubnodeNames`, `ODNodeRelease` | | error 0 |
| `ODQueryCreateWithNode` | `recordlist`, `attribute`, `matchtype` (0x2001), `querylist`, `returnattribs`, `maxresults` | `query`; one `ODQueryResponse` with `result` per record; one without, `complete` |
| `ODRecordAuthenticationAllowed` | `recordtype`, `recordname` | `boolean` |
| `ODRecordVerifyPassword` | the same, `password` | error 0, 5000 wrong, 5100 account without a password (root) |

An unserved call gets error 10000, as an unknown custom call on the Mac.

### Verified both ways

* `d/darwin/opendirectoryd/test/mac.sh` (Mac VM and CI): Apple's framework against Apple's opendirectoryd and against ours: identical output (user with a password, root, unknown user, unknown node).
* `Security/tests/authd/password-run.sh` (pearOS lab VM): `authcred` as root and as a user, administrator / not administrator / unknown user: equal line for line to the Mac's output (`tests/authd/password-mac.txt`): right password 0, wrong -60005, a right password of a non-administrator -60005, unknown user -60007.

A root without the dyld cache has our own framework (`Security/opendirectory`, see [CMDS-IN-BIN.md](CMDS-IN-BIN.md)).

Not done: password change (`ODRecordChangePassword`, 10000), password policy (lockout). An account with an `expire` date in the past is refused (5302; not measured on a Mac). Not tested in an image (no ISO built).

## 10. SecurityAgent (2026-12-24)

`apps/securityagent`, ours: Apple's is closed. Its clients are open and are the specification of the wire (`authd/agent.c`, `securityd/src/agentquery.cpp`): one XPC connection per mechanism, `_agent_request_create` / `invoke` / `deactivate` / `interrupt` / `destroy`, items `{_item_name, _item_value, _item_flags, _item_type}`, result 0 allow, 1 deny, 3 canceled. Texts are those of SecurityAgent's `.loctable` files of macOS 26.7.2.

Found while running it, and fixed:

* authd shows a window only in a session with graphic access; darwinator returned no session flags (darwinator 8e67ee6).
* `builtin:authenticate,privileged` must return `uid` and `gid` as **extractable** items (the Mac's authorizationhost: `_write_credential` calls `setContext:flags:value:` with 1, Ghidra). authd keeps only extractable and volatile items, so without the flag every right password was asked again (Security 7d8b319).

Tried in a VM booted from an image of this month with the new parts copied over it (not an image build): right password `AuthorizationCopyRights` 0, wrong password asks again, Cancel -60006; trust settings of the user domain: set 0, copy 0, `TrustSettings.plist` written. The window geometry and look were **not** compared with a Mac (its test VM drew no new windows that day).

Open: a long-running client of authd (seen with trustd) got -60008 after authd had been killed and started again, until that client was restarted too; cause not examined. Escape typing a character instead of cancelling: fixed 2026-12-24, AppKit had no `StandardKeyBinding.dict` (macdeps brings it).

Open on pearOS (seen 2026-12-24): an `NSButton` titled "Deny" (also "Dent", "Envy") draws its title squeezed to half width while a label does not (SecurityAgent adds a space); a sheet begun before `runModalForWindow:` ends up behind its window (SecurityAgent begins it inside the modal session).
