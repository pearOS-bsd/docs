# mds: the Spotlight metadata server

Code: repository `d`, `darwin/mds` (`mds`, `mdworker`). The goal is Apple's mds exactly: the same wire (Mach, MIG, XPC),
store and index files, tools, attributes, importers, query language, exclusions and preference files. The test method is
that of [FSEVENTSD.md](FSEVENTSD.md): Apple's clients against our daemon, output compared with macOS 26.7.2.

## Status

| part (on the Mac) | what it is | pearOS |
|---|---|---|
| `Metadata.framework` (in the dyld cache) | client library: MDQuery, MDItem, MDImporter, `_MDConfig*`, `_mds*` MIG stubs | Apple's in the image; ours (`CoreServices/Metadata`) has MDItem and MDQuery, see "Our framework" |
| `mds` | configuration, volumes, store life cycle, importer scheduling, queries | configuration calls, queries, live index, importers |
| `mds_stores` | owns the Store-V2 index files | not yet |
| `mdworker_shared`, `mdworker` | importer host | our `mdworker` runs the Mac's plug-ins; not sandboxed |
| `mdbulkimport`, `mdflagwriter`, `mdwrite`, `mdsync`, `corespotlightd`, `coreimportd` | bulk import, xattr writer, sync, CoreSpotlight | not yet |
| `mdfind`, `mdls`, `mdutil`, `mdimport`, `mdcheckschema` | tools (Apple's run unchanged) | `mdfind`, `mdls`, `mdutil -s/-a/-i/-E`; `mdimport` not yet |
| `/System/Library/Spotlight/*.mdimporter` (18) | importer plug-ins (Apple files, taken from the Mac by macdeps) | loaded and run |
| Spotlight.app, Finder search | clients of MDQuery | ours ask `MDQuery` (`apps/common/MDSearch.h`) |

## In the image

`iso/build.sh` builds `fseventsd`, `mds` and `mdworker` and installs the jobs `com.apple.fseventsd` and
`com.apple.metadata.mds` (the static keys of Apple's plists, without the two XPC activities). `/usr/bin/mdfind`,
`mdls`, `mdutil`, `mdimport` link into the cache disk, where `macdeps/system-resources.sh` puts Apple's slices and the
importers. Stores: `/`, the data volume and other disks; pseudo, memory, nullfs and union mounts are not stores. The
index is built beside the queries, which answer with what is indexed so far.

On a private VM with the current files: `mdutil -s /` answers `Indexing enabled.`; `mdfind -name`, content queries,
image size queries and `mdls` answer in 0.2 to 0.5 s after the scan (about 70,000 items, 46 to 62 MB of memory, about
30 s of CPU); live updates and content search work; Command-Space and Finder search show results. No image has been
built and booted with these changes.

Open:

* An on-demand import (`mdls` on an application) can wait 30 to 60 s ("session receive" timeouts): launchd ignores the
  job's top-level `MultipleInstances` and starts a job only on a look-up.
* The PDF importer has no `com.apple.CoreGraphics.CGPDFService`.
* Native FreeBSD programs make no file events.
* Spotlight's panel does not resign key when another application is clicked (window server).

## Jobs on the Mac

`com.apple.metadata.mds` (services `com.apple.metadata.mds`, `.legacy`, `.xpcs`, `.cachedelete`; XPC activities
`mds.repeatingHealthCheck` and `mds.abandonedIndexDeletion`), `com.apple.metadata.mds.index` (+ `.readonly`, one per
store, runs `mds_stores`), `.scan`, `.spindump`, `com.apple.msrpc.mdssvc`, `com.apple.corespotlight.receiver.coreduet`,
`com.apple.diagnosticextensions.osx.spotlight.helper`. We have the first.

## Connection and MIG

1. The client opens an XPC connection to `com.apple.metadata.mds` and sends `{message: "GetClientPort"}`; the reply has
   `clientPort`. It falls back to MIG `mdsClientCheckin` (10031) on `com.apple.metadata.mds.legacy` (implemented, not
   exercised).
2. It sends `{MSG_TYPE: "SetLanguages", LanguageArray: <md03>}` (accepted, ignored).
3. Configuration calls are raw MIG on `clientPort`. Request id N, reply N+100, header bits `0x1513`, error reply size
   0x24 with the code at +0x20; an out-of-line reply is 0x3c bytes with a return code (14009) or 0x38 without (14012);
   inline strings are `NDR(8), 0, length incl. NUL, bytes`.

| ids | routines |
|---|---|
| 10030-10040 | `mdsServerBootstrap`, `mdsClientCheckin` (10031), `mdsManageCheckin` (10032), `mdsPeerCheckin`, `mdsFetchAccessTokenIDForUID` (10036), `mdsPreheatIndex` (10038), `mdsRequestVolume`, `mdsSuspendIndexing` (10040) |
| 12000 | `mdsChannelRequest` |
| 14000-14015 | `mdsPingServer`, `mdsCopyExclusionList`, `mdsSetPathExclusion`, `mdsImportDirectory`, `mdsUserListChange` (14005), `mdsFetchFilterRules` (14006), `mdsCreateStore`, `mdsRemoveStore`, **`mdsCopyStoreAttributes` (14009)**, **`mdsSetStoreAttributes` (14010)**, `mdsIssueStoreCommand` (14011), **`mdsCopyStorePaths` (14012)**, `mdsCopyImporterUIDs` (14014), `mdsCopyImporterInformation` |
| 14016-14044 | backup calls (14016-14021), `mdsGetIndexSize`, `mdsClearStoreUUID`, mount point register and unregister (14024, 14025), `mdsFlushAuditLog`, `mdsPerf*`, `mdsFindImporterPluginPath` (14031), software update (14032, 14034), `mdsCopyImportInfo`, `mdsSetAttributesForMail` (14035), `mdsIgnoreFileOperations` (14039), `mdsHealthCheckDirectory`, `mdsPrepareForSnapshot`, `mdsWaitForServerDeath`, `mdsImportFile` (14043), `mdsCopyImporterUTTypes` |

14004, 14013 and 14036-14038 have no client stub. The three bold ones work against Apple's framework
(`_MDConfigCopyStoreAttributes`, `_MDConfigCopyStorePaths`, `mdutil`); the rest are not done. The caller of 14011 is
not known (`mdutil -p/-r/-t` do not reach it).

### md03 plist bytes (`_MDPlistBytes`)

Header `"432130dm"` (the string `md031234`), `A` = slots after the magic, `B` = slots before the table; 8-byte slots,
markers for containers and strings, inline scalars, a table of kinds at the end (`darwin/mds/mdplist.h`). Our encoder is
byte identical to Apple's `_MDPlistBytesAppendPlist` for strings, int64, bool, date, double, arrays, dicts, uuid and
empty containers (`test/plist_test.c`, 19 cases, CI on macOS). Not done: data, top level null, multi-plist blobs.

## Queries

All messages are dictionaries with a `message` key on the XPC connection; synchronous ones are answered with
`status` = 0.

| client message | reply |
|---|---|
| `openQuery` {`streamConnection` (endpoint), `params` (md03)} | `{status}`, then `queryResults` on the endpoint |
| `requestAllStoresProperties` | `plistBytes` (one md03 dict per store, with `kMDSStoreDevice`, `kMDSStoreSnapshots` (24 bytes), `kMDSStoreSupportsVolFS`, `kMDSStoreUUID`) and `storeTokens` (u64 per store: token << 32 \| 0x0ade0000) |
| `FetchItems` {md03 `[path]`} | `oids`: per path a header `store << 32 \| 0xadd << 16 \| 1`, then the item id (inode). A path without an item (nothing there, or a symbolic link) keeps its place with the header `0xadd << 16 \| 1` (store 0) and id 0 |
| `FetchAttributeNames` {`oids`} | md03 array of the item's attribute names |
| `FetchAttributes` {`fetchParams` (names, `{_showAllExtensions}`), `oids`} | one md03 plist `[null, [values of oid 1], ...]` |

`params` of `mdfind`: `kMDQueryString`, `kMDScopeArray`, `kMDAttributeArray`, `kMDQueryUniqueId`, `kMDQueryPID`,
`kMDQueryQoSClass`, `kMDQueryFilters`, `kMDQueryBatch{First,Progress,Update}{Count,Delay}`, `kMDQueryFlatScopes`,
`kMDQueryIsLowPriority`, `kMDQueryMatchSupportFiles`, `_showAllExtensions`. `mdfind` turns numbers into strings
(`kMDItemFSSize>"2"`).

**Result stream** `{message: "queryResults", status, oidVector, valueArray}`: `oidVector` is u64 sequences with a header
`store << 32 | command << 16 | n`. Commands: `0xadd` n results, `0xe01` end of a store (store 0 ends the query),
`0xde1`/`0xde5` results without values / remove all, `0xadf`/`0xbad` attribute array / store properties (valid range
0xadd to 0xfed). `valueArray` has one md03 plist per sequence (`[null, [null x attributes] x n]` for 0xadd, `[null]`
for 0xe01). An oid is `0x0fffffff00000000 | inode`. Values are fetched later with `FetchAttributes`. An XPC error on the
stream makes the client restart the query.

A fetch imports a file only when more than the file index is asked for, so `mdfind` answers at once after boot.

**Stores.** The Mac's tokens are `0x6b000000 | index << 21` (`/` = `0x6b200000`, data volume `0x6b400000`); the token
with bit 20 set is the file-system-only store of the volume. Items the index holds (not hidden, not inside a package,
not in temporary or log folders) come from the first; other items are answered from the second, which has only the 15
`kMDItemFS*` attributes.

**Query language** (`kMDQueryString`): `attr ==|!=|<|>|<=|>= "value"`, wildcards `*` `?` (a pattern of only wildcards
matches nothing), `**`, modifiers `c d w`, `-name`, `&& || !`, parentheses, `$time.now(s)`, `$time.today(d)`, number and
date comparisons, escaped `\*` `\"`; `kMDItemTextContent` is searched by words. 16 reference queries give the Mac's
output (`test/queries.sh`). The attribute queries of `test/queries-attrs.sh` have no Mac answers yet.

Not yet: grouping, ranking by the server, `kMDQueryScope*` names (Computer, AllIndexed, Home,
MyFiles, Network...), `kMDQueryFilters` rewriting, `InRange`, ranking and result groups, query completion.

## Attributes

`kMDItemPath`, `FSName`, `DisplayName` (`.app` hidden), `_kMDItemDisplayNameWithExtensions`, `FSSize`/`LogicalSize`/
`PhysicalSize` (none for folders, 0 for packages), `ContentType`, `ContentTypeTree`, `Kind`, content, creation and
added dates and their `_Ranking` dates, `FSOwnerUserID`/`GroupID`, `FSInvisible`, `FSIsExtensionHidden`, `FSLabel`,
`FSFinderFlags`, `DocumentIdentifier`, `FSCreatorCode`/`FSTypeCode`, `FSNodeCount`. Built-in readers give the pixel
size and colour data of PNG, JPEG, GIF; sample rate, channels, duration of AIFF and WAVE; pages and version of PDF;
`Info.plist` data of applications. For these `mdls` output is identical to the Mac's on the 31 items of
`test/items-tree.sh`.

Content types, conformance trees and kind strings come from tables made by `tools/gen-uti.py` from
`LaunchServices/uti_table.json` and `tools/kinds.tsv`. An unknown extension gets the `dyn.` identifier (algorithm of
`SDK/src/UTI.m`). Names are reported decomposed (NFD); a non-ASCII name and an application have
`kMDItemAlternateNames`. The order of the attribute name list is kept per kind of item (`darwin/mds/items.h`).

**Writing.** `MDItemSetAttribute` is done on both sides: the client writes the extended attribute
`com.apple.metadata:<name>` (binary plist) itself and sends `StoreAttributes` {`attributes` (md03
`[null, {name: value}]`), `oids` (command `0xfed`), `timeout`}; removing sends `RemoveAttributes` {`names` (md03),
`oids`} and removes the extended attribute. `_MDItemMarkAsUsedWithURL` sends to the service
`com.apple.metadata.mdwrite` {`data` (seconds and nanoseconds), `service_id` 0x4000, `path`}; `mds` writes
`com.apple.lastuseddate#PS`. Symbolic links have no item.

Not yet: the other attributes (EXIF, video, mail, office documents), `kMDItemUsedDates`.

## Protocol details of live queries

* `openQuery` answers `{queryID, status 0}`; all events come on the `streamConnection` endpoint.
* `kMDQueryIsLive` is sent only for `kMDQueryWantsUpdates`. Result commands: `0xadd` added, `0xc8d` changed, `0xde1`
  removed (values `[null]`), `0xe01` end of a store (store 0 ends the gathering). `status` 35 says more or later
  results follow, 0 ends a query that is not live.
* The first `queryResults` follows a `storeProperties` event (`oidVector` of store headers `store << 32 | 0x0ade0000`,
  `valueArray` with `kMDSStoreDevice` and the rest).
* md03: a marker whose id is not above the number of markers already read refers back to that earlier value and has no
  record of its own (Apple's encoder stores a repeated string once).
* The client, not the server, holds results back between `MDQueryDisableUpdates` and `MDQueryEnableUpdates`, sorts
  them, and turns item ids into paths through `/.vol`.

## Our framework

`CoreServices/Metadata` implements `MDItem...` and `MDQuery...` over this protocol and owns the codec `mdplist.h`
(`mds` is built with it). Measured with XPC interposed on macOS 26.7.2. `test/run.sh`: the same program with Apple's
framework and ours against Apple's `mds`, 837 equal lines. `test/pearos.sh` (2026-12-30, private pearOS VM, current
`darwinator.ko`): both against our `mds`, 837 equal lines, live updates included; against the Mac's output only the
owner's id, the `/System/Volumes/Data` prefix (test tree on its own volume) and the pixel size of a PNG with wrong
checksums (ours reports it) differ.

Missing: `MDSchema...` (needs the `Schema` message), `MDConfig...`, `MDLabel...`, `MDImporter...`,
`MDSimpleQuery...`, `MDPlistBytes...`. Not in the image. `mds` does not filter `FetchAttributes` by the caller's
permissions, and a live query is evaluated again over the whole index after file events (at most once a second).

## Live index

mds is a client of `FSEvents.framework` (FileEvents and NoDefer, latency 0.1 s) on each volume. An event on a path makes
it forget the path and everything below and read it again; `MustScanSubDirs` rebuilds the index; `.Spotlight-V100` and
`.fseventsd` are skipped. darwinator reports only operations of Mach-O processes. Test `test/live-run.sh`.

## Configuration and `mdutil`

* `mdsCopyStoreAttributes` returns `kMDConfigCurrentSearchLevel`, `kMDConfigSearchLevel` (`ReadWrite`, `ReadOnly`,
  `FSSearchOnly`, `Off`, `Forbidden`, `Transitioning`) and `kMDStoreProperties` (13 keys). A path that is not a store
  root gets `{kMDConfigFailure: "Store not marked as root"}`; a volume mount point or firmlink root gets the attributes.
  The data volume store carries the Mac's 18 `kMDSStoreFirmlinkMappings`, and its paths are reported in firmlink form
  (`/Users/a`). `_MDConfigCopyStoreInformation` (91 keys) is not done.
* `mdsSetStoreAttributes` (request: an out-of-line md03 dict, NDR, the path, the plist size; success reply 0x28 bytes):
  `-i off` sends `kMDConfigSearchLevelFSSearchOnly`, `-i on` ReadWrite, `-E` `{kMDConfigErase: true}`. Ours sets the
  level, writes `VolumeConfiguration.plist` and on erase makes a new store UUID and rebuilds.
* `mdutil -s` prints the path through the firmlink (`/System/Volumes/Data/...`), as on a Mac.
* Not tested: `mdutil -i` on real mount points, a real nullfs data volume, a Preboot store.

## Importers and the worker protocol

Wire between `mds` and `mdworker_shared` (ours: `darwin/mds/mdwire.h`):

1. Job `com.apple.mdworker.shared` (on demand, `MultipleInstances`, as the user): `mdworker_shared -s mdworker -c
   MDSImporterWorker -m com.apple.mdworker.shared`. It refuses to run as root.
2. The worker looks up `com.apple.metadata.mds.legacy`, calls `mdsClientCheckin(port, 0, 9, ...)` and asks for the debug
   levels (MIG 15000; failure tolerated).
3. **46000** (to the worker, one way): a session send right and the settings plist, NDR, profile name `mdworker`, the
   plug-in's file name. Settings: `IS_ANCHOR_APPLE`, `TEMP_DIRECTORY_IDENTIFIER`, `FILE_EXTENSION_FULL_PATHS`. One
   plug-in per worker process.
4. **44000** (from the worker, a call): its temporary and cache directories. Reply (0x68 bytes): an out-of-line item
   plist (`FILE_PATH`, `QOS_LEVEL`, `IMPORT_SOURCE`, `IS_BACKUP`, `ALLOW_PLUGIN_RUN_BTM`, `ALLOW_EMBEDDING_GENERATION`,
   `SANDBOX_EXTENSION`, `FSONLY_ATTRIBUTES`), NDR, three u32 0, u64 item flags (0x24 plain file), u32 size, seven u32
   (`61800021 40000008 1a 0 1 0 0` plain file). An empty reply ends the worker.
5. **44001** (from the worker, one way): the attributes (md03 `[null, {attributes}]`) and a report (`PluginPathURL`,
   `UtiTypeString`, `ImporterResult`, performance keys).

The plists of 46000, the item and the report are MDPlistContainer bytes (magic `de ba 00 01`), written with
`MetadataUtilities`' own `_MDPlistContainer*` functions.

Apple's `mds` drives our `mdworker` on a Mac, and our `mds` with our `mdworker` imports text, HTML and images. Apple's
`mdworker_shared` under our `mds` returns images but not text files (`_kMDItemImportFailureError` 14), and sometimes
exits after check-in; the cause is not known.

`mdworker` loads a plug-in as a CFPlugIn (type `8B08C4BF-415B-11D8-B3F9-0003936726FC`, interface
`6EBC27C4-899C-11D8-84AE-0003936726FC`, or URL interface `13F60F02-3622-4F35-9891-EC10E6CD08F8`), 30 s alarm, new
process after 500 files. mds reads `CFBundleDocumentTypes[].LSItemContentTypes` of `/System/Library/Spotlight` and
`/Library/Spotlight`. An item is imported when asked for; regular files under `/Users` up to 4 MB also in the
background.

Not done: the item flag words, MIG 15000, 46001, 50000/50001 (sizing), 57000, the bundle finder protocol with
`mdbulkimport`, the sandbox extension per item, `mdimport`, importers inside applications, a sandbox, most plug-ins
checked one by one.

## Store and files

| item | Apple | pearOS |
|---|---|---|
| `<volume>/.Spotlight-V100/VolumeConfiguration.plist` | `Annotations`, `ConfigurationVolumeUUID`, creation and modification data, `Exclusions`, `Options`, `Stores.<UUID>` (`IndexVersion` 102, `PartialPath`, policy keys) | writes `Annotations.DefaultStore_*`, `ConfigurationVolumeUUID`, `Exclusions`, `Options`, `Stores.<UUID>.{IndexVersion,PartialPath,PolicyLevel}` |
| `Store-V2/<UUID>/` | the index of `mds_stores` | only the folder is made |
| `.metadata_never_index`, `.noindex`, Privacy exclusions | honoured | not yet |
| `com.apple.Spotlight`, `com.apple.SpotlightServer.plist`, `/private/var/db/Spotlight`, `Spotlight-V100` | preferences and caches | not yet |

The index is held in memory (the index of a 1.25 million entry `/` took 280 MB and 5.5 minutes).

Users and modes (as on the Mac): `_mds_stores` 308 and `_spotlight` 89 (`/usr/bin/false`, `/var/empty`);
`.Spotlight-V100` and `Store-V2` `drwx--x---` root:_mds_stores, the store folder `drwxrwx---`,
`VolumeConfiguration.plist` 0600. The image creates the users and mds writes these modes.

### Store-V2 (not yet written)

A store of a Mac data volume has 182 entries (430 MB), mode 0600:

| file | first bytes |
|---|---|
| `.store.db` | `8tsd`, a page file |
| `0.directoryStoreFile(.shadow)`, `live.N.*` | `01 00 00 00`, varint records |
| `0.indexHead`, `0.shadowIndexHead` | `66 00 00 00`, varints, OS build and Spotlight version |
| `0.index{Ids,Arrays,Positions,Postings,BigDates,Groups,Directory,CompactDirectory}` | inverted index, not studied |
| `0.indexId`, `0.indexUpdates`, `0.ivf-vector-indexes`, `indexState` | small little-endian records |
| `dbStr-N.map.{header,header.shadow,buckets,data,offsets}` (N 1 to 6) | magic `PataD`; hash string tables |
| `journalAttr.NNN`, `journals.*` | records start `0xf02dfeed` |

The writer is `SpotlightIndex.framework` (symbols kept): `db2_*` (pages compressed with ZSTD), `data_map_*` (string
tables), `bt_*` (term trie), `index*`, `pager_*` and journal, `PR*` query engine. `_indexWriteShutdowState` writes 16
bytes at offset 0 of an index file with `pwrite` and `fsync`. The files are read only by Apple's `mds_stores`, so the
test is a store of ours mounted on a Mac and queried there. The files must be in Apple's format.

## Entry points not yet mapped

The `mdwrite` services `MDPublicXattrServices`, `MDPrivateXattrServices`, `MDLabelServices`; `MDLabel`, `MDSchema*`, `mdsImportFile`, CoreSpotlight
(`com.apple.corespotlight.*`), the notifications `com.apple.metadata.queryrestart`, `exclusions_changed`,
`indexing_notification`, `Spotlight.ConfigChangedNotification`, TCC (`kMDSStoreSupportsTCC`, access tokens), backup and
software update calls, network volumes (MDSChannel SMB/WSP), health check.

Unknown: the 24 bytes of `kMDSStoreSnapshots`, the meaning of the first `null` of result plists, oids of non-APFS
volumes.

## Test and CI

`darwin/mds/test/`: `mdcfg.c` (Apple's framework as a client), `plist_test.c`, `vm-run.sh` (private launchd, test
volumes through `MDS_VOLUMES`), `queries.sh`, `items.sh`, `live-run.sh`, `expected-*.txt`. CI `.github/workflows/mds.yml`
in `d`. `MDS_LOG=1` logs requests, `MDS_DUMP=file` writes the `openQuery` params. A lab VM with only one bootstrap
launchd cannot run two test launchds at once.
