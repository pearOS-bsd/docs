# Running without the Mac cache disk

The cache disk (`MACCACHE`, made by `macdeps` from the owner's own Mac) is a development shortcut.  The product must not need it
(owner, 2026-12-15).  This page is the status list of the plan of 2026-12-23 (items 1 to 7) and the evidence for each item.
Rules for every item: do what Apple does, with evidence; no ISO is built for an item; both switches stay (`own` and `mac`) so a
change can be compared against the Mac's own file.

## Status

| # | item | state | branch (2026-12-23) |
|---|---|---|---|
| 1 | ICU data and feature flags | **done, verified on a booted system** ("Booted system" below); merged | `feat/cache-free-1` in iso, macdeps, thirdparty, docs, pearos-skill |
| 2 | `Certificates.bundle` and the Valid database | **done, verified on a booted system**: open 158 anchors, Valid database and supplementals over https; EV roots stay Apple's | merged |
| 3 | fonts | plan only: the Bucharest family of the `fonts` repo (OFL fonts renamed); no font files yet | |
| 4 | our `coreservicesd` in use | **done and default** (`AUTO` runs ours): Dock and Finder behave the same on it as on the Mac's; 10051 and Apple's three cacheable factories not served | `feat/cache-free-4` in d, iso, research, docs, pearos-skill |
| 5 | our `cfprefsd` | **done**: no fallback to the Mac's anywhere | `feat/rm15` |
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

What ours does now (`d/darwin/coreservicesd`): every routine of the four subsystems except ServerStatus 10051: check-in, session uid, FindService, the connection protocol of the universe, the system universe from the mounts and a copied universe per uid, volume records, node entries (names,
hashes, sorted chains, file ids), FileIDTree 17019-17035, CSSeed, the Cacheable routines (no factory is served, see below), and volumes that follow mounts and unmounts.

Verified:

* **Apple's daemon against ours** (`csd-univ`, lab VM): session root, FileIDTree root and the volume record of "/" byte for byte equal; non-ASCII names (`ÄÖÜȘ`, `İSTANBUL`, `StraßeẞȺx`,
  `ΟΔΟΣ`) get the same hashes, flags and file ids, also when asked again in another case (CarbonCore lower-cases with `u_strToLower` and compares with `UCCompareTextNoLocale(0x1000008)`;
  ours calls the same two functions).
