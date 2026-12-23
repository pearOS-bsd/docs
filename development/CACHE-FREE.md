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
| 4 | our `coreservicesd` in use | not started here | |
| 5 | our `cfprefsd` | not started here | |
| 6 | Swift runtime | not started here | |
| 7 | Core Foundation under the real programs | not started here | |

Items 2 to 7 are other agents' work; update the table when they report.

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
