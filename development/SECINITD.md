# secinitd, containermanagerd and the sandbox path (2026-12-23)

Goal: a program with `com.apple.security.app-sandbox` starts on pearOS the way it starts on macOS 26.7.2: Apple's libsecinit (`_libsecinit_initializer`) asks `com.apple.secinitd`, the container is made, the sandbox profile is applied, `HOME` and `TMPDIR` point into the container.  Since darwinator reports real entitlements (csops from the code signature, default 1 since main d2e278c) every such program (QuickLookUIService, TextEdit, Calculator) asks, and pearOS had no secinitd.

Every number below was measured on the Mac VM (macOS 26.7.2 25G332, `ssh -p 2231`, read-only commands plus probe programs of our own in `~/secinit-probe`) or read from the decompiled `libsystem_secinit`, `libsystem_containermanager`, `libsystem_sandbox` and `secinitd` (rea/Ghidra, thin x86_64 copies in `~/.pear/secinit`, never in a repository).

Branches (all `feat/secinitd`): `d` (daemons), `darwinator` (sandbox extension tokens), `iso` (signer, entitlements, build.sh), `docs` (this page), `pearos-skill` (`feat/secinitd-state`, STATE).

## 1. What libsecinit asks (the wire)

`libsystem_secinit` runs in `libSystem_initializer`.  If the entitlements of the program (csops `CS_OPS_ENTITLEMENTS_BLOB`) have `com.apple.security.app-sandbox`, `__libsecinit_appsandbox` makes the request; without it nothing is sent.  Failure to look up the service is fatal (`abort_with_reason`, "Failed to look up com.apple.secinitd. Session shutting down?"): this is what stopped QuickLookUIService on ISO 36.

Transport: `xpc_pipe_create("com.apple.secinitd", flags)` (flags 4 for a user, 6 for root) and `xpc_pipe_routine`; five tries, `usleep` 1, 2, 3, 4, 5 ms between them.

Request (type 1), dictionary:

| key | value |
|---|---|
| `SECINITD_MESSAGE_TYPE_KEY` | uint64 1 |
| `SECINITD_REGISTRATION_MESSAGE_VERSION_NUMBER_KEY` | uint64 1 |
| `SECINITD_REGISTRATION_MESSAGE_IMAGE_PATHS_ARRAY_KEY` | array of strings: the main executable (`_NSGetExecutablePath`), then every image of `_dyld_get_image_name` (47 in a plain C program) |
| `SECINITD_REGISTRATION_MESSAGE_DYLD_VARIABLES_KEY` | dictionary of the four `DYLD_*` variables that are set and not empty |
| `SECINITD_REGISTRATION_MESSAGE_SHORT_NAME_KEY` | the program name (`_NSGetProgname`) |
| `SECINITD_REGISTRATION_MESSAGE_IS_PREVIEWABLE` | bool (get-task-allow and a `__previews_blank_executor_main`/`__debug_blank_executor_main` symbol) |
| `SECINITD_REGISTRATION_MESSAGE_CFFIXED_USER_HOME` | only on an internal build with `CFFIXED_USER_HOME` set |

Reply (type 2), measured for a sandboxed probe with `xpc_copy_description`:

