# System services of macOS 26.7.2 and their state on pearOS (2026-12-23)

Machine-readable table: `d/darwin/services-inventory/services.tsv` (1,318 rows), counts in `summary.json`, the host and task special ports in `special-ports.tsv`, the empty-shell tables in `shell-system.tab` and `shell-user.tab` (all in the `d` repository, branch `feat/services-inventory`).  Generator, rules and fixture test are in the same directory.

## Summary

* The Mac has **884 launchd jobs** (420 in `/System/Library/LaunchDaemons`, 464 in `LaunchAgents`; 1,299 distinct labels together with the XPC services) and **434 XPC services** in frameworks and system applications: 1,318 rows, **2,451 distinct Mach service names**.  `/Library/Launch*` has no Apple job on this Mac.
* Classes (our judgement, rules in `rules.py`): **139 core, 282 common, 424 feature, 333 cloud/account, 140 hardware-specific.**
* State on pearOS (`origin/main` of every repository plus the unmerged `feat/*` branches, read on 2026-12-23): **50 ours-real, 18 ours-app (an app of ours with the name, no job loads it), 1 Apple open source built by us (diskarbitrationd), 26 done by FreeBSD itself (syslogd, sshd, cron ...), 6 on unmerged branches (mds, securityd.system, trustdFileHelper ...), 9 stand-ins, 14 Apple's from the cache disk (the dev shortcut), 1,194 absent.**  "Absent" means no job of ours: clients get `ESRCH` from the bootstrap look-up and most tolerate it (the stack runs); it is not "broken".
* **Evidence from the signed-out Mac VM** (`launchctl print system` and `gui/501`, read only): **119 of the cloud rows are running processes** on a Mac that is signed out (accountsd, akd, apsd, cloudd, bird, identityservicesd, imagent ...), so a shell has to be a live process that answers, not a missing name.
* Decision of the owner (2026-12-19) applied: the cloud class is never "no role": every row has an **empty shell** (same label, same Mach names, signed-out answers), the role stays for Pear Cloud.  First version of the shell daemon is written and tested: `d/darwin/emptyshell` (`emptyshelld`), lab VM 4 of 4 PASS.
* Found on the way: `xpcstub` (already in the image) trapped libxpc on the first message that wants a reply; fixed (d `f6ac97e`).

## Method and limits

1. **Jobs**: the plists of `/System/Library/LaunchDaemons` and `LaunchAgents` copied from a Mac VM (macOS 26.7.2) into a scratch directory outside every repository (9 agents are links into `/System/Cryptexes/App`: copied dereferenced).  Only labels, programs, Mach service names and our derived columns are in the repositories.  The VM that was used is another agent's (port 2231, load average above 200): read only, short commands, one `find`, two `tar`, one `launchctl print` per domain, one `grep` loop over program files.
2. **XPC services**: the `Info.plist` of every `*.xpc` under `/System/Library/{Frameworks,PrivateFrameworks,CoreServices,Services,Extensions}`, `/System/Applications`, `/usr/libexec`, `/System/Cryptexes` (434).  Their name is the bundle identifier; launchd starts them on demand per client (`xpc_connection_create`).  Not counted: app extensions (`PlugIns/*.appex`) and the XPC services of third-party apps.
3. **Who asks** (static): every C string of the form `com.*`, `org.*`, `net.*`, `io.*` in the `__TEXT` of the 3,625 images of the dyld cache (51,862 distinct strings, `scan-cache-names.py`, about one minute), joined to the Mach service names.  `requested_by` lists the frameworks that contain the name; `hot_clients` marks those that pearOS programs load (AppKit, Foundation, CoreFoundation, CoreServices, Security, SystemConfiguration, CFNetwork, libxpc, libsystem_* ...).  The daemons themselves and the apps are not in the cache and are not scanned: a name that only an app asks for shows no client.
4. **State**: our job plists (`**/launchd/*.plist` on `origin/main` and on unmerged `feat/*`/`fix/*`), the stand-in names (lsd-stub, svc-stub, xpcstub, carender-stub, wsbridge, hid-stub: `state.py`), `d/darwin/build.sh`, `iso/build.sh` and the rc scripts (`wsbsd_launchd`, `wsbsd_macstack`: they pass the plists and stand-ins to our launchd), and a list of what FreeBSD does itself.  The running lab VM (2222) shows the same set of jobs (cfprefsd, distnoted, opendirectoryd, tccd, trustd, securityd, secd, usernoted, analyticsd ...) plus other agents' test jobs.
5. **Limits**: classes are a judgement (about 10 % of the 424 "feature" rows would be argued about); `ours-app` is "an app of this name exists in `apps/`", not "it has been compared"; the cost column (S/M/L) is an estimate; a name asked for inside a daemon or app binary is invisible to the cache scan.  Fix a row in `rules.py` or `state.py` and run the generator again.

