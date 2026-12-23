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
| libpcre.0, libpcreposix.0 | 31/31, 4/4 | Apple pcre (PCRE 8.44) | same | not run |
| libpcre2-8.0, libpcre2-posix.3 | 73/73, 4/4 | Apple pcre (PCRE2 10.42) | same | not run |
| libsqlite3 | **343 / 370** | SQLite 3.51.0 (upstream) | one known difference | same as on the Mac |
| libcmark-gfm | **213 / 223** | cmark-gfm 0.29.0.gfm.13 | same for what is there | not run |
| libapple_nghttp2 | **181 / 182** | nghttp2 1.68.1 | same for what is there | not run |

Done earlier: libicucore (`thirdparty/icu`), libiconv, libcharset, libresolv, libdnssd, libmacho,
libcopyfile (`libsystem`).

## What Apple added that the sources lack, and how it was written

| name | evidence | ours |
|---|---|---|
| `_nc_env_access` (ncurses) | called on the Mac: 1 for a user and for root | `compat/ncurses_env.c` |
| `xar_file_detach` | disassembly of Apple's libxar | `compat/xar_apple.c` |
| version sets libxml2 and libxslt pass to `dyld_program_*_at_least` | read from the `linkedOnOrAfter*` blocks | `compat/mach-o/dyld_priv.h` |

## Not done

| what | why |
|---|---|
| libsqlite3, 27 names | Apple's private calls: `_sqlite3_db_clone/copy/truncate`, `_sqlite3_lockstate`, `_sqlite3_apple_archive*`, the codec (`sqlite3_key*`, `rekey*`), block variants (`*_b`), carray, csv, intarray.  CoreData and CFNetwork link sqlite3, so it is left out of the image |
| libsqlite3 behaviour | Apple answers `pragma synchronous` = 1 right after `journal_mode=wal`; ours answers 2 |
| libcmark-gfm, 10 names | table cell spans, node attributes, `nth_child`, list marker, backtick count: additions of Apple's fork |
| libapple_nghttp2, 1 name | `nghttp2_option_set_no_http_semantics` (an extra option field used by the session code) |
| libcurl.4 | Apple's build needs LibreSSL headers, LDAP and Kerberos; not started |
| libbsm.0, libpam.2 | Apple's OpenBSM and OpenPAM: not started |
| libcups.2, libcoretls, libcrypto/libssl | large; not started |
| libCRFSuite, libmecab | open upstream, Apple's variant not published; not started |
| libcompression, libDiagnosticMessagesClient, libfakelink and the rest of `/usr/lib` | no published source |
| CommonCrypto, libnotify | part of the libSystem family (`libsystem`); CommonCrypto needs corecrypto, which is not open |

## In the image

`iso/build.sh CACHE_LIBS=own` (default `mac`: nothing added) installs the release `cache-libs` of
`thirdparty` under `/usr/local/lib/pear-cache-libs`, without the three partial libraries.
`wsbsd_cachelibs="own"` in `rc.conf` (default `mac`) starts the desktop's launchd with
`DYLD_LIBRARY_PATH` set to it.

## Not verified

* No image was built: the switch, and whether launchd's jobs inherit `DYLD_LIBRARY_PATH`, are untested.
* No desktop program (Finder, Safari, Apple's daemons) was run on these libraries; only the test programs.
* The quarantine flag values in `compat/quarantine.h` (used when libarchive restores quarantine) are not
  checked against Apple's library.
* Packet capture on a live interface (libpcap), network code of libxml2, and thread safety were not tested.
* x86_64 only, built with the public SDK, signed ad hoc.
