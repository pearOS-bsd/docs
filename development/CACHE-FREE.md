# Running without the Mac cache disk

The cache disk (`MACCACHE`, made by `macdeps` from the owner's own Mac) is a development shortcut.  The product must not need it
(owner, 2026-12-15).  This page is the status list of the plan of 2026-12-23 (items 1 to 7) and the evidence for each item.
Rules for every item: do what Apple does, with evidence; no ISO is built for an item; both switches stay (`own` and `mac`) so a
change can be compared against the Mac's own file.

## Status

| # | item | state | branch (2026-12-23) |
|---|---|---|---|
| 1 | ICU data and feature flags | **done in code, verified on the lab VM and against the Mac** (details below); not run on a booted image | `feat/cache-free-1` in iso, macdeps, thirdparty, docs, pearos-skill |
| 2 | `Certificates.bundle` and the Valid database | not started here; trustd work is on `feat/trustd-anchors` | |
| 3 | fonts | plan only: the Bucharest family of the `fonts` repo (OFL fonts renamed); no font files yet | |
| 4 | our `coreservicesd` in use | **partly done, not 1:1 yet; ours is not the default** (details below); builds and installs in the image, switch `wsbsd_coreservicesd_enable` | `feat/cache-free-4` in d, iso, research, docs, pearos-skill |
| 5 | our `cfprefsd` | not started here | |
| 6 | Swift runtime | not started here | |
| 7 | Core Foundation under the real programs | not started here | |

Items 2 to 7 are other agents' work; update the table when they report.

## Item 4: our coreservicesd

`coreservicesd` is the CarbonCore server (sessions, the shared FileIDTree "universe" with the volume list and the file ids, the shared cache, seeds), not Launch Services.  The image used the Mac's binary from the
cache disk, or a stand-in that only holds the service name (then every CarbonCore client aborts: `CARBONCORE__ABORTING_BECAUSE_THIS_PROCESS_COULD_NOT_CHECKIN_WITH_CORESERVICESD`).

What was mapped (decompiled with Ghidra from CarbonCore 26.7.2, compared on the lab VM with the Mac's daemon; full layout and the 42-routine table in `research/docs/CORESERVICESD-WIRE.md`):

* four MIG subsystems on one Mach service (`com.apple.CoreServices.coreservicesd`): SharedCacheSession 10010-10019, SharedCache 10050-10054, CSSeed 13004-13008, FileIDTreeStorageServer 17020-17039;
* the universe: blocks of 8 / 0x40 / 0x200 / 0x1000 bytes in up to 64 segments per domain, 32-bit references, a per-client segment table, the header page `H`, the session root entry, the FileIDTree root (two node-id trees,
  volume list, last volume reference number), and one 0x15c-byte volume record per mount (statfs copy, capabilities, supported attributes, UUID, string entries);
* files and preferences: **none** written (the Mac's daemon, root, opens only an FSEvents descriptor; `lsof` on a Mac VM); Mach services: only the one above; entitlements `com.apple.private.vfs.fsevents-watcher`,
  `com.apple.system-task-ports.token.control`; it listens to `com.apple.system.kernel.mount/unmount/mountupdate` and to DiskArbitration, and runs in a sandbox.

What ours does now (`d/darwin/coreservicesd`, 33 of the 42 ids of the 4 subsystems, second round 2026-12-23): check-in, session uid, FindService, the whole connection protocol of the universe (10054, 10052, 10053), the system universe from the mounts and a
copied universe per uid, volume records with the IOKit and DiskArbitration fields and the FSEvents id, node entries (names, hashes, sorted chains, file ids), FileIDTree 17019-17035 (BootGUID, vref numbers, InitVCBFields, volume flags and attributes, GetByRelativePath, node type and valence), CSSeed
(KERN_FAILURE as Apple's), "no cacheable" answers for 10011 / 10012.

Checked both ways:

* **Apple's daemon against our tool** (`csd-univ`): the session root entry, the FileIDTree root entry and the volume record of "/" are byte for byte equal in ours and in Apple's after the same requests (InitVCBFields included); the only differing bytes are the free-space counters
  of the statfs copy (the disk fills between the two runs).  Dumps: `research/docs/csd-universe/`.  The statfs flags of "/" (`0x4480d001`) were measured on a Mac VM and on the lab VM: equal, darwinator needs no change.
* **Apple's CarbonCore against our daemon** (`csd-capi`, one process): `FSPathMakeRef` and `FSGetCatalogInfo` of 9 paths (real and missing) and `FSGetVolumeInfo` index 1..3 give the same answers as the Mac's coreservicesd (diff of the outputs).
* GetByRelativePath: the ids of a path (0x10..0x13 below the root) equal Apple's; the node entries themselves (hashes) were compared by code reading only, not byte for byte (the probe sees stale memory on Apple's daemon after a request).
* the switch: `iso/test/coreservicesd-switch.sh` (CI) and `d/darwin/coreservicesd/test/selftest.sh` (on a pearOS system).

**Not done, so ours is not the default** (`AUTO` still takes the Mac's when the disk has it, and ours when it has not; `own` forces ours):

* Dock and Finder were **not** run on ours (the lab VM has one bootstrap port and other agents' stacks use it; a stack needs WindowServer, notifyd, cfprefsd, lsd ... started without killing theirs).  Without that run AUTO cannot be changed.
* the Cacheable data routines 10013-10018, ServerStatus 10051 (a diagnostics dump), UpdateDirCache / BeginTransaction / EndTransaction / AddEnumerationCacheEntry (17036-17039);
* mount / unmount notifications (volumes are read at the start and again when a device or mount path is not found) and the DiskArbitration feed;
* names with non-ASCII bytes (Apple lower-cases with ICU: hashes differ), directories of more than 16 entries (Apple makes a tree, ours a chain), the 32-bit and big-endian clients;
* the -43 on other mounts and the -600 of LSOpenCFURLRef (STATE.md) were not re-tested.

**Not verified**: no ISO was built; `build.sh` of the iso was not run end to end.

## Item 1: what the Mac's programs read

Observed with `ktrace -t cn` on the lab VM (FreeBSD 14.5 + darwinator; Apple's own libraries from the shared cache), and
against the real macOS 26.7.2 (25G332) VM.  A VM with Apple's files shows what is opened; the file list of a Mac comes from `ls`.

### ICU

| path | what | on a Mac | in our image |
|---|---|---|---|
| `/usr/share/icu/icudt78l.dat` | ICU 78.1 data package, 4992 items, 35 444 880 bytes | yes | ours: 35 444 512 bytes, built from Apple's ICU source (`thirdparty/icu`, release `icu-78.1`) |
| `/usr/share/icu/icutzformat.txt` | 3 bytes, `44l` (format of the time zone update data); ICU reads it only when `/var/db/timezone/icutz` exists | yes | ours: the same 3 bytes (same SHA-256) |
| `/usr/share/icu/icudt78l/*.res` ... | probed first, file by file, and missing on a Mac too: ICU falls back to the `.dat` | no | no |
| `/var/db/timezone/icutz/icutz44l.dat`, `/var/db/timezone/zoneinfo` | time zone update (a system asset, tz 2026f on this Mac) | yes (symlinks into `/var/db/timezone/tz/2026f.1.0`) | not in the image (not a cache disk file; next step) |

`/usr/share/langid/langid.inv` (27 MB, CoreNLP's language identifier) is also read; it is not ICU and is still taken from the cache disk.

Compared item by item (`thirdparty/icu/tests/datcompare.py`): 4987 of 4992 items are byte identical.  The five that differ:

* `zoneinfo64.res`, `metaZones.res`, `timezoneTypes.res`, `windowsZones.res`: Apple's file holds tz 2025b, ours 2026f.  A Mac applies 2026f from `/var/db/timezone`, so the answers equal ours (below).
* `brkitr/thaidict.dict`: Apple's trie has 26 394 words, ours 26 393 (read with ICU's `BytesTrie::Iterator`); the missing one is U+0E43 U+0E14 U+0E46.  Our source tag (`ICU-76142.5.1.200`) is older than the data of macOS 26.7.2.  Not edited.

Behaviour, with Apple's own libicucore (from the shared cache) and `ICU_DATA` pointing at our file:

| program | result |
|---|---|
| `icudiff` (thirdparty/icu/tests, 8385 lines: number, date, collation, break iterators, transliteration, plural rules ...) on the real Mac 26.7.2 | reference |
| the same on the lab VM with our data file | **0 of 8385 lines differ from the Mac**; ktrace shows `<dir>/icudt78l.dat` opened |
| the same on the lab VM with Apple's data file | 1 line differs: `tzdata 2025b` against the Mac's `2026f` |
| `foundationdiff` (NSDateFormatter, NSNumberFormatter, NSMeasurementFormatter ...), Apple's Foundation | first 120 lines identical to the Mac (the 17 `enumerateSubstrings ByWords` lines give nothing on the VM with Apple's data file as well: not an ICU data matter) |
| Apple's `/usr/bin/mdfind -name zzz` with our data file | runs, exit 0 (opens our `icudt78l.dat`); no mds is running in that test, so it checks the client only |

### Feature flags

Reader (`libsystem_featureflags`, `os_feature_enabled_impl(domain, feature)`): on every call it looks, in this order, for
`/System/Library/FeatureFlags/{Global,GlobalDisclosures,Profiles,ProfilesDisclosures,Settings,SettingsDisclosures}.plist`,
`.../Domain/<domain>.plist`, the same under `Unified/`, the same under `/Library/Preferences/FeatureFlags/`, and
`/System/AppleInternal/Library/FeatureFlags/GlobalDisclosureOverrides.plist`, the variant plists in `/System/Library/CoreServices`,
`/var/db/os_variant_override`, `/var/db/disableAppleInternal`, a ConfigurationProfiles setting and the shm `/com.apple.featureflags.shm`.
Without the shm (our case; init_featureflags is not run) there is no cache: the files are read again every call.

A macOS 26.7.2 install has only these files in `/System/Library/FeatureFlags`: `Global.plist`, `GlobalDisclosures.plist`, 500 `Domain/*.plist`
and 5 `Unified/Domain/*.plist` (507 files, 1.8 MB).  `/Library/Preferences/FeatureFlags`, `/System/AppleInternal`, the variant plists and
the other probed names do not exist on a Mac.

Contents (3586 values in 507 files): a flag is `<flag>: {Enabled: bool}` (740) or `{DevelopmentPhase: "FeatureComplete"}` (2597), `Global.plist`
nests one level more (`<domain>/<flag>`), `GlobalDisclosures.plist` holds `DisclosureRequired`, `Disclosed` and ids; 94 files are an empty dictionary.
Examples the desktop depends on: `CryptoTokenKit` `UseTokens` and `RegisterTokens` Enabled, `Security` `EnableSecureObjectSync` Enabled,
`EarlyAnchorExpiration` FeatureComplete, `IconServices` `EnhancedGlass` and `SolariumCornerRadius` FeatureComplete (they gate Liquid Glass icons;
2026-11-30: without any file `AAFeatureFlags isSolariumEnabled` is 0 and there is no glass UI).

**The table of every flag with its evidence**: `iso/data/featureflags/flags.tsv` (3684 rows: file, path, type, value) and
`iso/data/featureflags/sources.tsv` (for each of the 507 files: SHA-256 and size of the Apple file it was observed in, macOS 26.7.2 build 25G332).
The image writes its files from this table (`iso/tools/featureflags.py gen`), the XML is ours (plistlib), the values are the observed facts.

Verification:

* `featureflags.py verify` against the Mac's tree: 507 files, 0 differ (value by value; the bytes differ because the XML is written by us).
* A probe program (`os_feature_enabled_impl`, compiled on the Mac, run on the Mac and on the lab VM) asks for 3341 (domain, flag) pairs of the table plus 3 unknown names.
  The Mac answers 3330 yes and 11 no.  The lab VM with Apple's tree gives the same 3341 answers; **with our generated tree swapped in, the same 3341 answers** (ktrace: our `Domain/*.plist` were opened).
  Negative control: with `CryptoTokenKit.plist` emptied the probe answers no for `UseTokens`.
* `iso/test/featureflags.sh` (CI, `checks.yml`): gen, then dump gives the table back, 507 files, named flags present.

## The switches

| where | own (default) | Mac's file (to compare) |
|---|---|---|
| `iso/build.sh` | `ICU_DATA=own`: `/usr/share/icu` is a real directory from the release tarball, SHA-256 of `icudt78l.dat` pinned | `ICU_DATA=mac`: link to the cache disk |
| `iso/build.sh` | `FEATUREFLAGS=own`: files written into `/System/Library/FeatureFlags` | `FEATUREFLAGS=mac`: the directory stays empty |
| `rc.conf` `wsbsd_featureflags` | `AUTO` (own files; the disk's only when the image has none) or `own` | `mac`: the disk's files laid over the image's |
| `macdeps/system-resources.sh` | does not copy `icu` | `ICU_FROM_MAC=1` |
| `macdeps/feature-flags.sh` | not needed | kept for comparing and for refreshing `flags.tsv` for a new macOS |

## Not verified

* No ISO was built (rule) and `build.sh` was not run end to end: the new steps were run alone (gen, verify, tarball checks) and `sh -n` passes.
  The boot path (`wsbsd_macdeps`) was not run; the glass UI was not looked at on a booted image with the own files.
* The probe covers the answers of `os_feature_enabled_impl` for `Global`, `Domain` and `Unified/Domain` flags.  `GlobalDisclosures.plist` (read by another API) and the `Unified` API were not probed separately.
* `thaidict.dict` lacks one word against Apple's file; the other Thai text in `icudiff` is identical.
* The Mac reference was a read-only look at a Mac VM of another agent (snapshot overlay); the shared Mac VM on port 2229 was off and not started (memory).
* `/var/db/timezone` (tz update assets), `langid.inv`, and the other items of `system-resources.sh` still come from the cache disk.
