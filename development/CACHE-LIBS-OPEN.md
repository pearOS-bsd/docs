# Open-source libraries of the dyld cache, built by us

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
| libcrypto.46, libssl.48 | 3816/3816, 318/318 | LibreSSL 3.3.6 (upstream) + `patch.py` | same, AES-GCM included | same (AES-GCM change not re-run) |
| libcurl.4 | 93 / 93 | Apple curl 8.7.1 | same (file, local HTTP, URL API) | as Apple's there (its `file://` and HTTP fail the same way) |
| libcups.2 | 606 / 606 | Apple cups + `compat/cups_apple.c` | same (no server) | same |
| libsqlite3 | 367 / 370 | SQLite 3.51.0 + `compat/sqlite_apple.c` + `patch.py` | same | not repeated after the newest names |
| libmd | 51 / 51 | Apple libmd | same | loaded by Apple's `md5`/`sha*` |
| libxo | 128 / 128 | Juniper libxo 1.6.0 + `compat/xo_apple.c` | same | loaded by Apple's `df`, `w`, `wc` |
| libsbuf | 29 / 29 | FreeBSD 14.0 `sbuf(9)` under macOS's `usbuf` names | same | loaded by Apple's `apply`, `w` |
| libipsec.A | 45 / 45 | Apple ipsec (`libipsec`) | same (policy parse and dump) | loaded by `traceroute6` |
| libiconv.2, libresolv.9 | as in `libsystem` | `libsystem`'s build scripts | same | loaded by Apple's commands |
| libapple_nghttp2 | 182 / 182 | nghttp2 1.68.1 + `patch.py` | same | loaded by the desktop |
| libcoretls | 143 / 143 | Apple coreTLS 167, our own `corecrypto/*.h` (`compat/coretls`) | same (client and server in memory, 376 lines: TLS 1.0 to 1.2, ECDHE, RSA, DHE, CBC, GCM, 3DES, resumption, tampered records) | CI; used by Security on a pearOS lab root (SYSTEMCONFIGURATION.md) |
| libcoretls_cfhelpers | 21 / 21 | Apple coreTLS 167 | same (version conversions, buffers) | loaded by the desktop |
| libmecab | 80 / 82 | MeCab 0.996 (upstream) | version and errors only (no dictionary) | same |

Done earlier: libicucore (`thirdparty/icu`), libiconv, libcharset, libresolv, libdnssd, libmacho,
libcopyfile (`libsystem`).

## What Apple added that the sources lack, and how it was written

| name | evidence | ours |
|---|---|---|
| `_nc_env_access` (ncurses) | called on the Mac: 1 for a user and for root | `compat/ncurses_env.c` |
| `xar_file_detach` | disassembly of Apple's libxar | `compat/xar_apple.c` |
| version sets libxml2 and libxslt pass to `dyld_program_*_at_least` | read from the `linkedOnOrAfter*` blocks | `compat/mach-o/dyld_priv.h` |

## Missing names

| name | why it is missing |
|---|---|
| `_sqlite3_apple_archive`, `_apple_archive_type`, `_apple_unarchive` | about 2 500 instructions of an archive format of Apple's (file copy or SQL dump, libcompression); nothing in the cache imports them |
| `mecab_get_feature`, `mecab_get_lastname_length` | read from Apple's binary: they decode Apple's compressed UTF-16 dictionary format, which upstream MeCab does not have (nodes and dictionaries differ) |

## Apple-specific behaviour

* `sqlite3_key*`, `rekey*`, `activate_see`: Apple turns encryption on only with the entitlement
  `com.apple.private.sqlite.sqlite-encryption`, else `SQLITE_MISUSE`.  Ours always answers as without
  the entitlement; the page codec (CommonCrypto, in the pager) is **not** written.  This is why
  libsqlite3 stays out of the image.
