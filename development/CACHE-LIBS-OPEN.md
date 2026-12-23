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
| libbsm.0 | 180 / 180 | Apple OpenBSM-21 + `compat/bsm_apple.c` | same | as Apple's there |
| libcrypto.46, libssl.48 | 3816/3816, 318/318 | LibreSSL 3.3.6 (upstream) | same, but see AES-GCM below | same |
| libcurl.4 | 93 / 93 | Apple curl 8.7.1 | same (file, local HTTP, URL API) | as Apple's there (its `file://` and HTTP fail the same way) |
| libcups.2 | 606 / 606 | Apple cups + `compat/cups_apple.c` | same (no server) | same |
| libsqlite3 | **354 / 370** | SQLite 3.51.0 + `compat/sqlite_apple.c` | same, but see the pragma below | same |
| libapple_nghttp2 | **181 / 182** | nghttp2 1.68.1 | same for what is there | same as on the Mac |
| libmecab | **80 / 82** | MeCab 0.996 (upstream) | version and errors only (no dictionary) | same |

Done earlier: libicucore (`thirdparty/icu`), libiconv, libcharset, libresolv, libdnssd, libmacho,
libcopyfile (`libsystem`).

## What Apple added that the sources lack, and how it was written

| name | evidence | ours |
|---|---|---|
| `_nc_env_access` (ncurses) | called on the Mac: 1 for a user and for root | `compat/ncurses_env.c` |
| `xar_file_detach` | disassembly of Apple's libxar | `compat/xar_apple.c` |
| version sets libxml2 and libxslt pass to `dyld_program_*_at_least` | read from the `linkedOnOrAfter*` blocks | `compat/mach-o/dyld_priv.h` |

## Missing names

| name | imported by (dyld_info over the cache) | why it is missing |
|---|---|---|
| `sqlite3_key`, `key_v2`, `rekey`, `rekey_v2`, `activate_see` | AppStoreUtilities, FindMyStorage, OnDeviceStorageCore | Apple's encryption extension.  It turns on only with the entitlement `com.apple.private.sqlite.sqlite-encryption` (else `SQLITE_MISUSE`); the cipher and page format are not reverse engineered, and SQLite's public source has no codec hooks |
| `_sqlite3_db_clone`, `_db_copy` | CoreData, libprequelite, KnowledgeGraphKit ... | 541 instructions, not yet read (`db_copy` calls `db_clone`) |
| `_sqlite3_maintain_load_factor` | Mail, CloudKit, TeaDB ... | not yet read |
| `_sqlite3_lockstate` | RunningBoard | needs Apple's file control 103 inside the unix VFS |
| `_sqlite3_apple_archive*` (3), `_purgeEligiblePagerCacheMemory`, `_auto_trace/profile` | nothing | not written |
| `sqlite3_carray_init` | nothing | not written |
| `nghttp2_option_set_no_http_semantics` | Network | the option also changes what the session does; not reverse engineered |
| `mecab_get_feature`, `mecab_get_lastname_length` | not measured | virtual methods Apple added to the tagger |

## Behaviour that differs

* sqlite3: Apple answers `pragma synchronous` = 1 right after `journal_mode=wal`; ours answers 2.  The
  pragma was taken out of the test.
* sqlite3 block destructors (`sqlite3_bind_*_b`): SQLite takes a copy and gives the buffer back at once;
  `_sqlite3_system_busy_handler` waits with short sleeps (Apple relies on blocking file locks) and is not tested.
* libcrypto: with AES-256-GCM used through `EVP_Encrypt*` with a 16-byte IV, Apple's returns nothing and
  ours returns a ciphertext.  The cipher was taken out of the test.
* libcups: for an address it rejects, Apple's `httpSeparateURI` leaves the partial scheme in the buffer,
  ours leaves it empty.
* libbsm `au_print_flags_tok` with NORESOLVE, `au_sdev_*` and the `audit_*` calls are not tested (no audit
  device); only token building and the session flag strings were compared.

## Not done

| what | why |
|---|---|
| libcoretls (and `_cfhelpers`) | Apple's source needs corecrypto's headers (78 functions and their structures); corecrypto's licence does not allow use in a product.  Needs our own declarations of that ABI |
| libCRFSuite | Apple's library has its own `crf_*` interface; only part of it is upstream CRFsuite; Apple's source is not published |
| libcompression, libDiagnosticMessagesClient, libfakelink and the rest of `/usr/lib` | no published source |
| CommonCrypto, libnotify | part of the libSystem family (`libsystem`) |

## Real programs (lab VM, 2026-12-23)

A private launchd started as the image's `rc.d/wsbsd_macstack` does with `wsbsd_cachelibs="own"`:

* `DYLD_LIBRARY_PATH` reaches the launchd jobs: notifyd, wsbridge, launchservicesd, cfprefsd, tccd,
  distnoted, opendirectoryd, usernoted, analyticsd and Apple's securityd each mapped 12 of our libraries.
* Apple's `defaults` write, read, export and delete through our cfprefsd: the same output as without ours.
* ControlCenter could not be checked: on that VM it stops with the same window server assertion
  (`CGSEventSourceShmem`) with and without our libraries.

## In the image

`iso/build.sh CACHE_LIBS=own` (default `mac`: nothing added) installs the release `cache-libs` of
`thirdparty` under `/usr/local/lib/pear-cache-libs`, without the partial libraries (sqlite3, nghttp2, mecab).
`wsbsd_cachelibs="own"` in `rc.conf` (default `mac`) starts the desktop's launchd with
`DYLD_LIBRARY_PATH` set to it.

## Not verified

* No image was built, so the switch was not tried in one.
* No window of a desktop program (Finder, Dock, ControlCenter) was drawn with these libraries.
* The quarantine flag values in `compat/quarantine.h` (used when libarchive restores quarantine) are not
  checked against Apple's library.
* Packet capture on a live interface (libpcap), network code of libxml2, and thread safety were not tested.
* x86_64 only, built with the public SDK, signed ad hoc.
