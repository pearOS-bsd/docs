# Open-source libraries of the dyld cache, built by us (2026-12-23)

The libraries under `/usr/lib` that macOS keeps in the dyld shared cache and whose source is open.
Code: `thirdparty/cache-libs` (and `libsystem`, `thirdparty/icu`, which did some of them earlier).
Source revisions and licences: `thirdparty/cache-libs/PROVENANCE.md`.

## Which ones matter

Measured on macOS 26.7.2 (`dyld_info -dependents`, recursive, without weak and upward links):
CoreFoundation, Foundation, Security, AppKit and CoreServices pull in 259 images, so most of the
libraries below are mapped into every desktop program.  Of our own Mach-O programs on the lab VM
only `tccd` (libsqlite3) and `lsregister` (libbsm) link one of them directly.

## Method

* Build on macOS with the command line tools, from the pinned source, with Apple's install name,
  current and compatibility version.
* Export exactly the names of Apple's library (`exports/NAME.exp`); names nothing defines are listed
  in the build report.  A name present is not proof of behaviour.
* `test.sh`: one program per library, built once, run with Apple's library and with ours
  (`DYLD_LIBRARY_PATH`), outputs compared, and dyld must report that our file was loaded.

## Status

"Mac" = the differential test on the macOS 26.7.2 VM.  "pearOS" = the same binaries on the lab VM
(FreeBSD + darwinator, Apple's cache), compared with Apple's library there and with the Mac's output.

| library | exports ours / Apple's | source | Mac | pearOS |
|---|---|---|---|---|
| libz.1 | 81 / 81 | Apple zlib | same | same |
| libbz2.1.0 | 24 / 24 | Apple bzip2 | same | same |
| libexpat.1 | 71 / 71 | Apple expat | same | same |
| liblzma.5 | 107 / 107 | xz 5.4.3 (upstream) | same | same |
| libffi | 42 / 42 | Apple libffi | same | same |
| libncurses.5.4, libform, libmenu, libpanel | 943/943, 100/100, 77/77, 15/15 | Apple ncurses | same | same (with the Mac's terminfo database) |
| libedit.3 | 150 / 150 | Apple libedit | same | same |
| libxml2.2 | 1683 / 1683 | Apple libxml2 | same | same |
| libxslt.1, libexslt.0 | 251/251, 17/17 | Apple libxslt | same | same |
| libarchive.2 | 427 / 427 | Apple libarchive | same | same |
| libxar.1 | 208 / 208 | Apple xar | same | same |
| libpcap.A | 200 / 200 | Apple libpcap | same (offline: filters, files) | same |
| libutil | 21 / 21 | Apple libutil | same | same |
| libpcre.0, libpcreposix.0 | 31/31, 4/4 | Apple pcre (PCRE 8.44) | same | same |
| libpcre2-8.0, libpcre2-posix.3 | 73/73, 4/4 | Apple pcre (PCRE2 10.42) | same | same |
| libcmark-gfm | 223 / 223 | swift-cmark, branch gfm (Apple's fork) | same | same |
| libpam.2 | 56 / 56 | Apple OpenPAM | same | as Apple's there (pearOS has no `/usr/lib/pam` modules) |
| libsqlite3 | **343 / 370** | SQLite 3.51.0 (upstream) | one known difference | same as on the Mac |
| libapple_nghttp2 | **181 / 182** | nghttp2 1.68.1 | same for what is there | same as on the Mac |
| libbsm.0 | **149 / 180** | Apple OpenBSM-21 (older than the Mac's library) | same for what is there | not run |

Done earlier: libicucore (`thirdparty/icu`), libiconv, libcharset, libresolv, libdnssd, libmacho,
libcopyfile (`libsystem`).

## What Apple added that the sources lack, and how it was written

| name | evidence | ours |
|---|---|---|
| `_nc_env_access` (ncurses) | called on the Mac: 1 for a user and for root | `compat/ncurses_env.c` |
| `xar_file_detach` | disassembly of Apple's libxar | `compat/xar_apple.c` |
| version sets libxml2 and libxslt pass to `dyld_program_*_at_least` | read from the `linkedOnOrAfter*` blocks | `compat/mach-o/dyld_priv.h` |

## Who needs the missing names

Measured with `dyld_info -imports` over every image of the macOS 26.7.2 cache that links the partial libraries.

| name | imported by |
|---|---|
| `_sqlite3_db_truncate`, `_sqlite3_maintain_load_factor` | 8 frameworks each (Mail, CloudKit, TeaDB ...) |
| `_sqlite3_integrity_check`, `_sqlite3_db_copy` | 3-4 daemons |
| `_sqlite3_db_clone`, `_db_copy_compact`, `_system_busy_handler`, `_lockstate` | CoreData, libprequelite, WorkflowKit, AppSupport, RunningBoard ... |
| `sqlite3_bind_blob_b`, `intarray_bind/create` | CoreData, ProactiveSupport, PhotoLibraryServices |
| `sqlite3_bind_text_b`, `exec_b` | ProactiveSupport, PowerLog |
| `sqlite3_key`, `key_v2`, `rekey_v2`, `activate_see` | AppStoreUtilities, FindMyStorage, OnDeviceStorageCore |
| `nghttp2_option_set_no_http_semantics` | Network |

`cmark_node_get_attributes` and `_get_list_marker` are imported by Foundation: the complete library matters.
Ten sqlite3 names (`apple_archive*`, `purgeEligiblePagerCacheMemory`, `auto_trace/profile`, `carray*`,
`csv_init`, `rekey`) are imported by nothing in the cache.

What disassembly of Apple's libsqlite3 showed, for who writes them: `_sqlite3_db_truncate(db, name)` is
`SELECT 1 FROM sqlite_master LIMIT 1`, `SQLITE_DBCONFIG_RESET_DATABASE` on, `VACUUM [name]`, off, passive
checkpoint; `_sqlite3_integrity_check` runs `PRAGMA integrity_check` and accepts `ok` and "is never used"
pages; `sqlite3_exec_b` calls the block with the statement, not with strings; `sqlite3_bind_*_b` take a
destructor block; `_sqlite3_lockstate(path, pid)` asks the VFS through file control 103; the codec is
entitlement gated (`activate_see`).

## Not done

| what | why |
|---|---|
| libsqlite3, 27 names | Apple's private calls (table above).  Left out of the image |
| libsqlite3 behaviour | Apple answers `pragma synchronous` = 1 right after `journal_mode=wal`; ours answers 2.  The pragma was taken out of the test |
| libapple_nghttp2, 1 name | the option also changes what the session does; not reverse engineered |
| libbsm.0, 31 names | newer than the published OpenBSM (`audit_token_to_*`, `au_sdev_*`, sflags ...); left out of the image |
| libcurl.4 | Apple's build needs LibreSSL headers, LDAP and Kerberos; not started |
| libcups.2, libcoretls, libcrypto/libssl | large; not started |
| libCRFSuite, libmecab | open upstream, Apple's variant not published; not started |
| libcompression, libDiagnosticMessagesClient, libfakelink and the rest of `/usr/lib` | no published source |
| CommonCrypto, libnotify | part of the libSystem family (`libsystem`); CommonCrypto needs corecrypto, which is not open |

## Real programs (lab VM, 2026-12-23)

A private launchd started as the image's `rc.d/wsbsd_macstack` does with `wsbsd_cachelibs="own"`:

* `DYLD_LIBRARY_PATH` reaches the launchd jobs: notifyd, wsbridge, launchservicesd, cfprefsd, tccd,
  distnoted, opendirectoryd, usernoted, analyticsd and Apple's securityd each mapped 12 of our libraries.
* Apple's `defaults` write, read, export and delete through our cfprefsd: the same output as without ours.
* ControlCenter could not be checked: on that VM it stops with the same window server assertion
  (`CGSEventSourceShmem`) with and without our libraries.

## In the image

`iso/build.sh CACHE_LIBS=own` (default `mac`: nothing added) installs the release `cache-libs` of
`thirdparty` under `/usr/local/lib/pear-cache-libs`, without the partial libraries (sqlite3, nghttp2, bsm).
`wsbsd_cachelibs="own"` in `rc.conf` (default `mac`) starts the desktop's launchd with
`DYLD_LIBRARY_PATH` set to it.

## Not verified

* No image was built, so the switch was not tried in one.
* No window of a desktop program (Finder, Dock, ControlCenter) was drawn with these libraries.
* The quarantine flag values in `compat/quarantine.h` (used when libarchive restores quarantine) are not
  checked against Apple's library.
* Packet capture on a live interface (libpcap), network code of libxml2, and thread safety were not tested.
* x86_64 only, built with the public SDK, signed ad hoc.