## Classes and what they mean for the work

| class | definition | rows | notes |
|---|---|---|---|
| core | the userland cannot run without it | 139 | preferences, notifications, directory, Launch Services, container/sandbox init, logging, security policy, the Dock/Finder/WindowServer side |
| common | normal apps hit it | 282 | Spotlight (mds, mdworker), Quick Look, URL sessions, printing, audio, colour, text input, many XPC helpers of AppKit/AudioToolbox/WebKit |
| feature | only when a feature is used | 424 | backup, Kerberos, SMB/AFP, Installer, Notes/Photos/Mail helpers, Automator, GPU tools, FreeBSD-equivalent network daemons |
| cloud/account | iCloud, Apple Account, AOS, CloudKit, push, Find My, Siri, store, telemetry, MDM, on-device intelligence that talks to Apple | 333 | all get an empty shell (below) |
| hardware-specific | T2/SEP/Apple Silicon/Touch ID/Touch Bar/camera/ANE/NFC/Bluetooth and radio/accessory firmware/arch variants | 140 | Bluetooth and Touch Bar are supported hardware (owner), the rest has no counterpart on our machines |

Class by kind: daemons 81 core / 74 common / 132 feature / 60 cloud / 73 hardware; agents 49 / 90 / 111 / 175 / 39; XPC services 9 / 118 / 181 / 98 / 28.  Trigger of the 884 jobs: 366 on demand (Mach service), 270 by launch events, 124 RunAtLoad and/or KeepAlive, 35 disabled, 16 timers, 12 sockets, 11 path watchers.  349 of the daemons run as root; the others run as `_` accounts (cmiodalassistants, fpsd, softwareupdate ...).

## State by class (rows)

| class | ours-real | ours-app | Apple OSS built | FreeBSD does it | on a branch | stand-in | Apple's, cache disk | absent | total |
|---|---|---|---|---|---|---|---|---|---|
| core | 44 | 3 | 1 | 6 | 2 | 5 | 0 | 78 | 139 |
| common | 6 | 12 | 0 | 7 | 2 | 0 | 14 | 241 | 282 |
| feature | 0 | 1 | 0 | 13 | 2 | 1 | 0 | 407 | 424 |
| cloud | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 331 | 333 |
| hardware | 0 | 2 | 0 | 0 | 0 | 1 | 0 | 137 | 140 |
| **total** | **50** | **18** | **1** | **26** | **6** | **9** | **14** | **1,194** | **1,318** |

States, in words.  *ours-real*: a launchd job of ours (repository named in `pearos_where`; `d/darwin/*`, `Security`, `LaunchServices`, `IconServices`, `apps/*`, our launchd itself for `bsd.dirhelper`).  *ours-app*: an application of ours exists (`apps/<name>`) but no job of ours starts it (Finder, loginwindow, Bluetooth UI ...).  *Apple OSS built*: Apple's own source, unmodified (diskarbitrationd).  *FreeBSD*: the FreeBSD program does the job (`syslogd`, `getty`, `sshd`, `cron`, `rpcbind`, `nfsd`, `auditd`, `newsyslog`, `pf`, `ntpd` for `sntpd`/`timed`, upstream CUPS for `org.cups.cupsd`).  *Stand-in*: a program that only answers the minimum (lsd-stub names: bird, containermanagerd, metadata.mds, pluginkit.pkd, talagent, runningboard ...; svc-stub: configd, coreservicesd; hid-stub, carender-stub, xpcstub).  *Apple's, cache disk*: Apple's binary copied by `macdeps` from the owner's Mac (WebKit, ViewBridge, QuickLook, the Open and Save panel service, AudioComponentRegistrar, systemsoundserverd ...): works today, must go in the cache-free order (`maccache-removal-order`).