* **The real Finder and Dock** (private VM, ISO 46 + Mac cache disk, our binary put where the Mac's is, a fresh login): same desktop, icons and Dock; a Finder window with the sidebar volume;
  New Folder, rename and Move to Trash work.  `csd-univ`, `FSPathMakeRef` / `FSGetVolumeInfo` / `FSGetCatalogInfo` of 14 paths (as root and as the user) and `open` of files and
  applications give the same output with both daemons (only addresses differ).
* **Mounts**: a memory disk mounted and unmounted appears in and leaves the volume lists of the system universe and of a user's (kernel `EVFILT_FS`).  Apple's daemon is told by the notify
  keys `com.apple.system.kernel.mount` / `unmount` and by DiskArbitration; nothing posts those keys on pearOS.
* **CacheableGetData** of a handle that names nothing: the reply is laid out as Apple's (`csd-probe` against both).  Apple's daemon of 26.7.2 exits on some of these requests; ours answers.

**Third round (2026-12-23):**

* **17036-17039** (UpdateDirCache, BeginTransaction, EndTransaction, AddEnumerationCacheEntry) are served as CarbonCore does them.  `csd-univ ... tx` drives them against both
  daemons: same replies, same paths, and after a rename transaction ends the new name has the old file id on both.
* **DiskArbitration** (disk appeared, disappeared, description changed) is a second source of volume changes next to `EVFILT_FS`.
* **The item the Finder kept after an unmount** is not the daemon's: a manual `umount` leaves the empty directory in `/Volumes`, and the Finder shows it with Apple's daemon too.
  With the directory removed (what `diskutil unmount` does on a Mac) the item goes, with either daemon.
* **Mounts (darwinator, `fix/visible-mounts`)**: a Mac lists every mount, a tmpfs too (measured: `mount_tmpfs`, own device, root id 2, and Apple's daemon makes a volume record for it).
  darwinator hid all tmpfs mounts.  Now only the live image's own overlays (nullfs, tmpfs at system places and homes) and the boot partitions stay hidden, a user's mount is a volume.
  `/dev` answering -36 is what a Mac answers.

**Not done:**

* ServerStatus 10051 (a root-only diagnostics dump of the daemon's own state).
* The three Cacheable factories of Apple's (`ComponentMgr`, `CLVCacheable`, `FSReservation`).  The stack asks for `CLVCacheable`; ours returns no handle, CarbonCore then gets -50 from
  CacheableGetData and builds the table itself (`ScanForGnomes`, seen in the decompiled client): the same result, computed in each process instead of once.
  `ComponentMgr` is the registry of the Component Manager, `FSReservation` answers `FSReservationCreate`; a program that uses them gets an error.
* Directories of more than 16 entries (Apple makes a tree, ours a chain); 32-bit and big-endian clients; the storage of removed records is not reused.

Smoke check of the final daemon (private VM, ISO 46, put at the Mac's path before the first login): desktop, Dock and Finder as before, New Folder and rename work, a mounted memory
disk enters and leaves the volume list, the daemon did not exit.

**Not verified**: no ISO was built; the full 38-scenario Finder run was not done (owner: not now).  The darwinator change was verified by its CI test (FreeBSD x86-64 and arm64,
module loaded at run time), not in the pearOS image.  Seen while trying: a darwinator of today's main loaded by the **boot loader** (`load ... darwinator.ko` at the prompt) panics the
ISO's kernel in `wsbsd_gpu` time (jump to address 0, first process after the GPU driver); the image loads it at run time (rc), so this path is not used; cause not looked for.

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

`/usr/share/langid/langid.inv` (27 MB, CoreNLP's language identifier) is also read; it is not ICU.  Ours since 2026-12-23: section "Language identification".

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
* `/var/db/timezone` (tz update assets) and the other items of `system-resources.sh` still come from the cache disk.

## Booted system (2026-12-23)

No ISO was built.  A private QEMU VM booted the ISO of 2026-12-19, its root was copied to a UFS disk, the files of current `main`
(darwinator module, launchd, the `d/darwin` daemons and jobs, trustd, rc scripts, accounts, entitlements, ICU data, feature flags, time zones)
were laid over it as `build.sh` installs them, and the machine booted from that disk with the usual cache disk.

| check | result |
|---|---|
| desktop | Finder, Dock, menu bar, widgets drawn with glass; feature flags read from the image's `/System/Library/FeatureFlags` |
| `NSDateFormatter` (en_US, ro_RO, ja_JP, th_TH, zone Europe/Bucharest), 4 flag queries | identical to macOS 26.7.2; `ktrace` shows our `icudt78l.dat`, `/etc/localtime`, `/var/db/timezone` |
| `mdfind -name` | runs and exits 0; no results: the image has no `mds` |
| `defaults write` / `read`, CFPreferences probe, `NSUserDefaults` KVO between two processes | our `cfprefsd` (agent and daemon, started on demand); files mode 0600; same KVO output as the Mac |
| trustd | `com.apple.trustd` and `.agent` started on demand; `com.apple.dnssd.service` (d's mdnsresponder) started |
| Valid database | fetched from `valid.apple.com`, version 71, generation 7, 72 MB; supplementals asset installed |
| 8 public chains (SSL policy, and with revocation + details) against macOS 26.7.2 | all lines equal after the first update except ExtendedValidation / OrganizationName of the two EV sites (EV roots are OS-image data) |

Found and fixed: on a UFS root (an installed system) `dyldcheck` hung the boot for good: darwinator's `fsgetpath` looked up an id of the
msdos cache disk as an inode of the root file system and walked the path of that garbage vnode with the vnode locked (darwinator
`fix/fsgetpath-ufs`).

### Time zones

`/var/db/timezone` no longer is missing: `iso/tools/tzdata.sh` compiles IANA's tzdata 2026f (public domain) into
`/usr/share/zoneinfo.default`; `rc.d/wsbsd_overlay` puts it in `/var/db/timezone/tz/2026f.1.0/zoneinfo` with the Mac's `zoneinfo` link, and
`/etc/localtime` links into it.  Against the Mac's tree: same file names, `zone.tab`, `iso3166.tab`, `leapseconds` byte identical, every zone has
the same transitions 1970-2040; 209 of 604 files differ in bytes (history before 1970 / encoding).  `icutz` is not provided: the ICU data file
already holds 2026f.

### Still from the Mac

`/usr/share/langid/langid.inv`: replaced later the same day, see below (not yet run on a booted system).


## Language identification (`langid.inv`)

Reader: `liblangid` (in the shared cache), used by CoreNLP for `CFStringTokenizerCopyBestStringLanguage` and
`NSLinguisticTagger`.  `NLLanguageRecognizer` uses another model and is not covered.  The format was read from `liblangid`
with Ghidra: a double array trie over UTF-16LE n-grams, one byte per language per n-gram, the sums are compared
(`thirdparty/langid/FORMAT.md`).

Ours: `thirdparty/langid` trains the same 36 languages from Tatoeba (CC BY 2.0 FR) and Common Voice sentences (CC0);
release `langid-1`; the data is CC BY 2.0 FR.  Nothing of Apple's file is used or stored.

| where | own (default) | Mac's file |
|---|---|---|
| `iso/build.sh` (`tools/langid.sh`) | `LANGID=own`: real directory, SHA-256 of `langid.inv` pinned | `LANGID=mac`: link to the cache disk |
| `macdeps/system-resources.sh` | does not copy `langid` | `LANGID_FROM_MAC=1` |

Measured with Apple's reader (macOS 26.7.2, `APPLE_FRAMEWORKS_ROOT`), 10 800 strings of 36 languages in four lengths:
the same answer as with the Mac's file for **89.2 %** (one word 67.9 %, about 3 words 92.2 %, a sentence 96.8 %, long 99.9 %;
about 87.9 % without ko, he, el, th, which the script decides).  Right answers: the Mac's file 85.9 %, ours 90.0 %.  The lab
VM with our file gives the same 10 800 answers as the Mac with our file.  Details: `thirdparty/langid/README.md`.

Not verified: a booted image with our file (Spotlight typing), `copyPossibleLanguageStrings` (the list of several languages),
text from real user input (the test strings are Tatoeba, Common Voice and UDHR sentences and cuts of them).