| key | value |
|---|---|
| `SECINITD_MESSAGE_TYPE_KEY` | uint64 2 |
| `SECINITD_REPLY_FAILURE_CODE` | uint64 0 |
| `SECINITD_REPLY_MESSAGE_VERSION_NUMBER_KEY` | int64 2 (the client ignores a reply of version < 2) |
| `SECINITD_REPLY_MESSAGE_CONTAINER_ROOT_PATH_KEY` | `~/Library/Containers/<id>/Data` (no trailing slash) |
| `SECINITD_REPLY_MESSAGE_CONTAINER_ID_KEY` | the bundle identifier |
| `SECINITD_REPLY_MESSAGE_SANDBOX_PROFILE_DATA_KEY` | xpc data: the compiled profile (22 451 bytes for the empty case) |
| `SECINITD_REPLY_MESSAGE_REQUIRES_MIGRATION_KEY` | bool (true: the client first asks `com.apple.ContainerMigrationService`) |
| `SECINITD_REPLY_MESSAGE_QTN_PROC_FLAGS_KEY` | uint64: 2, and 18 (0x10 more) with `com.apple.security.files.downloads.read-write` |
| `SECINITD_REPLY_MESSAGE_CONTAINER_ROOT_EXTENSION_KEY` | sandbox extension token (class `com.apple.sandbox.container`) for the container |
| `SECINITD_REPLY_MESSAGE_TOKENS_KEY` | only with `com.apple.security.application-groups`: array of tokens (class `com.apple.sandbox.application-group`), one per group |

A program without the sandbox entitlement that asks anyway gets only type 2, code 0, version 2: the client returns.  A failure is `SECINITD_MESSAGE_TYPE_KEY` 0x10, `SECINITD_REPLY_FAILURE_CODE` (0 generic, 3 container error, 4 "no image paths in message", 9 "Missing or invalid entitlements dictionary.", 0xe wrong euid or a dyld variables value that is not a dictionary, 0xf sandbox_extension_issue_file_to_process failed) and `SECINITD_REPLY_MESSAGE_FAILURE_REASON`; the client then aborts (`_libsecinit_appsandbox.cold.*`).

What the client does with the reply: `__sandbox_ms("Sandbox", 0, {profile data, length, container path, length+1})`, `sandbox_extension_consume(root extension)`, every token of `TOKENS_KEY`, `chdir(container)`, `setenv HOME, CFFIXED_USER_HOME` (container root), `APP_SANDBOX_CONTAINER_ID`, `TMPDIR` (`<root>/tmp/`), and `__sandbox_ms("Quarantine", 0x57, ...)` with the quarantine flags.