Not in the table because they are not jobs: the **services our daemons provide without a Mac plist** (notifyd's `com.apple.system.notification_center`, wsbridge's `windowserver.active`, the Dock's `com.apple.dock.*`) are matched by label or Mach name where a Mac job has them.

## Top 15 missing services, by priority

Priority = what real programs hit now, then core, then cost.  "Hit" = requested by frameworks that every pearOS program loads (`hot_clients`).  All have a row in `services.tsv`.

| # | service (label) | class | state now | who asks (static) | why first | size |
|---|---|---|---|---|---|---|
| 1 | `secinitd` (daemon+agent) | core | absent | libsystem_secinit (every sandboxed process at start) | blocks App Sandbox programs (QuickLookUIService stopped on it); already in the queue with item 2 | L |
| 2 | `containermanagerd` (+ `.system`) | core | stand-in (lsd-stub) | libsystem_containermanager, ContainerManagerCommon | containers for every sandboxed app; same task as 1 | L |
| 3 | `configd` | core | stand-in (svc-stub: success only) | SystemConfiguration, libsystem_configuration, EAP8021X, IPConfiguration | network state for CFNetwork, Wi-Fi, scutil; needs the SCDynamicStore wire | L |
| 4 | `pluginkit.pkd` | core | stand-in | PlugInKit, AudioToolboxCore | every extension lookup (Quick Look, share, text input) | M |
| 5 | `metadata.mds` (+ mdworker, mdwrite) | common | branch `d feat/mds` (unmerged), name held by lsd-stub | CoreServices, CoreSpotlight | Spotlight search, `mdfind`, Finder search | L |
| 6 | `coreservices.sharedfilelistd` | core | absent | LaunchServices, Finder, Dock | sidebar favourites, open panels | M |
| 7 | `nsurlsessiond` (+ `_privileged`) | core | absent | CFNetwork, WebKit | background downloads of every NSURLSession app | M |
| 8 | `security.syspolicy` + `MobileFileIntegrity` | core | absent | Security, SystemPolicy, AppleMobileFileIntegrity | Gatekeeper/`spctl`, quarantine, library validation answers | L |
| 9 | `UserEventAgent` (System, Aqua) | core | absent | libxpc (event streams) | launch events (`LaunchEvents` of 270 jobs: notifyd, fsevents, IOKit matching) | M |
| 10 | `securityd.system`, `KeychainStasher`, `trustdFileHelper` | core | on branches (Security `feat/*`) | Security | merge after the reports; keychain jobs | M |
| 11 | cloud shell batch: `apsd`, `accountsd`, `akd`, `bird`/`cloudd`, `identityservicesd` | cloud | absent / lsd-stub | CoreFoundation, Security, CloudDocs, AOSKit, FileProvider | every Apple app that has a Sign-in state (Settings, Messages, Finder iCloud, Mail, Calendar) | S each |
| 12 | `talagent` | core | stand-in | AppKit, SkyLight | AppKit start-up (transparent app lifecycle) | S |
| 13 | `mediaremoted` | common | absent | MediaControl, MediaRemote | now playing, Control Center media tile (wire documented in `MEDIAREMOTE-WIRE.md`) | M |
| 14 | `logd` / `diagnosticd` | core | absent (on purpose: a wrong logd crashes `os_trace_metadata_init`) | libsystem_trace, OSLog, LoggingSupport | `log show`, Console, `os_log` persistence; do it as the real firehose wire or not at all | L |
| 15 | `kernelmanagerd` + `mobile.usermanagerd` | core | absent | IOKit, KernelManagement, UserManagement | IOKit kext requests (answer "none"), multi-user state | M |

Next in line (tier 1 of the table, 113 rows in all): `cfnetwork.cfnetworkagent`, `coresymbolicationd`, `sandboxd`, `UserNotificationCenter` daemon job (the agent exists), `colorsyncd`, `corebrightnessd`, `locationd` (CoreLocation apps; answer "denied" like a Mac with Location Services off), `recentsd`, `backgroundtaskmanagementd`, `printuitool.agent`.

## Work order

Order: (1) what real programs hit, (2) core, (3) common, (4) feature, (5) cloud shells, (6) hardware-specific; inside a tier cheapest and most requested first.  Counts are rows not yet done (states: absent, stand-in, branch, cache disk).

| tier | what | rows | of which cheap (S/M) | first items |
|---|---|---|---|---|
| 0 | done (ours, Apple OSS, FreeBSD) | 95 | | |
| 1 | hit by programs we run now (static) | 113 = 34 cloud + 24 common + 22 core + 33 feature | see below | the top 15 above |
| 2 | other core | 63 | most M | sandboxd, taskgated, UserEventAgent, fonts (`FontWorker`, `fontmover`, `ATS.FontValidator`), `CoreAuthentication`, `security.agent/authhost`, `logd_*`, loginitemregisterd, smd |
| 3 | other common | 219 (+14 on the cache disk) | | Quick Look satellites, mdworker family, colorsync, printing (`printtool`, `printuitool`), text input (`TextInput*`, `KeyboardAccessAgent`), universal access, XPC helpers of AppKit and AudioToolbox (118 XPC services in this class) |
| 4 | feature | 377 | | on demand when the feature is written: backup, Kerberos, SMB, Installer, Automator runners, Photos/Mail/Notes/Reminders helpers (the matching `apps/*` agent decides) |
| 5 | cloud shells | 299 | all S | one generic shell daemon (below), table by profile |
| 6 | hardware-specific | 138 | | Bluetooth (`bluetoothd`, `BTServer.*`, `bluetoothaudiod`: owner says supported, needs IOBluetooth), Touch Bar (`touchbarserver`, `ControlStrip`, DFR*), camera (`cmio.*`: UVC and virtual only), power (`thermalmonitord`, `powerexperienced`), everything with `arm64`/`aned`/`seserviced`/`biometrickitd`: shell or leave |
| 7 | works from the dev cache disk | 14 | | WebKit services, ViewBridge, QuickLook UI, Open/Save panel service, AudioComponentRegistrar, systemsoundserverd, `hiservices-xpcservice`, quicklook ui helper: replace in the cache-free order |

Cost classes in the table (`cost`): **S** one row of a shell table or a few lines (cloud rows, `talagent`), **M** a small daemon with a known wire (days), **L** a daemon of its own (weeks: mds, logd, configd, syspolicyd, secinitd+containermanagerd).  Open rows by cost (tiers 1-7, 1,223 rows): 333 S (shell rows), 335 S-M (XPC services of frameworks), 522 M, 33 L.

## Mach special ports (host and task)

`special-ports.tsv` lists the 36 host special ports of xnu (`osfmk/mach/host_special_ports.h`, apple-oss-distributions, APSL) and the task special ports with the daemon that holds each on a Mac and what we have.  Task ports 1-7 exist in darwinator (the bootstrap port is inherited by fork and set by our launchd with `task_set_special_port`, the way the real launchd does; seen to work for a second private launchd on the lab VM: it does not take the system's bootstrap port, only its children use it).  **No handler of `host_get_special_port` / `host_set_special_port` was found in `darwinator/src/mach_ipc.c`** (grep, not run): the host ports that matter for services are `HOST_USER_NOTIFICATION_PORT` (kuncd, used by `CFUserNotification` and the kernel), `HOST_SEATBELT_PORT` (sandboxd), `HOST_AMFID_PORT`, `HOST_SYSPOLICYD_PORT`, `HOST_CONTAINERD_PORT`, `HOST_FILECOORDINATIOND_PORT`, `HOST_KEXTD_PORT`, `HOST_LAUNCHCTL_PORT`: they come with items 1, 2, 8 and 15 above.  To verify on the lab VM when darwinator may be touched (task for the darwinator owner).

## Empty shells for the cloud class (design)

### Rule (owner, 2026-12-19, applied)

A cloud/account service is never "no role".  On pearOS it exists as an **empty shell** with the **same launchd label, the same Mach service names and the same check-in**, answering what a signed-out or offline Mac answers, so Apple's clients show their own empty state ("Sign in" in Settings, no iCloud Drive, no Find My devices).  **Never invented data.**  The role stays for a future Pear Cloud (same names, same wire; Pear Software and Services' own servers behind it).  User-visible text says Pear Account instead of Apple Account (`pear-account-naming`); labels, bundle ids and file formats stay Apple's.

### Three kinds of wire, three levels of shell

Measured statically on the Mac VM (read only): for the launchd jobs of the cloud class (235; 227 had their program file scanned) the program was searched for the strings `NSXPCListener`, `xpc_connection_create_mach_service`/`xpc_main` and `bootstrap_check_in`/`mach_msg_server` (`program-wire.tsv`, column `wire_static`; 441 of 483 program files of the core, common and cloud classes scanned, the rest not reached before the time limit).  A string in the daemon is a hint, not a proof: the final word is `emptyshelld -v` against the real client.

| level | wire | program | cloud launchd jobs | state |
|---|---|---|---|---|
| A | plain XPC dictionaries (`xpc_connection_create_mach_service`, a dictionary in, a dictionary out) | **`emptyshelld`**, table-driven, one process for all names of a domain | 43 (+ 98 cloud XPC services, bundle-id names) | **written and tested** (this change) |
| B | NSXPC (an archived invocation in the XPC dictionary: key `replysig`; the client calls Objective-C protocol methods) | `emptyshelld` v2, a Foundation program: one `NSXPCListener` per name, protocols built at run time (`objc_allocateProtocol`) from the selectors and type encodings of the real protocol (read from the ObjC metadata of the framework in the cache: Apple's own, not guessed), the exported object answers by a table `selector -> nil / NO / 0 / @[] / @{} / NSError(domain, code)` | **108** | designed; needs the measured replies |
| C | Mach MIG or a custom message layout | one program per service, not a shell | 4 | real daemons or per-service shells |
| ? | neither string found (Swift daemons, daemons that only start a framework, `xpc_main` through a helper) | decide with `-v` | 72 | open |
| - | file not reached by the scan | | 8 | open |

Most of the cloud class is therefore NSXPC (108 of 235 jobs), so **level B is the real work of the shell**; level A already covers 43 jobs and the telemetry-like rows.  By profile (name guess, `shell_profile`): XPC-EMPTY 91, LOCAL-INTELLIGENCE-EMPTY 64, MDM-UNENROLLED 32, TELEMETRY-SINK 28, SIRI-DISABLED 22, ACCOUNTS-SIGNED-OUT 21, CLOUDKIT-SIGNED-OUT 20, STORE-SIGNED-OUT 19, IDS-OFFLINE 11, ASSET-UPDATE-NONE 10, FINDMY-OFF 9, PUSH-OFFLINE 6; `apsd` (push) is NSXPC and C-style in parts: observe it first, it is the one name every Apple app in the signed-in state waits on.

### `emptyshelld` v1 (in `d/darwin/emptyshell`)

`emptyshelld TABLE [-v]`; table lines `NAME MODE [KEY=TYPE:VALUE ...]` (`reply`: every message that wants a reply gets a dictionary with exactly the listed keys, empty by default; `none`: accept, never answer; `-v` prints every message).  One launchd job per domain: the system one runs as root with the Mach names of `shell-system.tab` (the daemons), the user one per session with `shell-user.tab` (agents and XPC services); each job plist lists the same names in `MachServices`.  Generated tables list **127 system and 793 user names** (`MAXSVC` 1,024).  Rows keep their own labels: one launchd job per label is the target for the final image (a label per job keeps `launchctl list`, `runningboard` and crash reports like the Mac's); the single-process table form is for the lab and for the first image, and the generator can emit one plist per label from the same table.

Behaviour measured on the lab VM (private launchd, three names, 4 of 4 runs): `reply` with `state=s:signed-out count=i:0 signedIn=b:0` returns exactly those three keys; an empty `reply` returns `{}` (count = 0); `none` stays silent (no answer in 3 s).  A look-up that races the on-demand start of a job got "Connection invalid" in 1 of 3 first runs (client started before the shell had checked in): the test starts the client 4 s later; this looks like a launchd issue (task for `d/darwin/launchd`), not a shell one.

### Which service needs which reply (rule, not yet measured per service)

| profile | reply of the signed-out Mac to be reproduced | example names |
|---|---|---|
| ACCOUNTS-SIGNED-OUT | `ACAccountStore`: no accounts, `AKAppleIDSession`: not signed in (NSError `AKAuthenticationError` -7003 style "not signed in", from measurement), `appleaccountd` primary account nil | accountsd, akd, appleaccountd, amsaccountsd, storeaccountd, cdpd |
| PUSH-OFFLINE | apsd: connection accepted, "not connected" state, no token; topics register and stay pending | apsd, AOSPushRelay, iCloudNotificationAgent |
| IDS-OFFLINE | IDS: no registered accounts, send fails with the offline error; `imagent` signed-out | identityservicesd, imagent, sharingd (AirDrop contacts-only discovery stays local) |
| CLOUDKIT-SIGNED-OUT | `CKContainer accountStatus` = `CKAccountStatusNoAccount`; sync daemons idle; iCloud Drive (`bird`) not enabled: the Finder sidebar shows no iCloud | cloudd, bird, ckdiscretionaryd, cloudphotod |
| FINDMY-OFF | Find My: signed out, no devices/items; beacons off | findmy.*, searchpartyd |
| SIRI-DISABLED | Siri off, no assistant: `Siri` preference pane shows Siri off | assistantd, corespeechd, sirittsd |
| STORE-SIGNED-OUT | App Store: signed-out state, no purchases, updates "none" | appstored, storeassetd, commerce |
| MDM-UNENROLLED | `mdmclient`: not enrolled (profiles list empty) | mdmclient, ManagedClient, remotemanagementd |
| TELEMETRY-SINK | accept and drop: nothing is ever sent (diagnostics, analytics to Apple); the answer is the empty acknowledgement | SubmitDiagInfo, rtcreportingd, metrickitd, appleseed.* |
| ASSET-UPDATE-NONE | "no updates", "no assets"; `mobileassetd` reports nothing available | softwareupdated, mobileassetd |
| LOCAL-INTELLIGENCE-EMPTY | on-device learning stores (Biome, duet, suggestions, knowledge): empty datasets, queries return empty | coreduetd, biomed, suggestd, proactived |
| XPC-EMPTY | accept and reply `{}` | the rest |

The measured replies go into the table as `KEY=TYPE:VALUE` (level A) or into a per-service selector table (level B) **only with evidence**: for each service, either the daemon of the Mac is observed (an XPC dump on a signed-out Mac: replace the job by our shell with `-v` under the Mac VM's SIP-off launchd, run the app that uses it, read the messages), or a client of ours is run against Apple's daemon and its replies recorded (checked both ways, rule 8a).  The Mac VM used here was signed out and idle: it proves which daemons are alive (119 cloud rows) but the replies still have to be measured; no reply has been measured in this change.

### What stays real, not a shell

Services that hold local data for apps we write (`contactsd`/AddressBook, `calaccessd`/CalendarAgent, `remindd`, `notes`) are class feature and local: Contacts, Calendar, Reminders and Notes run against our own stores (`apps/contacts`, `apps/calendar`).  Only their *sync* parts (`exchangesyncd`, `dataaccessd`, `cloudphotod`) are cloud rows.  `locationd` is common (CoreLocation answers "denied" without Wi-Fi positioning data) and `analyticsd` is already ours.

## What needs the owner

1. **Mac VM time for measurement**: the signed-out replies per service need runs on a Mac (a 16 GB VM; this session's host had 1 GB free memory and every Mac VM port busy, load average above 200).  Which Mac VM may be used for the capture runs, and may the SIP-off one swap a daemon for `emptyshelld -v` (it is reversible with `launchctl bootstrap`)?
2. **Bluetooth and Touch Bar as supported hardware** (already ruled): confirm that `BTServer.*`, `bluetoothaudiod`, `nearbyd`/`rapportd` (Continuity over Bluetooth/Wi-Fi) are in scope for the hardware tier, or later.
3. **darwinator** (agent that owns it): host special ports (`host_get_special_port`), and a look at the first-look-up race of an on-demand job (launchd).  Not touched here.
4. **Names of Apple trademarks in labels**: labels and Mach names stay Apple's (wire compatibility); only user-visible strings change (Pear Account, Pear Cloud).  No decision needed unless you want Pear-side aliases for the labels.
5. **Merges waiting**: `d feat/mds`, `Security feat/{secd,securityd,trustd}-full`, `iso feat/mds-users`: they move 6 rows from "branch" to "ours-real" (counts are re-generated by the tool).

## Files

* `d/darwin/services-inventory/`: `services.tsv`, `summary.json`, `special-ports.tsv`, `program-wire.tsv`, `shell-system.tab`, `shell-user.tab`, `build-table.py`, `rules.py`, `state.py`, `scan-cache-names.py`, `README.md`, `test/run.sh` (CI fixture), workflow `services-inventory.yml`.
* `d/darwin/emptyshell/`: `emptyshelld.c`, `build.sh`, `README.md`, `test/{client.c,lab.sh,parse-test.*}`, workflow `emptyshell.yml`.
* Scratch (not in a repository): the plists and Info.plists copied from the Mac VM, `launchctl print` dumps, the cache name index: `~/.pear/tmp/svcinv/`.
