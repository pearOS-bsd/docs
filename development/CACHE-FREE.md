# Running without the Mac cache disk

The cache disk (`MACCACHE`, made by `macdeps` from the user's own Mac) is a development shortcut. The product must not
need it. It still does: the desktop's frameworks come from it. This page lists what is already ours.

Each replacement does what Apple does, with evidence, and keeps a switch (`own` / `mac`) so it can be compared with
the Mac's file.

## State

| item | state |
|---|---|
| ICU data and feature flags | ours, default; verified on a booted system |
| `Certificates.bundle` and the Valid database | ours: built from Apple's open security_certificates (290 anchors, EV, CT, pinning); Valid database and supplementals over https |
| time zones | ours, default |
| language identification (`langid.inv`) | ours, default; not run on a booted image |
| fonts | ours in the image; with the cache disk the Mac's are copied over them ([FONTS.md](FONTS.md)) |
| `coreservicesd` | ours, default |
| `cfprefsd` | ours only, no fallback to the Mac's |
| runtime libraries (libobjc, libdispatch, libc++) | ours, default |
| open-source libraries of the cache | ours, default ([CACHE-LIBS-OPEN.md](CACHE-LIBS-OPEN.md)) |
| Swift runtime | ours, default in the image scripts; no ISO built with it |
| libSystem | built, installed aside, not the default |
| Core Foundation | built, installed aside, not used by the programs |
| frameworks (Foundation, AppKit and the rest) | from the cache disk |

No ISO has been built with all of these.

## The switches

| where | own (default) | Mac's file |
|---|---|---|
| `iso/build.sh` | `ICU_DATA=own`: `/usr/share/icu` from the release tarball, SHA-256 of `icudt78l.dat` pinned | `ICU_DATA=mac` |
| `iso/build.sh` | `FEATUREFLAGS=own`: files written into `/System/Library/FeatureFlags` | `FEATUREFLAGS=mac` |
| `/etc/pearos.conf` `wsbsd_featureflags` | `AUTO` (own files; the disk's only when the image has none) or `own` | `mac`: the disk's files over the image's |
| `iso/build.sh` (`tools/langid.sh`) | `LANGID=own`, SHA-256 of `langid.inv` pinned | `LANGID=mac` |
| `macdeps/system-resources.sh` | does not copy `icu` or `langid` | `ICU_FROM_MAC=1`, `LANGID_FROM_MAC=1` |
| `macdeps/feature-flags.sh` | not needed | for comparing, and for refreshing `flags.tsv` for a new macOS |

## coreservicesd

`coreservicesd` is the CarbonCore server (sessions, the shared FileIDTree "universe" with the volume list and file
ids, the shared cache, seeds), not Launch Services. Without it every CarbonCore client aborts
(`CARBONCORE__ABORTING_BECAUSE_THIS_PROCESS_COULD_NOT_CHECKIN_WITH_CORESERVICESD`). Ours is `d/darwin/coreservicesd`.
Layout and the 42-routine table: `research/docs/CORESERVICESD-WIRE.md` (from CarbonCore 26.7.2).

* Four MIG subsystems on the one Mach service `com.apple.CoreServices.coreservicesd`: SharedCacheSession 10010-10019,
  SharedCache 10050-10054, CSSeed 13004-13008, FileIDTreeStorageServer 17020-17039.
* The universe: blocks of 8, 0x40, 0x200 and 0x1000 bytes in up to 64 segments per domain, 32-bit references, a
  per-client segment table, the header page, the session root entry, the FileIDTree root (two node-id trees, volume
  list, last volume reference number) and one 0x15c-byte volume record per mount.
* Apple's daemon writes no files or preferences (it opens an FSEvents descriptor), has only the one Mach service, the
  entitlements `com.apple.private.vfs.fsevents-watcher` and `com.apple.system-task-ports.token.control`, listens to
  `com.apple.system.kernel.mount/unmount/mountupdate` and DiskArbitration, and runs in a sandbox.

Ours serves every routine except ServerStatus 10051, and one of the three cacheable factories, `FSReservation` (file name
reservations). Verified against Apple's daemon:

* `FSReservationCreateWithPath` / `Acquire` / `Relinquish` through Apple's CarbonCore: the same output, on macOS 26 (CI) and
  on pearOS.

* Session root, FileIDTree root and the volume record of `/` are byte for byte equal. Non-ASCII names get the same
  hashes, flags and file ids, in either case (both use `u_strToLower` and `UCCompareTextNoLocale(0x1000008)`).
* With the real Finder and Dock: same desktop; New Folder, rename, Move to Trash; `FSPathMakeRef`, `FSGetVolumeInfo`,
  `FSGetCatalogInfo` and `open` give the same output.
* Mounts and unmounts enter and leave the volume lists (`EVFILT_FS` and DiskArbitration). Apple's daemon is told by the
  notify keys, which nothing posts on pearOS.
* A Mac lists every mount, tmpfs included. darwinator hides only the live image's own overlays and the boot partitions.
* The Finder keeps an item after a manual `umount` because the empty directory stays in `/Volumes`; Apple's daemon does
  the same.

Not done: ServerStatus 10051; two of Apple's cacheable factories (`ComponentMgr`, `CLVCacheable`;
CarbonCore then builds the CLV table itself, and users of the Component Manager get an error); directories of more than
16 entries as trees; 32-bit and big-endian clients; reuse of removed records' storage. The 38-scenario Finder run was
not done with it.

## ICU data

| path | what | ours |
|---|---|---|
| `/usr/share/icu/icudt78l.dat` | ICU 78.1 data package, 4992 items | built from Apple's ICU source (`thirdparty/icu`, release `icu-78.1`) |
| `/usr/share/icu/icutzformat.txt` | `44l`; read only when `/var/db/timezone/icutz` exists | the same 3 bytes |

The `icudt78l/*.res` files probed first are missing on a Mac too.

`thirdparty/icu/tests/datcompare.py`: 4987 of 4992 items are byte identical. `zoneinfo64.res`, `metaZones.res`,
`timezoneTypes.res`, `windowsZones.res` differ because Apple's file holds tz 2025b and ours 2026f (a Mac applies 2026f
from `/var/db/timezone`). `brkitr/thaidict.dict` lacks one word (U+0E43 U+0E14 U+0E46) because our source tag is older.

