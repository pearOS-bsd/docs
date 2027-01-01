# LaunchServices.framework

Our replacement of `CoreServices.framework/.../LaunchServices.framework`. Code: repository CoreServices, directory `LaunchServices/`. The daemons (`lsd`, `launchservicesd`) and the `open` tool are in the repository LaunchServices. Wire and file formats: research `docs/LAUNCHSERVICES-WIRE.md`.

## State (2026-12-29)

| part | file | checked against Apple |
|---|---|---|
| `UTType...` C API, `kUT...` constants | `uttype.c`, `constants.c`, `dynamic.c` | 42588 lines, 0 differences (macOS 26.7.2) |
| applications of a bundle identifier; default and all handlers of a type, URL scheme, URL, file | `apps.c` | 467 lines, 0 differences on macOS 26.7.2 (Mac's database) and on pearOS (Apple's framework and ours over our lsd) |
| `LSOpenCFURLRef`, `LSOpenFromURLSpec`, `LSOpenURLsWithRole`, `LSOpenApplication`, `LSOpenFSRef`, `LSOpenFromRefSpec` | `open.c` | macOS 26.7.2 and a pearOS desktop session: results and events received by a probe application equal (document with application, by type, URL by scheme, reopen, cold launch, launch arguments, two errors); `LSOpenURLsWithRole`, `LSOpenFSRef`, `LSOpenFromRefSpec` are not tested |
| 135 other string constants | `lsconstants.c` | equal on macOS and pearOS |
| `LSASN` and application information SPI (client of launchservicesd) | `lsapp.c` | 33 lines equal on macOS; on pearOS equal except that Apple's `_LSCopyMatchingApplications` answers nothing there while ours finds the Finder |
| `LSRecord`, `LSBundleRecord`, `LSApplicationRecord` (by identifier and URL; identifier, URL, executable, versions, names) | `lsrecord.m` | 112 lines equal on macOS; equal on pearOS |

`sh LaunchServices/test/run.sh OUT` on a Mac with a login session runs the three comparisons.

## Order of handlers (`apps.c`)

Decompiled from `LaunchServices::BindingEvaluation` of 26.7.2 (Zword). Claims of the type and of its tags form one group, claims of the types it conforms to a second one; a wildcard parent type (flag 0x200) passes no claims down. Inside a group `compareBindings` decides: launch-disabled (such a bundle is a handler only while it is on disk), volume, Apple default claim, non-wildcard claim, role, handler rank, type before tag, directory class, Apple bundle, version of equal identifiers, identifier, path. The user's choice (`HandlerPref`) goes first. Bundles in temporary directories are never offered.

Observed, not decompiled: an application type has no handler; claims of tags do not apply to folders and volumes. The applications of one identifier are grouped at the place of the best one, newest first (seen with seven Xcode on a GitHub runner).

Open: on that runner, applications whose claims tie at the end of a file's list come in another order than Apple's (Instruments of several Xcode, Chrome and Chrome for Testing). CI compares that tail as a set (`PEAR_LS_UNORDERED_TAIL`); on a normal Mac the comparison is strict.

## The launch (`open.c`)

A running application (launchservicesd 331, 360) gets `odoc`, `GURL` or `rapp`. Otherwise: ASN (120), AE.framework's hint to appleeventsd, `RBSLaunchRequest` of RunningBoard, launchservicesd 600, then the event to the hinted port or to the process id. A command line process without entitlements may launch through RunningBoard on macOS.

On a Mac, Apple's framework hands the open of a command line caller to CoreServicesUIAgent (`com.apple.coreservices.quarantine-resolver`, cmd 3); ours launches itself.

On pearOS with Apple's framework the same happens for `open` and for the Dock: our CoreServicesUIAgent (repository apps) passes the request to `+[_LSRemoteOpenCall invokeWithXPCConnection:object:]`, which needs the entitlement `com.apple.private.iscsuia`. Without cmd 3 every such open fails with -10822 (2027-01-01).

## Not done

- Bring to front, hide, `-j`, wait, slice preference, translocation and quarantine checks.
- Setting default handlers (`LSSetDefault...`), `LSRegisterURL`, `LSFindApplicationForInfo`, `LSCanURLAcceptURL`, item information.

## What replacing Apple's needs

Other images of the dyld cache (600) import 481 exports of LaunchServices; ours has 292 of them. Missing: notifications and other private `_LS...` functions, item information, IconRef functions, the other classes (`LSApplicationWorkspace`, `LSApplicationProxy`, extension records, ...) and most of the record classes' methods, and the `CoreServices` umbrella that re-exports the framework. The image installs ours aside in `/usr/local/lib/pear-coreservices`; nothing loads it.