* `_sqlite3_db_clone` / `_db_copy`, `_maintain_load_factor` (with Apple's auto-vacuum page count),
  `_lockstate`, `carray_init`, `_sqlite_auto_trace/profile`, the empty
  `_purgeEligiblePagerCacheMemory`: read from the disassembly, compared by `tests/sqlite_private.c`.
  `db_copy` onto a file that is not a database: Apple uses its file control 102, ours empties the file
  and runs the backup again (same result).
* `pragma synchronous` in WAL mode answers 1, as Apple's.
* `nghttp2_option_set_no_http_semantics`: together with `no_http_messaging` a server may open a stream
  with `submit_headers(-1)` and a client takes and answers it.  The four combinations give the same
  frames as Apple's library (`tests/nghttp2.c`).
* AES-GCM: Apple's `EVP_*` refuses an IV given to `EVP_*Init` (any length, both directions); only
  `EVP_CTRL_GCM_IV_GEN` / `SET_IV_INV` work.  Ours now does the same (`tests/libcrypto.c`).

## Behaviour that differs

* sqlite3 block destructors (`sqlite3_bind_*_b`): SQLite takes a copy and gives the buffer back at once;
  `_sqlite3_system_busy_handler` waits with short sleeps (Apple relies on blocking file locks) and is not tested.
* libcups: for an address it rejects, Apple's `httpSeparateURI` leaves the partial scheme in the buffer,
  ours leaves it empty.
* libbsm `au_print_flags_tok` with NORESOLVE, `au_sdev_*` and the `audit_*` calls are not tested (no audit
  device); only token building and the session flag strings were compared.

## Not done

| what | why |
|---|---|
| libCRFSuite | Apple's library has its own `crf_*`, `maxent_*` and `svm_*` interface; only part of it is upstream; no published source (not started) |
| libcompression, libDiagnosticMessagesClient, libfakelink and the rest of `/usr/lib` | no published source |
| CommonCrypto, libnotify | part of the libSystem family (`libsystem`) |

## Real programs (lab VM)

A private launchd started as the image's `rc.d/wsbsd_macstack` does with `wsbsd_cachelibs="own"`:

* `DYLD_LIBRARY_PATH` reaches the launchd jobs: notifyd, wsbridge, launchservicesd, cfprefsd, tccd,
  distnoted, opendirectoryd, usernoted, analyticsd and Apple's securityd each mapped 12 of our libraries.
* Apple's `defaults` write, read, export and delete through our cfprefsd: the same output as without ours.
* ControlCenter could not be checked: on that VM it stops with the same window server assertion
  (`CGSEventSourceShmem`) with and without our libraries.

## In the image

`iso/build.sh` (`CACHE_LIBS=own`, default) installs the release `cache-libs` of `thirdparty` under
`/usr/local/lib/pear-cache-libs`, without the two partial libraries (sqlite3, mecab). `wsbsd_cachelibs="own"` in
`/etc/pearos.conf` puts it in the desktop's `DYLD_LIBRARY_PATH` (`mac` keeps the cache's). The boot task `macdeps`
first runs `dyldcheck` with it (else the cache's stay) and moves the ELF stand-ins out of the framework paths, because
with any `DYLD_LIBRARY_PATH` dyld looks at files on disk first. The same release also goes into the system root
`/usr/share/pearos/system-root`.

In a VM with these libraries Dock and Finder map 21 of ours and the restarted desktop shows the menu bar, windows and
Dock as with Apple's. Crashes on a restart (Finder, lsd, sometimes ControlCenter) and a menu bar that stays away after
three restarts in one boot happen with both.

## Not verified

* No ISO has been built with these defaults.
* Only the desktop's start was looked at, not the applications.
* The quarantine flag values in `compat/quarantine.h` (used when libarchive restores quarantine) were not checked
  against Apple's library.
* Packet capture on a live interface (libpcap), libxml2's network code and thread safety were not tested.
* x86_64 only, built with the public SDK, signed ad hoc.

## libcoretls (2027-01-01)
* corecrypto's headers are private and its licence does not allow use in a product.  `compat/coretls/corecrypto`
  declares only what coreTLS calls, written from the callers and from pearOS's own libcorecrypto.
* Build-time changes to Apple's source (`patch.py`): DH parameters and the DH shared secret go through exported
  names (`ccdh_init_gp_from_bytes`, `ccdh_compute_shared_secret`), SSL error codes that the public SDK already has are
  left out, and the handshake object gets the session warning integer of the newer coreTLS.
* coreTLS 167 has no ECDSA server (`SSL_ECDSA_SERVER 0`); Apple's library fails those handshakes the same way, so the
  client's ECDSA verification is not covered by the in-memory test.