With Apple's libicucore and `ICU_DATA` pointing at our file, `icudiff` gives 8385 of 8385 lines equal to the Mac's.
With Apple's data file one line differs (`tzdata 2025b`). Apple's Foundation formatters give the same output.

## Feature flags

`os_feature_enabled_impl(domain, feature)` of `libsystem_featureflags` reads, on every call without the shm
`/com.apple.featureflags.shm`, `/System/Library/FeatureFlags/{Global,GlobalDisclosures,Profiles,Settings,...}.plist`,
`Domain/<domain>.plist`, `Unified/`, the same under `/Library/Preferences/FeatureFlags/`, the variant plists in
`/System/Library/CoreServices` and a few override paths.

macOS 26.7.2 has only `Global.plist`, `GlobalDisclosures.plist`, 500 `Domain/*.plist` and 5 `Unified/Domain/*.plist`
(507 files). A flag is `<flag>: {Enabled: bool}` or `{DevelopmentPhase: "FeatureComplete"}`; `Global.plist` nests one
level more. The desktop depends for example on `CryptoTokenKit` `UseTokens` and `RegisterTokens`, `Security`
`EnableSecureObjectSync` and `EarlyAnchorExpiration`, `IconServices` `EnhancedGlass` and `SolariumCornerRadius`
(without any file there is no glass UI).

The image writes its files from `iso/data/featureflags/flags.tsv` (3684 rows: file, path, type, value);
`sources.tsv` has the SHA-256 and size of each Apple file the values were observed in (25G332).
`iso/tools/featureflags.py gen|verify`; CI `iso/test/featureflags.sh`. `verify` against the Mac's tree: 507 files,
0 differ in value. A probe of 3341 (domain, flag) pairs gives the same answers on the Mac and with our tree.
`GlobalDisclosures.plist` and the `Unified` API were not probed separately.

## Time zones

`iso/tools/tzdata.sh` compiles IANA tzdata 2026f (public domain) into `/usr/share/zoneinfo.default`. The boot task
`wsbsd_overlay` puts it in `/var/db/timezone/tz/2026f.1.0/zoneinfo` with the Mac's `zoneinfo` link, and
`/etc/localtime` links into it. Against the Mac's tree: same file names; `zone.tab`, `iso3166.tab`, `leapseconds`
byte identical; every zone has the same transitions 1970-2040; 209 of 604 files differ in bytes (history before 1970,
encoding). `icutz` is not provided: the ICU data file already holds 2026f.

## Language identification (`langid.inv`)

Read by `liblangid` (in the cache) for CoreNLP's `CFStringTokenizerCopyBestStringLanguage` and `NSLinguisticTagger`
(`NLLanguageRecognizer` uses another model). The format is a double array trie over UTF-16LE n-grams, one byte per
language per n-gram, sums compared (`thirdparty/langid/FORMAT.md`).

Ours: `thirdparty/langid` trains the same 36 languages from Tatoeba (CC BY 2.0 FR) and Common Voice (CC0); release
`langid-1`, data CC BY 2.0 FR. With Apple's reader on 10,800 strings it gives the same answer as the Mac's file for
89.2 % (one word 67.9 %, about 3 words 92.2 %, a sentence 96.8 %, long 99.9 %). Right answers: the Mac's file 85.9 %,
ours 90.0 %.

Not verified: a booted image with our file, `copyPossibleLanguageStrings`, real user input.