The bundle identifier is not the signing identifier: secinitd reads the `Info.plist` of the code signature (the bundle's `Contents/Info.plist`, or the one linked into the executable, `__TEXT,__info_plist`).  A program with neither fails with "Unable to get bundle identifier because Info.plist from code signature information has no value for kCFBundleIdentifierKey." (type 0x10, code 0) and aborts.

The Mac runs secinitd twice: a LaunchAgent (`com.apple.secinitd`, LimitLoadToSessionType Background and CryptexContainer) and a LaunchDaemon (`com.apple.secinitd` and `com.apple.secinitd.fileoperations`, root).  The agent refuses a caller whose euid is not its own uid (failure 0xe).  `com.apple.secinitd.fileoperations` (types 1 symlink in /usr/local/bin and /usr/local/share/man, 2 replace file, 3 set attributes; entitlement `com.apple.developer.security.privileged-file-operations`, an Authorization right per type) is a separate service.

## 2. The container on disk

`~/Library/Containers/<id>/` (rwx------, xattrs `com.apple.containermanager.identifier`, `.schema-version` "44", `.uuid`) holds `Data` and `.com.apple.containermanagerd.metadata.plist` (bplist00, rw-r--r--).  `Data` (rwx------): real folders `Documents`, `Library`, `SystemData`, `tmp`; symlinks `.CFUserTextEncoding`, `Desktop`, `Downloads`, `Movies`, `Music`, `Pictures` to `../../../../<name>`; in `Library`: real folders `Application Scripts`, `Application Support`, `Caches`, `Images`, `Logs`, `Preferences`, `Saved Application State`, 21 symlinks (`Audio`, `Calendars`, `ColorPickers`, `Colors`, `ColorSync`, `Components`, `Compositions`, `Dictionaries`, `Favorites`, `Filters`, `FontCollections`, `Fonts`, `Input Methods`, `KeyBindings`, `Keyboard Layouts`, `Keychains`, `Mail`, `PDF Services`, `QuickLook`, `Sounds`, `Spelling`) to `../../../../<name>`, and one level deeper (`../../../../../`): `Application Scripts/<id>`, `Application Support/{AddressBook,iCloud,SyncServices}`, `Images/People`, `Preferences/com.apple.security.plist` and `com.apple.security_common.plist`.  `~/Library/Application Scripts/<id>` is made too (rwx------).

Metadata plist (class 2 data container, schema 44): `MCMMetadataActiveDPClass` -1, `MCMMetadataContentClass`, `MCMMetadataCreator`, `MCMMetadataIdentifier`, `MCMMetadataInfo` {`com.apple.MobileInstallation.ContentProtectionClass` -1; the Mac adds a cache of the profile: `SandboxProfileData`, `SandboxProfileDataValidationInfo`, `LSDataContainerPersonalityInfo`, `Owners`}, `MCMMetadataSchemaVersion`, `MCMMetadataUserIdentity` {`personaUniqueString` `FEEDEEEE-DDDD-CCCC-BBBB-<uid as 12 hex digits>`, `posixGID`, `posixUID`, `type` 0, `version` "2"}, `MCMMetadataUUID`, `MCMMetadataVersion` 8.

Group container `~/Library/Group Containers/<group>` (class 7, schema 2, creator = the bundle id of the first program): xattrs as above (schema "2"), `Library/{Application Support,Preferences,Caches,Application Scripts}`, `Library/Application Scripts/<group>` a symlink to `../../../../Application Scripts/<group>`.

Compared both ways (Mac's secinitd + containermanagerd, then ours, same probe program with another identifier): `find` + `stat` of the tree, xattr names, the whole metadata plist (minus UUIDs and the profile): **identical** for the data container (67 lines of listing) and the group container (28 lines).

## 3. containermanagerd

`libsystem_containermanager` (the C API `container_*`) sends dictionaries to `com.apple.containermanagerd` (user, agent: `--runmode=agent --user-container-mode=current --bundle-container-mode=proxy`) or `com.apple.containermanagerd.system` (root: `--runmode=privileged ... --bundle-container-owner=_appinstalld`).  Keys seen in the library: `Command`, `Platform`, `PersonaKernelID`, `Identifier`, `ContainerClass`, `GroupIdentifiers`, `CreateIfNecessary`, `Transient`, `OwnerIdentifiersArray`, replies `ReplyContainerSet`, `ReplyContainerInfos`, `ReplyPath`, `ReplyErrorExtended`, `ReplyDiskUsage`, `ReplyFacts` ...

Measured: `container_create_or_lookup_app_group_path_by_app_group_identifier(id, &err)` sends `{Command 38, Identifier, Platform 1, PersonaKernelID 0xffffffff}` and gets `{ContainerIdentifier, ContainerUniquePathComponent, ContainerClass 7, ContainerUUID (xpc uuid), ContainerUID, ContainerPersonaUniqueString, ReplyCacheable true, ContainerMetadata {ContainerMetadataPath, ContainerMetadataExisted, ContainerMetadataTransient false, ContainerMetadataSandboxToken}}`.  A group that is not in the caller's `com.apple.security.application-groups` entitlement is not created and the reply has no token (Existed true).  Our daemon answers exactly this.

Command 39 (the query behind `container_create_or_lookup_*`), measured 2026-12-25 with a raw XPC probe: a program gets its own data container (identifier = its signing identifier; classes 4, 6, 9, 11 answer as class 2) and the group containers of its entitlement (`IdentifiersArray` then names the caller, `GroupIdentifiers` the groups); another identifier or group is `ReplyErrorExtended {55, category 3}`, class 10 too, classes 3, 5, 8, 12, 13, 14 are error 72; class 1 is the empty set.  Without the create bit a missing container is an empty set.  An unsandboxed caller's data container has a null token; `ReplyFlags` is 1, or 9 with tokens.  Command 32 answers `ReplyPersonaUniqueStringsArray` with the user's persona.  Our daemon does both (`d/darwin/containermanagerd/test/mac.sh`: Apple's library against Apple's daemon and ours, 39 identical lines).  Every other command still gets the empty dictionary.  Command 39 has not been run on pearOS yet. The group sandbox token is compared only where Apple's daemon gives an ad-hoc signed client one (the lab Mac does, the GitHub macos-26 runner does not; reason not determined).

## 4. The kernel side

What darwinator had (`__mac_syscall` 381, `syscalls_compat.c`): "Sandbox" op 0 (set profile: accepted, nothing enforced), 2 (query approval policy: length 0), 5/6 (extension issue/consume with a made-up token `pearos-ext;class;path`), `security.mac.sandbox.sentinel` sysctl, AMFI op 90, csops 7/16/11 from the code signature.  libsecinit needs from the kernel: op 0 returns 0, tokens that `sandbox_extension_consume` accepts, `sandbox_extension_issue_file_to_process` (op 5 with pid and pid version).

Done on branch feat/secinitd (darwinator 56d88dc): `src/sandbox_ext.c`: the token of the Mac, measured with `sandbox_extension_issue_file`, `_issue_file_to_process`, `_consume`:

```
HMAC;00;FLAGS;PID;PIDVERSION;CLASSLEN;CLASS;01;DEV;FILEID;01;PATH
HMAC     64 hex digits (HMAC-SHA256, per boot key) over everything after the first ';'
FLAGS    8 hex digits: caller flags & 0x30008 (0x30000 is added by _issue_file_to_process, 8 = canonical)
PID, PIDVERSION  8 hex digits (0 for issue_file); CLASSLEN 16 hex digits; DEV 8, FILEID 16 hex digits
PATH     canonical path, lower case ("/users/alex/library/containers/...", /tmp -> /private/tmp)
```
Flags & 1 gives the string `invalid` (success); PREFIXMATCH (4) gives ENOTSUP (45); a missing file ENOENT; a class that does not exist is accepted.  Consume checks the HMAC (bad token: -1, EINVAL) and gives handle 0 (twice the same on the Mac); release gives 0.  Built on FreeBSD 14.5, CI green, booted in a private VM (below) and merged into main (a0b5ebc).  The first daemon tests ran on the old module of the lab VM (the made-up token was accepted by Apple's libsecinit).

Enforcement: not done (see the list).

## 5. Code signatures without a Mac (`iso/tools/pcodesign.py`)

darwinator answers csops from the signature in the file, so the programs of the image need one with the entitlements of the Apple program of the same name.  `pcodesign.py -e entitlements/NAME.plist -i com.apple.NAME PROGRAM` writes the signature that `codesign -s - --entitlements` makes (libsecurity_codesigning read for the layout, then measured): SuperBlob at the end of `__LINKEDIT` (16-byte aligned after the file, `LC_CODE_SIGNATURE` appended last, `__LINKEDIT` filesize and vmsize (16 KiB steps) adjusted), CodeDirectory version 0x20400 (header 88 bytes, SHA-256, 4 KiB pages, flags 2 ad hoc, exec segment base/limit of `__TEXT`, flags 1 main binary, +0x10 get-task-allow, +0x80 `com.apple.private.skip-library-validation`), special slots -1 Info.plist (the `__info_plist` section), -2 the empty requirements `fade0c01 0000000c 00000000`, -5 entitlements XML as given, -7 DER, blobs XML 0xfade7171, DER 0xfade7172, empty CMS 0xfade0b01 and padding so that the signature takes the room Apple reserves (CMS 18000 bytes).  The identifier of a program without `-i` and without an Info.plist is `<file name>-55554944<LC_UUID hex>` ("UUID" in ASCII).

DER entitlements (CoreEntitlements): `70 { 02 01 01, b0 { 30 { 0c key, value } ... } }`, keys sorted by bytes; bool `01 01 ff|00`, integer `02`, string `0c`, array `30`, dictionary `b0` (the same as the top level); data, date and real are refused by macOS (AMFIUnserializeXML) and by us.

Checked byte for byte against the Mac's `codesign`: six programs (identifier given, derived Info.plist identifier, sandbox entitlements, rich entitlements with nested array and dictionary, application groups, get-task-allow and the cs.* keys) and the default identifier: **identical**; `codesign -v` on a signed secinitd: "valid on disk, satisfies its Designated Requirement"; `codesign -d --entitlements` prints the same plist.  `tests/pcodesign-check.sh` repeats the six comparisons (the Mac's results are in `tests/pcodesign`; CI `pcodesign`).  Not supported: the hardened runtime (`-o runtime`: version 0x20500 differs), a Developer ID or CMS signature, fat files, `Info.plist` special slot of a bundle, resources.

`iso/entitlements/*.plist`: the entitlements of Apple's `trustd`, `trustdFileHelper`, `secd`, `securityd`, `secinitd`, `containermanagerd`, `tccd`, `cfprefsd`, `distnoted`, `runningboardd` (values only, read with `codesign -d --entitlements` on the Mac).  `iso/build.sh` signs every program of that name in the image (`/usr/libexec`, `/usr/sbin`, `/usr/libexec/pearos`) with identifier `com.apple.<name>` (the Mac's identifiers).

## 6. Tests

* Mac VM, Apple's libsecinit against our daemon (the daemon is a launchd job under another name, `DYLD_INSERT_LIBRARIES` interposer renames the service): same reply keys and values (token in the Mac's format since the Mac kernel issued it); the tree and metadata identical (section 2).
* Mac VM, Apple's libsystem_containermanager against our containermanagerd: same reply for a group in the entitlement and for one that is not.
* lab VM (14.5, own launchd tree in `/root/secinitd`, old darwinator, `kern.darwinator.entitlements` 1 for the run, restored to 0): Apple's libsecinit, from the dyld cache, against our secinitd: the sandboxed probe prints `HOME`, `CFFIXED_USER_HOME`, `APP_SANDBOX_CONTAINER_ID`, `TMPDIR` and `cwd` of the container, writes inside it; with `application-groups` the group container is made; Apple's libsystem_containermanager against our containermanagerd gets the path.  A job that starts at once races the daemon (libsecinit gives up after five tries, about 15 ms): the daemon jobs must be up first (RunAtLoad in the test; on demand they start at the first look-up as on the Mac, the timing there is launchd's).
* `d` CI: `secinitd`, `containermanagerd` (Mach-O build on Linux with ld64.lld, jobs parse, `libSystem.tbd` up to date); `iso` CI: `pcodesign`; darwinator CI (build and test, hygiene).


### Kernel test and the real Apple programs (2026-12-23, private VM)

The shared lab VM never had a quiet moment (other agents ran stacks in a loop for more than an hour), so the kernel branch was tested in a **private VM** (`~/.pear/secvm/start.sh`: ISO 46 `dv26.iso` with its MACCACHE disk, own qemu, ssh port 2250, no GL; the desktop processes were killed, `darwinator` unloaded and the branch module loaded; nothing of the lab VM was touched).  Kernel = darwinator main c5219e5 merged with feat/secinitd (`a0b5ebc`), `kern.darwinator.entitlements` 1.

* Tokens: `c3` (consume / release / bogus / bad HMAC / PREFIXMATCH / missing file) prints exactly what the Mac prints (return values and errno); `c2` (issue_file with the flags 0 to 32, `_to_process`, trailing slash, unknown class) gives the same token layout; the only differences are the volume (device and file id), `/tmp` being a real folder here, and a mixed-case path (the Mac's volume is case insensitive, tmpfs is not).
* Under our own launchd tree (jobs: secinitd, containermanagerd, then the program), run as the user `alex` (home on a tmpfs): the probes, **Apple's real TextEdit.app and Calculator.app** (the signed x86_64 executables copied from the Mac VM for the test only, never into a repository) and **Apple's QuickLookUIService** (the one on the cache disk) all asked our secinitd (`secinitd: pid N ...: container ~/Library/Containers/com.apple.TextEdit/Data`, `.../com.apple.calculator/Data`, `.../com.apple.quicklook.QuickLookUIService/Data`), got their replies, passed `_libsecinit_initializer` and stayed alive (no `Failed to look up com.apple.secinitd`, the ISO 36 abort).
* The three containers compared with the Mac's own (`find` + `stat`, type, mode, symlink targets): **identical**; the only lines the Mac has and we do not are the preferences files the applications write later (`com.apple.TextEdit.plist`, `com.apple.calculator.plist`).
* The TextEdit and Calculator on the cache disk of that ISO are our own builds (`apps`, unsigned, no app-sandbox entitlement), so they never ask secinitd; only Apple's signed programs do (that is why the Apple executables were copied for the test).
* Found and fixed on the way: a format string of `fail()` with arguments in the wrong order made secinitd crash (SIGSEGV) when the container could not be made (read-only home); the listener now takes only connections.

## 7. Status

| item | state |
|---|---|
| libsecinit wire: request/reply, keys, failure codes | done, measured, verified both ways (Apple client vs ours on the Mac and on pearOS) |
| secinitd (d/darwin/secinitd): registration for sandboxed and unsandboxed programs, entitlements from the file signature, bundle id from Info.plist, quarantine flags 2/18, container root extension, group tokens | done; verified on the Mac VM and on pearOS |
| data container layout, xattrs, metadata plist (bplist00 writer) | done; identical with Apple's tree on the Mac (67 lines of listing) |
| group container layout and metadata | done; identical (28 lines) |
| containermanagerd command 38 (app group by identifier) | done; same reply as Apple's for entitled and not entitled callers |
| containermanagerd command 39 (data and group containers of the caller) and 32 (personas) | done; same answers as Apple's on the Mac; not yet run on pearOS |
| containermanagerd other commands (bundle and system containers, delete, references, disk usage, flush, info, the `.system` instance) | not done (empty reply) |
| `com.apple.secinitd.fileoperations` (types 1 symlink, 2 replace file, 3 set attributes) | done in `secinitd fileoperations` (job `com.apple.secinitd.fileoperations`, root); decompiled from secinitd; tested on the Mac VM only as far as the authorization: our service reaches Apple's authd through Apple's Security.framework and answers `Authorization failure.` (OSStatus -60007) for a user without the right; Apple's own service closes the connection of an ad-hoc signed client that claims `com.apple.developer.security.privileged-file-operations`, so the success path is not compared.  `FILEOP_REPLY_ERROR` (an archived NSError) is not made.  **Needs authd**: see section 9 |
| secinitd root instance for root callers of `com.apple.secinitd` | not done on purpose: pearOS has one bootstrap namespace and the per-user job owns the name; a root caller is refused with failure 0xe as a foreign euid is on the Mac |
| `com.apple.ContainerMigrationService`: not needed while secinitd never answers `REQUIRES_MIGRATION` true (no legacy containers exist on pearOS); a service that answers an empty reply would be a fake | not done |
| the profile cache in the container metadata (`SandboxProfileData`...), container ACL / owners prompt, SIP "container ownership" checks, group id validation against the team id, `application-groups` for `$(TeamIdentifierPrefix)` | not done |
| sandbox profile blob | NOT Seatbelt bytecode: our text form (`(pearos-sandbox-profile 1)`, params and entitlements); accepted by `__mac_syscall("Sandbox", 0)` which does nothing with it |
| Seatbelt: scheme profile compiler (`/System/Library/Sandbox/Profiles/*.sb`, TinyScheme in libsandbox), bytecode format, the kernel policy engine (`sandbox_check`, mach-lookup, file-*, iokit, sysctl, the extension store), `sandbox_proc_getprofilename`, violation logging | not done; a big item of its own (the Apple profiles are Apple files; the product needs its own sources and a compiler/engine); decision: only the same API results and the same container creation for now, nothing is enforced |
| sandbox extension tokens in the Mac's format with HMAC (op 5/6) | done, booted in a private VM, output equal to the Mac's; **merged into darwinator main a0b5ebc** (CI: build and test green; the `System Integrity Protection` workflow fails on main too) |
| `sandbox_check`, `sandbox_check_by_audit_token` | answers allowed (op 2 policy query: no policy) |
| sentinel `security.mac.sandbox.sentinel`, csops entitlement/identity blobs | existed (darwinator main) |
| signatures: `pcodesign.py`, byte identical with the Mac's codesign for ad-hoc + entitlements XML + DER | done, tested; wired into `iso/build.sh` (not run in an ISO build: ISO only at the end) |
| signatures: hardened runtime, CMS/Developer ID, fat Mach-O, bundles with resources | not done |
| entitlement sets of Apple's daemons in `iso/entitlements` | done for 10 programs |
| needs the owner | see the report: whether to start the Seatbelt compiler/engine project (and where its profile sources come from), merge of darwinator after a boot test, the ISO run |

## 8b. containermanagerd: what else was measured

`container_create_or_lookup_path_for_current_user(class, id, NULL, create, &existed, &err)` sends `Command` 39 with `ContainerClass`, `Platform` 0, `IdentifiersArray` (or `GroupIdentifiers` for group-like classes), `Flags` 38654705666, `Explicit` (35 / 38), `PrivateFlags` 3, `Transient`, `PersonaKernelID`.  An unentitled client gets `{ReplyErrorExtended {ErrorType 55, ErrorCategory 3, ErrorPOSIXErrno 0}, ReplyCacheable true}` for classes 1, 2 and 7, `ErrorType 72` for class 13.  The entitled paths (data containers of other programs, bundle containers, `container_query_*`, `container_references_*`, delete, disk usage, flush) need the entitlements of Apple's own daemons (`com.apple.private.MobileContainerManager.*`) and were not captured.

## 9. authd

Done 2026-12-23, see `AUTHD.md`: Apple's authd (`Security/upstream/apple-Security/OSX/authd`) is built for pearOS and runs as the job `com.apple.authd`; `AuthorizationCreate` / `CopyRights` / `RightGet/Set` give the same answers as the Mac's (root and user, byte equal), and the success path of `com.apple.secinitd.fileoperations` works (mode of a file changed after the right is allowed; default rules answer `Authorization failure.` -60007 for root without a password and for a user, as the Mac).  Open: the password path (PAM `checkpw` -> OpenDirectory) and SecurityAgent, so `authenticate-admin` rights cannot be satisfied yet.

## QuickLookUIHelper at the opening of an application (2026-12-24)

Seen on a UFS copy of the image of 2026-12-19: `QuickLookUIHelper` aborted in `_libsecinit_initializer`.  That image was made before `secinitd` was merged.  With `secinitd` and `containermanagerd` of the current `d` (private VM) the helper gets `~/Library/Containers/com.apple.quicklook.ui.helper/Data` and stays.  `iso/build.sh` now stops when either program does not build (`test/sandbox-daemons.sh`).

## 8. How to repeat

* Mac probe (needs clang): `iso/tests/pcodesign/probe.c` + `probe.plist` (`-Wl,-sectcreate,__TEXT,__info_plist,probe.plist`), `codesign --force -s - --entitlements sandbox.ent`; run it: `HOME` is the container.  `DYLD_INSERT_LIBRARIES` with an interposer of `xpc_pipe_routine` prints the request and the reply (`xpc_copy_description`).
* Ours: `CC=clang LD64=ld64.lld sh d/darwin/secinitd/build.sh out`; `out/secinitd -check PROGRAM` shows what the daemon sees in a program.
* Signer: `python3 iso/tools/pcodesign.py -e iso/entitlements/trustd.plist -i com.apple.trustd PROGRAM`, `--show`, `sh iso/tests/pcodesign-check.sh`.
