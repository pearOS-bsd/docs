# /usr/lib/system, library by library

Measured 2026-12-25 against macOS 26.7.2 (25G332, x86_64 dyld cache), `libsystem` main b5371a7 (default build, without
`PEAR_EXTERNAL`) plus the libdispatch, libxpc, libunwind and libcompiler_rt of the lab build.  Script:
[tools/abi-completeness/usr-lib-system.py](../tools/abi-completeness/usr-lib-system.py).  **Names only, not behaviour.**

**Before any FreeBSD result: `kern.darwinator.use_cache` must be 0.**  A chroot does not hide the Mac's dyld cache: once a
program has mapped it, a chroot gets a mix of Apple's libraries (`libsystem_kernel`, `libsystem_platform`, `libsystem_pthread`
seen) and ours.  `libsystem`'s FreeBSD tests (`test/nocache.sh`) refuse to run or pass otherwise, never change the sysctls, and
check by `LC_UUID` that every image dyld loaded is the file of the test root.  Results of 2026-12-25 that did not prove this
were run again: [Re-check without the cache](#re-check-without-the-cache-2026-12-25).

Columns "need / missing": names of that library that are imported by (a) the 301 Mach-O binaries of `cmds` (CI artifact of
eee04ec), (b) our early-boot programs launchd, notifyd, distnoted and opendirectoryd, (c) Apple's `libSystem.B` initialiser and
fork handlers (what a complete start-up calls), and how many of them none of our libraries exports.  Source "closed" means there
is no usable Apple source: the code has to be decompiled.

| library | source | Apple | ours | missing | commands need / missing | boot need / missing | libSystem init imports / missing |
|---|---|---|---|---|---|---|---|
| libsystem_c | open (Libc) | 1338 | 1261 | 77 | 425 / 22 | 1 / 0 | 11 / 0 |
| libcommonCrypto | open (CommonCrypto; corecrypto under it is not usable) | 245 | 0 | 245 | 18 / 18 | - | - |
| libsystem_info | open (Libinfo) | 431 | 392 | 39 | 82 / 8 | - | - |
| libremovefile | open | 14 | 0 | 14 | 6 / 6 | - | - |
| libsystem_trace | closed | 197 | 0 | 197 | 3 / 3 | - | 2 / 2 |
| libsystem_coreservices | closed | 18 | 0 | 18 | 2 / 2 | - | 2 / 2 |
| libcorecrypto | closed (published for review only); ours in libsystem src/corecrypto | 1088 | 884 | 204 | - | - | 3 / 3 |
| libcorecrypto_trace | closed (variant of libcorecrypto) | 1088 | 0 | 1088 | - | - | 3 / 3 |
| libcorecrypto_noasm | closed (variant of libcorecrypto) | 1073 | 0 | 1073 | - | - | 3 / 3 |
| libsystem_configuration | open (configd) | 36 | 0 | 36 | - | - | 3 / 3 |
| libsystem_darwin | closed | 75 | 7 (answers nothing) | 68 | 1 / 1 | - | 3 / 1 |
| libquarantine | closed | 78 | 12 (answers nothing) | 66 | 5 / 1 | - | - |
| libsystem_asl | open (syslog) | 219 | 23 | 196 | 3 / 0 | - | 1 / 1 |
| libsystem_containermanager | closed | 423 | 380 | 43 | - | - | 1 / 1 |
| libsystem_sandbox | closed | 167 | 4 (answers nothing) | 163 | 1 / 1 | - | - |
| libsystem_sanitizers | closed | 57 | 0 | 57 | - | - | 1 / 1 |
| libsystem_secinit | closed | 5 | 0 | 5 | - | - | 1 / 1 |
| libsystem_featureflags | closed | 2 | 0 | 2 | - | - | 1 / 1 |
| libsystem_kernel | open (xnu) | 1581 | 1581 | 0 | 239 / 0 | 28 / 0 | 20 / 0 |
| libxpc | closed (ours is written) | 800 | 800 | 0 | 9 / 0 | 36 / 0 | 4 / 0 |
| libsystem_m | open (Libm) partly | 846 | 846 | 0 | 41 / 0 | - | - |
| libsystem_pthread | open (libpthread) | 209 | 209 | 0 | 19 / 0 | - | 18 / 0 |
| libdyld | open (dyld) | 218 | 150 | 68 | 7 / 0 | 1 / 0 | 12 / 0 |
| libsystem_malloc | open (libmalloc) | 118 | 118 | 0 | 5 / 0 | 2 / 0 | 11 / 0 |
| libdispatch | open | 408 | 408 | 0 | 8 / 0 | 2 / 0 | 4 / 0 |
| libsystem_platform | open (libplatform) | 192 | 192 | 0 | 7 / 0 | - | 1 / 0 |
| libcopyfile | open | 11 | 11 | 0 | 6 / 0 | - | - |
| libsystem_blocks | open (libclosure) | 19 | 19 | 0 | 4 / 0 | 2 / 0 | - |
| libmacho | open (cctools) | 90 | 90 | 0 | 3 / 0 | - | - |
| libsystem_notify | open (Libnotify) | 23 | 23 | 0 | - | 1 / 0 | 1 / 0 |
| libunwind | open (LLVM) | 43 | 43 | 0 | 1 / 0 | - | - |
| libsystem_networkextension | closed | 188 | 0 | 188 | - | - | - |
| libcache | closed | 34 | 0 | 34 | - | - | - |
| libsystem_eligibility | closed | 18 | 0 | 18 | - | - | - |
| libsystem_dnssd | open (mDNSResponder) | 61 | 45 | 16 | - | - | - |
| libkxld | open (xnu) | 13 | 0 | 13 | - | - | - |
| libkeymgr | open (keymgr) | 11 | 0 | 11 | - | - | - |
| libsystem_symptoms | closed | 10 | 0 | 10 | - | - | - |
| libcompiler_rt | open (LLVM) | 147 | 140 | 7 | - | - | - |
| libsystem_trial | closed | 6 | 0 | 6 | - | - | - |
| libsystem_darwindirectory | closed | 3 | 0 | 3 | - | - | - |
| libunc | closed | 2 | 0 | 2 | - | - | - |
| liblaunch | partly (launchd-842) | 0 | 0 | 0 | - | - | - |
| libsystem_collections | open (Libc) | 57 | 57 | 0 | - | - | - |
| **total** | | 11662 | 6431 | 5231 | | | |

`libcorecrypto_noasm` and `libcorecrypto_trace` are in the cache but are not re-exported by `libSystem.B`: nothing needs them.

## What the commands miss (names, number of programs that import them)
| library | missing names |
|---|---|
| libsystem_c | `acl_*`, `filesec_*`, `*chmodx_np`, utmpx (`getutxent`, `pututxline`, ...), `getlastlogx`: all built with `PEAR_EXTERNAL=1` |
| libsystem_info | `mbr_*` (built with `PEAR_EXTERNAL=1`), `yp_get_default_domain`, `yp_master`, `yp_match` |
| libcommonCrypto | `CC_MD5_*`, `CC_SHA1_*`, `CC_SHA224/256/384/512_*`, `CCDigest*` |
| libremovefile | `removefile`, `removefile_state_*`, `removefile_cancel` |
| libsystem_trace | `os_log_type_enabled`, `_os_log_default`, `_os_log_error_impl` |
| libsystem_coreservices | `sysdir_start/get_next_search_path_enumeration` |
| libsystem_darwin, libsystem_sandbox, libquarantine | `sysexit_np`, `rootless_restricted_environment`, `_qtn_file_apply_to_path` |

Besides libSystem the commands link: libncurses.5.4 (47 programs), libiconv.2 (37, built), libutil (16), libmd (13),
CoreFoundation (12), libz (12), liblzma (12), libbz2 (12), IOKit (7), libxo (6), libpam.2 (3), OpenDirectory (3), libsbuf (3),
libsysmon, libresolv.9 (built), libc++ (built), libedit, libarchive, libipsec, libpcap (2 each), libEndpointSecuritySystem,
SystemConfiguration, libbsm (1 each).

## The full root (2026-12-25, later)
`libsystem/tools/full.sh` builds every library we have with `PEAR_EXTERNAL=1`, dyld, libobjc, libc++ and a `libSystem.B` that
re-exports all of `/usr/lib/system`.  Table of that root (`libsystem` 5f3b858 on main, README commits aside):

| library | source | Apple | ours | missing | commands need / missing | boot need / missing | libSystem init imports / missing |
|---|---|---|---|---|---|---|---|
| libsystem_trace | closed | 197 | 197 | 0 | 3 / 3 | - | 2 / 2 |
| libcorecrypto | closed (published for review only); ours in libsystem src/corecrypto | 1088 | 884 | 204 | - | - | 3 / 3 |
| libcorecrypto_trace | closed (variant of libcorecrypto) | 1088 | 0 | 1088 | - | - | 3 / 3 |
| libcorecrypto_noasm | closed (variant of libcorecrypto) | 1073 | 0 | 1073 | - | - | 3 / 3 |
| libsystem_configuration | open (configd) | 36 | 0 | 36 | - | - | 3 / 3 |
| libsystem_asl | open (syslog) | 219 | 23 | 196 | 3 / 0 | - | 1 / 1 |
| libsystem_containermanager | closed | 423 | 380 | 43 | - | - | 1 / 1 |
| libsystem_sanitizers | closed | 57 | 0 | 57 | - | - | 1 / 1 |
| libsystem_secinit | closed | 5 | 0 | 5 | - | - | 1 / 1 |
| libsystem_featureflags | closed | 2 | 0 | 2 | - | - | 1 / 1 |
| libsystem_c | open (Libc) | 1338 | 1338 | 0 | 425 / 0 | 1 / 0 | 11 / 0 |
| libsystem_kernel | open (xnu) | 1581 | 1581 | 0 | 239 / 0 | 28 / 0 | 20 / 0 |
| libsystem_info | open (Libinfo) | 431 | 431 | 0 | 82 / 0 | - | - |
| libxpc | closed (ours is written) | 800 | 800 | 0 | 9 / 0 | 36 / 0 | 4 / 0 |
| libsystem_m | open (Libm) partly | 846 | 846 | 0 | 41 / 0 | - | - |
| libsystem_pthread | open (libpthread) | 209 | 209 | 0 | 19 / 0 | - | 18 / 0 |
| libdyld | open (dyld) | 218 | 150 | 68 | 7 / 0 | 1 / 0 | 12 / 0 |
| libcommonCrypto | open (CommonCrypto; corecrypto under it is not usable) | 245 | 222 | 23 | 18 / 0 | - | - |
| libsystem_malloc | open (libmalloc) | 118 | 118 | 0 | 5 / 0 | 2 / 0 | 11 / 0 |
| libdispatch | open | 408 | 408 | 0 | 8 / 0 | 2 / 0 | 4 / 0 |
| libsystem_platform | open (libplatform) | 192 | 192 | 0 | 7 / 0 | - | 1 / 0 |
| libcopyfile | open | 11 | 11 | 0 | 6 / 0 | - | - |
| libremovefile | open | 14 | 14 | 0 | 6 / 0 | - | - |
| libsystem_blocks | open (libclosure) | 19 | 19 | 0 | 4 / 0 | 2 / 0 | - |
| libquarantine | closed | 78 | 13 (answers nothing) | 65 | 5 / 0 | - | - |
| libsystem_coreservices | closed | 18 | 9 | 9 | 2 / 0 | - | 2 / 0 |
| libsystem_darwin | closed | 75 | 75 (answers nothing) | 0 | 1 / 0 | - | 3 / 0 |
| libmacho | open (cctools) | 90 | 90 | 0 | 3 / 0 | - | - |
| libsystem_notify | open (Libnotify) | 23 | 23 | 0 | - | 1 / 0 | 1 / 0 |
| libsystem_sandbox | closed | 167 | 5 (answers nothing) | 162 | 1 / 0 | - | - |
| libunwind | open (LLVM) | 43 | 43 | 0 | 1 / 0 | - | - |
| libsystem_networkextension | closed | 188 | 0 | 188 | - | - | - |
| libcache | closed | 34 | 0 | 34 | - | - | - |
| libsystem_eligibility | closed | 18 | 0 | 18 | - | - | - |
| libsystem_dnssd | open (mDNSResponder) | 61 | 45 | 16 | - | - | - |
| libkxld | open (xnu) | 13 | 0 | 13 | - | - | - |
| libkeymgr | open (keymgr) | 11 | 0 | 11 | - | - | - |
| libsystem_symptoms | closed | 10 | 0 | 10 | - | - | - |
| libcompiler_rt | open (LLVM) | 147 | 140 | 7 | - | - | - |
| libsystem_trial | closed | 6 | 0 | 6 | - | - | - |
| libsystem_darwindirectory | closed | 3 | 0 | 3 | - | - | - |
| libunc | closed | 2 | 0 | 2 | - | - | - |
| liblaunch | partly (launchd-842) | 0 | 0 | 0 | - | - | - |
| libsystem_collections | open (Libc) | 57 | 57 | 0 | - | - | - |
| **total** | | 11662 | 7059 | 4603 | | | |

* **Boot test** (private FreeBSD 14.5 VM, `darwinator` a02933c, `use_cache=0`, at `libsystem` 5f3b858 plus the libraries merged
  after it, with `_os_trace_basesystem_storage_available` supplied by a temporary C stub): `test/run.sh`'s program passes all
  its checks in a fresh chroot, and, with the root copied to the real `/usr/lib`, Apple's commands from `cmds` run on our
  libraries alone: 463 of 869 cases identical to macOS.  329 of the 406 failures (of the 822 cases in the report) are a
  library outside libSystem that we do not build (libutil, libbz2, libxo, libmd, libedit, libncurses); the rest looked at are
  host differences (host name, user, file system order) and commands not on the path.
* **libsystem_trace** is on `main` (`src/closed/trace`, 197 of 197, `_os_trace_basesystem_storage_available` included, so
  `libsystem_darwin`'s import binds).  Ran in the full root under darwinator; not verified: what logd receives.
* **Fixed by the boot test**: libpthread was built with the alloc-once key of libxpc (1; Apple's is 16), so `fork()` crashed in
  any process with libxpc once something had called `pthread_atfork`; libdispatch did not load libobjc.
* **In the image**: `iso/build.sh` puts the full root in `/usr/share/pearos/system-root` (`SYSTEMLIBS=none` leaves it out).
  Nothing loads it by default.  No image has been built with it.

## libcommonCrypto and the macOS comparisons (2026-12-25, later)
* **libcommonCrypto** has 222 of 245 names: our code over OpenSSL 3.5.4 `libcrypto` (Apache-2.0, linked statically) and Apple's
  `libcn`.  Missing: the 23 collaborative key generation calls (`CCCKG*`, `CCCKG2*`); their protocol is corecrypto's and is not
  published, so there is no stand-in.  `test/commoncrypto_full_test.c` gives the same 2938 lines with Apple's library on macOS
  26.7.2, with ours on macOS, and with ours in the FreeBSD full root.
* **libsystem_trace** matches Apple's in `src/closed/trace/mac.sh` (11 sections), including the blob
  `os_log_fmt_compose` and `os_log_backtrace_serialize_to_blob` write into and the signature of `os_log_fmt_compose`
  (`blob, format, style, level, errno, items, public data, size, private data, size`), both measured.
* **Closed libraries** (`test/closed.sh`): featureflags, secinit, sanitizers, coreservices and quarantine give the same output.
* These comparisons run on the lab's Mac VM; the hosted macOS runners can stay queued for hours.

## `libsystem_malloc` on a Mac and with the dyld cache
Not a defect of our library.  dyld replaces a library of the cache with a file on disk only when
`ProcessConfig::DyldCache::isOverridablePath()` allows it (`dyld/upstream/dyld/dyld/DyldProcessConfig.cpp`): on a customer cache
that is `libdispatch.dylib` alone.  pearOS runs the same dyld on the same customer cache, so it keeps Apple's too, as macOS
does.  Without the cache (`kern.darwinator.use_cache=0`) ours is the one loaded.

## The libraries outside libSystem: the commands on our own root (2026-12-25)

Apple's commands (`cmds`) replayed against macOS 26.7.2 on a private FreeBSD 14.5 VM, `use_cache=0`, the full root copied to
`/usr/lib`, `darwinator` 089acd9, 869 cases recorded on the Mac the same day.

| root | identical |
|---|---|
| full root alone | 486 of 869 |
| with `thirdparty/cache-libs` | 767 of 869 (770 with our `bash` as the case shell) |

Added for this: `libmd`, `libxo`, `libsbuf`, `libipsec.A`, `libiconv.2`, `libresolv.9` (`thirdparty/cache-libs`) and
`libsystem_configuration` (36 of 36, `libsystem`; `libresolv` imports from it).  `libutil`, `libbz2`, `libncurses`, `libedit`,
`liblzma`, `libz` and others were already built by `cache-libs` and only had to be in the root (`iso/build.sh` unpacks the
release into `/usr/share/pearos/system-root`).

What still differs:

| cases | cause |
|---|---|
| 17 | `CoreFoundation.framework` missing: `libarchive` (`bsdtar`, `cpio`) and `mtree` |
| 1 | `libsysmon` (closed, needs `sysmond`): `pgrep` |
| about 80 | host: file system (`du`, `ls`, `stat`, `df`, directory order), user and host names, kernel version |
| some of them | no `opendirectoryd` in the test (`chmod +a everyone`), no macOS terminfo (`less`, `more`, `ul`), `manpath` and `strip` not in the image, `su` (no PAM modules), `nohup` |

Not verified: an image built with this step; `libxml2` still needs `libicucore` (`thirdparty/icu`) in that root; no command
links it.

## More closed libraries (2026-12-25, later; `libsystem` 76a8a7b)

| library | before | after | test on macOS 26.7.2 (`test/closed.sh`) |
|---|---|---|---|
| libsystem_sandbox | 6 of 167 | 167 of 167 | the same 84 lines as Apple's |
| libcache | 0 of 34 | 34 of 34 | the same 40 lines |
| libkeymgr | 0 of 11 | 11 of 11 | the same 8 lines |
| libsystem_trial | 0 of 6 | 6 of 6 | the same 56 lines |
| libsystem_configuration | 0 of 36 | 36 of 36 | see above |

* All written from the decompiled libraries, in `libsystem/src/closed`; built by `tools/small-libs.sh`.  On FreeBSD they are
  built and every import resolves against the full root; they were first run there in the re-check below.
* `libcache` evicts the least recently used key; Apple's policy is adaptive, so under pressure the two may drop different keys.
* `libsystem_sandbox`: a kernel without a policy answers success and writes nothing, so an empty container path or profile
  name is reported as "none" (`ENOTSUP`), as Apple's kernel does for an unsandboxed process.
* dirhelper: `launchd` now answers `0xb86e` and `0xb870` (`d` cd8e905); the directories, modes and owners `0xb870` makes were
  compared with Apple's `dirhelper` on the Mac.  The launchd that serves them was built but not run.
* **Still missing**: libsystem_containermanager (423), libsystem_networkextension (188), libcorecrypto (534: big-number modular arithmetic, `ccz`, DRBG and other names nothing imports),
  libsystem_eligibility (18), libkxld (13), libsystem_symptoms (10), libsystem_darwindirectory (3), libunc (2), and the gaps of
  libsystem_asl (196), dyld (68), commonCrypto (23), dnssd (16) and compiler_rt (7).

## libcorecrypto (ours, 2026-12-25)

Written from the standards and from the behaviour of macOS 26.7.2; no Apple corecrypto source or header.  MD5, SHA-1/224/256, AES, DES, ChaCha20, GHASH from BearSSL
(MIT), Blowfish and CAST from OpenBSD.  Has: digests, HMAC, PBKDF2, HKDF, NIST CTR-HMAC KDF, X9.63 KDF, random, ECB/CBC/CFB/CFB8/OFB/CTR/XTS, GCM, CCM, CMAC,
ChaCha20-Poly1305, key wrap, PKCS#7 and CTS padding, DER, number conversion, the fork handlers.  `test/corecrypto.sh` (libsystem) gives 1806 identical lines with
Apple's library; the same program linked to our dylib gives them under darwinator too.  Behaviour learned by the comparison: AES-CTR counts in the last 64 bits;
CTS of exactly one block passes it through the cipher twice; `ccn_write_uint` is left-aligned and keeps the top bytes when the buffer is short; DER integers with a
redundant leading zero are refused also by the non-strict calls.  HMAC-MD2 differs (Apple's is not RFC 2104 over its own MD2).

Added later the same day (libsystem `4bf5ea8`..`9b65fc9`): big number add, AES-SIV, scrypt, X25519/X448, Ed25519/Ed448, elliptic
curves P-192 to P-521 and RSA, over OpenSSL 3.5.4's libcrypto (linked statically, as in libcommonCrypto) with corecrypto's structure
layouts of our own, measured on 26.7.2.  `test/corecrypto_pk_test.c`: 1290 lines identical with Apple's library on macOS, and the same
1290 lines from Apple's test binary with our dylib loaded under darwinator (`DYLD_LIBRARY_PATH`).  425 of 1088 exports.
Behaviour learned: HMAC-MD2 adds no padding block in the outer hash; curve key generation draws from the caller's generator once
before the candidate and takes the bytes as the number's words; `b` of the curve block is in Montgomery form except for P-192 and
P-521; Ed448 signatures are randomized; `ccrsa_pub_crypt` reduces a value above the modulus.
Known differences: PBKDF2 over MD2; RSA key pairs come from OpenSSL's generator, not the caller's.

Of the 312 names that commands, Security and the libSystem libraries import (commonCrypto here is over OpenSSL and does not count), 206 are ours.
Later (libsystem `188db03`..`e3a3087`) the other 106 were added: all 312 are ours, 554 of 1088 exports.  DH; ML-KEM, ML-DSA and
Kyber (pq-crystals in `upstream/kyber`); RFC 6637; ECIES; HPKE (X25519, HKDF-SHA256, AES-128-GCM, sender); ECVRF draft-03
verification; SRP verifiers; SPAKE2+ P-256 registration; SAE with hash-to-element; EC private keys in DER and deterministic
generation; `cclr`; `fipspost_post` (our own known answers, not FIPS validated).  `corecrypto_pk_test` then gives 4534 lines,
identical with Apple's library (random draws included where the test counts them).  Learned: Apple's "Kyber" is FIPS 203's draft
(no hash of the message, no domain byte); ECIES puts the ephemeral public value first and its GCM modes are told apart by values
in the mode structure; SAE's commitment scalars are two draws reduced to [1, r-1] between two blinding draws; VRF answers -87
for a bad point, -88 for a small-order key, -89 for a wrong proof.

884 of 1088 exports (libsystem `e132555`): added ccz/cczp, the mode factories, X-Wing, whole RSA operations, Shamir sharing, the DRBGs and generators, EC signing and key
forms, ECIES with a shared secret, Ascon-128a, ECVRF proving, hashing to the NIST curves, RSA blind signatures (RFC 9474), RSA keys from their primes or from d.
`test/corecrypto.sh` runs 17 programs, all identical with Apple's library on macOS 26.7.2; the newest (`_s` to `_z3`) have not been run under darwinator.
Behaviour learned: EC generation makes several draws from the caller's generator around the candidate; Ascon's MAC restarts the rate block on every call, so the MAC
of parts differs from that of the whole; the `cch2c` suites are the early-draft SSWU-RO ones (HKDF, not expand_message_xmd) and their info objects are data
symbols; the RSABSSA blinding factor is drawn as a Montgomery form value.  Missing (204): cche 73, ccsigma 27, ccsrp 21, ccspake 19, cchpke 12, ccckg2 12,
ccckg 11, ccsae 10, ccec 8 (blinding, compact transform, RFC 6637 diversified wrap), ccapsic 8, `ccrsa_generate_key_deterministic` and two singles.

## asl, kxld, unc, compiler_rt, and the closed libraries on FreeBSD (2026-12-25, later)

| library | before | after | check |
|---|---|---|---|
| libsystem_asl | 23 of 219 | 219 of 219 (Apple's `syslog`, unmodified) | `test/asl_test.c`: the same lines on macOS 26.7.2 and in the full root (objects, queries, client, `syslog`, `fork`; no syslogd in the root, so delivery is not checked) |
| libkxld | 0 of 13 | 13 of 13 (xnu `libkern/kxld`) | built only |
| libunc | 0 of 2 | 2 of 2 (version symbols, values of 26.7.2) | built only |
| libcompiler_rt | 140 of 147 | 146 of 147 (`__chkstk_darwin` is libsystem_pthread's) | built only |

* `test/closed-freebsd.sh` (full root, darwinator, `use_cache=0`): keymgr, trial and cache print the same lines as Apple's on
  macOS.  sandbox runs to the end; the calls that depend on the kernel's Sandbox policy answer differently (darwinator has
  none) and `rootless_preflight` has no manifest to read.
* **Still missing** (names): libsystem_containermanager (423), libsystem_networkextension (188), libsystem_eligibility (18),
  libsystem_symptoms (10), libsystem_darwindirectory (3), dnssd (16: newer SPI that the published mDNSResponder does not
  contain), dyld (68), commonCrypto (23).
* (superseded, see the containermanager section below) libsystem_containermanager, analysed but not written: 764 functions; the XPC protocol is a `Command` number plus
  dictionary keys (create/lookup 0x26, query 0x27, delete 3, references 0x2f, info 0x33, and about 30 single calls).  Query
  replies of Apple's daemon carry serialised sets (`CSet` with a `SROM` string table and a perfect hash), which the client
  has to decode.

## libsystem_containermanager (2026-12-25)

`libsystem/src/closed/containermanager`, 380 of 423 exports, written from the decompiled library of macOS 26.7.2.

Wire and formats (all verified against Apple's library and daemon on the Mac):

* XPC dictionary with `Command`: 2 replace, 3 delete, 4 reclaim, 5/6 set/get info value, 8 recreate, 9 regenerate UUID, 10 delete by identifier, 11/12 delete content,
  18-20 code signing info, 21 data protection, 22 restored container, 23 disk usage, 24/30 migration, 26 shared content, 28/29 user managed assets, 32 personas,
  33/34 flush caches, 35 sandbox extension, 36 bundle lookup, 37 repair, 38 app group by identifier, **39 query** (all `container_create_or_lookup_*`), 44 from path,
  46 background tasks, 47 to 49 references, 50 authorize, 51 info.
* Errors: `ReplyErrorExtended {ErrorType, ErrorCategory, ErrorPOSIXErrno, ErrorPath, ErrorMessage}`.
* Query reply: `ReplyContainerSet` (data: `CSet` header, 24-byte entries of UUID, class and flags, uid, then an `SROM` string table of 6 strings per entry; Apple's
  daemon adds a perfect hash and stores equal strings once, ours writes a plain table and Apple's reader accepts it), `ReplyContainerTokens`, `ReplyContainerInfos`,
  `ReplyFlags`, `ReplyGeneration`.
* Serialised references `CmCo:1:class:uid:uuid:T:base64(identifier):base64(path component):base64(persona)`.

Checks: `test/closed.sh OUT containermanager` on the Mac: 107 identical lines (pure functions, sets and references written by one library and read by the other,
queries to Apple's daemon).  Under darwinator: see the re-check below.

Later (2026-12-25): `container_perfect_hash_*` (a minimal perfect hash of 64-bit keys, "PHsh" bytes, read both ways by Apple's library and ours), the test seams
`CM*SEAM_DEFAULT` / `gCM*Seam` / `container_seam_*` for Dispatch, FS (90 entries), Notify, PWD, Quarantine and Sandbox (entry order as Apple's; this library does not
call through them), `container_paths_context_*` and `container_paths_copy_part_subpath`.  `test/closed.sh containermanager` on the Mac: 646 identical lines; the
library builds on FreeBSD.

Not written (43): `container_traverse_*` (33), the `container_paths_*` calls that walk the disk or compose root paths (6: copy_container_at, copy_container_from_path,
copy_container_root_path_for_context, copy_uid_home_relative, create_uid_home_relative, enumerate_containers_at), log replication (3), the container seam
(needs copy_container_at).  Used by containermanagerd itself; the library must not replace the cache's copy where Apple's containermanagerd runs.

## The commands on our own root, after the missing parts (2026-12-25, later)

Same method (private FreeBSD 14.5 VM, `use_cache=0`, 869 cases recorded on macOS 26.7.2, `opendirectoryd` and `sysmond` under the launchd of d).

| root | identical |
|---|---|
| before (full root + `cache-libs`) | 770 of 869 |
| + CoreFoundation, ICU, terminfo, `opendirectoryd`, `everyone` group, `man`, `strip` | 783 of 869 |
| + SecTask calls, `sysmond` + `libsysmon`, `pgrep` signed, PAM modules | 789 of 869 |

| part | where | checked |
|---|---|---|
| CoreFoundation at its Mac path, naming libSystem, libobjc, libicucore | CoreFoundation `--needed`, `--syslibroot`; iso system root | every undefined symbol is exported by the root; `mtree` cases |
| `Security.framework`, two calls only (`libarchive`) | Security `sectask-only/`; iso | same lines as Apple's on macOS; `bsdtar`, `cpio` run |
| `sysmond`, `libsysmon` | d `darwin/sysmond`, libsystem `src/closed/sysmon` | on macOS both ways: our library with Apple's daemon, our daemon gives the rows of Apple's; `pgrep`, `pkill` under darwinator |
| terminfo | thirdparty `cache-libs` (Apple's `terminfo.src`) | 2684 entries as the Mac; `less`, `more`, `ul` |
| `man`, `manpath`, `strip` | cmds | on macOS; `strip` cases |
| PAM modules `group`, `launchd`, `nologin`, `rootok`, `uwtmp` | Security `build-pam.sh`, `install.sh` | built and loaded by libpam; their behaviour is not tested one by one |

The 80 that differ: `nohup` (no `_vprocmgr_detach_from_console` in the launchd of d), `su` (`pam_opendirectory` needs
`OpenDirectory.framework`, not in this root), `ipcs -M` (no `kern.sysv.ipcs.shm` sysctl in darwinator); the other 77 are
`ls`, `du`, `df`, `stat`, `mtree`, `pax`, `tar`, `cpio`, `find`, `chmod`/`chflags` + `ls`, host and user names: file system and
machine (read by group, not each one proven).

Later the same day: `nohup` and `ipcs -M` were fixed ([CMDS-IN-BIN.md](CMDS-IN-BIN.md)); the replay was not repeated.

Not done: an image has not been built with these steps.


## libsystem_eligibility (2026-12-25)

18 of 18 exports (`libsystem/src/closed/eligibility`).  `test/closed.sh OUT eligibility` prints the same 261 lines with Apple's library and ours
on macOS 26.7.2 (answers and inputs of every domain number 0-229, names, error texts, the three answer files, the daemon calls that change nothing).

* Answers are read, not asked: `/private/var/db/os_eligibility/eligibility.plist` (most domains), `/private/var/db/eligibilityd/eligibility.plist`
  (seven domains), `.../eligibility_allowlists.plist` (precise locations, with a built-in list of 12 regions).  Changes go to
  `com.apple.eligibilityd` (`eligibility_message_type` 1-11).  pearOS has no eligibilityd: those calls answer 54.
* A file that cannot be read is not an error for `os_eligibility_get_domain_answer` (answer 1, the inputs still reported).
* How the domain table was made: the library's own functions, with `open` interposed to hand it a plist that answers every domain.

Still missing: libsystem_networkextension (188), libsystem_symptoms (10: a client-side reporting engine with rate filters and its own message
protocol to `com.apple.usymptomsd`), libsystem_darwindirectory (3: a reader of an mmapped XPC-serialised record store), libsystem_containermanager (43).

## Tip: decompiling a library extracted from the x86_64 cache

`ipsw dyld extract` leaves stubs that Ghidra names wrongly (every call of darwindirectory came out as one local function, and the callers were cut off as
non-returning).  Resolve each `__stubs` slot on the Mac (dlopen the library, read the pointer the stub jumps through, `dladdr`), rename the stub
functions with a Ghidra pre-script and switch off both "Non-Returning Functions" analysers before analysis.

## libsystem_darwindirectory and libsystem_symptoms (2026-12-25)

| library | names | where (`libsystem/src/closed`) | check on macOS 26.7.2 (`test/closed.sh`) |
|---|---|---|---|
| libsystem_darwindirectory | 3 of 3 | `darwindirectory` | the same 358 lines: every user and group of the Mac's store, by id, name and UUID |
| libsystem_symptoms | 10 of 10 | `symptoms` | the same 61 lines: the test is usymptomsd and symptomsd and prints every byte sent (clock and unused name bytes apart) |

* **Record store** (`/private/var/db/DarwinDirectory/local/recordStore.data`, else `/System/Library/DarwinDirectory/system/recordStore.data`):
  an xpc serialisation of a dictionary with `ddrsKeyBootUUID` (all zero or the boot session), `ddrsKey{User,Group}RecordList` and
  `ddrsKey{User,Group}{ID,Name,UUID}Map` (text -> int64 index).  Reload on `notify(3)` `com.apple.darwindirectory.local`.
  The library stops the process when there is no store, as Apple's does, and **pearOS has nothing that writes one yet**.
* **usymptomsd messages**: XPC `{payload: data}` of nested 4-byte-header records; layout in `symptoms/symptoms.h`.  pearOS has
  no usymptomsd or symptomsd: the library then gives the connection up, as on a Mac without the daemon.
* Not tested: the age limit across a reboot, the reconnect back-off delays, the behaviour after a second lost connection.
* **libsystem_networkextension (188) is still missing.**  It is large (about 18,800 lines of decompiled code without logging:
  `ne_session_*`, `NEHelper*`, `ne_tracker_*`, `ne_trie_*`, the app UUID cache) and needs a task of its own.

## libsystem_networkextension (2026-12-25)

188 of 188 exports (`libsystem/src/closed/networkextension`), written from the library of macOS 26.7.2; this closes the "still
missing" entries above.  `test/closed.sh OUT networkextension` prints the same 23615 lines with Apple's library and ours.
`tools/small-libs.sh` builds it on FreeBSD (188 of 188; run there in the re-check below).

* The test stands for every daemon (`test/networkextension_interpose.c`): it prints each XPC message and answers it, and
  redirects the files and `net.necp.*`.  Nothing was checked against a live nehelper or nesessionmanager answering for real
  operations, and pearOS has neither daemon.
* nehelper: XPC mach service `com.apple.nehelper`, dictionaries with `delegate-class-id` (12: trackers, `tracker-command`
  1 list, 2 domains of an application).  Sessions go to `com.apple.nesessionmanager` (its flow divert name when sandboxed).
* Trackers: `/private/var/db/com.apple.networkextension.tracker-info` is a saved `ne_trie`, searched from the end of the name;
  a program that may not read it builds the same trie from nehelper's reply.  A socket to a tracker gets option `0x1125`.
* Apple's `ne_tracker_validate_domain` stops the process on a negative length; ours answers false.

`_get_user_dir_suffix` (libsystem_coreservices): a sandboxed app gets the name of its container, as on macOS (not checked in a sandboxed process); any caller runs the
one-time lookup, which is why Apple's leaves errno 34 there.
## The names still missing on 2026-12-25 before this round, by purpose
Lists made from our built libraries against Apple's exports of macOS 26.7.2, before the work described further down.

### libdyld (68)
| purpose | n | names | source |
|---|---|---|---|
| another process's images: the old SPI (lldb, `vmmap`, `sample`) | 14 | `_dyld_process_info_create` `_dyld_process_info_for_each_aot_image` `_dyld_process_info_for_each_image` `_dyld_process_info_for_each_segment` `_dyld_process_info_get_aot_cache` `_dyld_process_info_get_cache` `_dyld_process_info_get_platform` `_dyld_process_info_get_state` `_dyld_process_info_notify` `_dyld_process_info_notify_main` `_dyld_process_info_notify_release` `_dyld_process_info_notify_retain` `_dyld_process_info_release` `_dyld_process_info_retain` | open: `libdyld/dyld_process_info*.cpp` |
| process snapshots and image notifications (crash reports, profilers) | 12 | `dyld_process_create_for_current_task` `dyld_process_create_for_task` `dyld_process_dispose` `dyld_process_register_for_event_notification` `dyld_process_register_for_image_notifications` `dyld_process_snapshot_create_for_process` `dyld_process_snapshot_create_from_data` `dyld_process_snapshot_create_metrics` `dyld_process_snapshot_dispose` `dyld_process_snapshot_for_each_image` `dyld_process_snapshot_get_shared_cache` `dyld_process_unregister_for_notification` | open: `libdyld_introspection` |
| the dyld shared cache: which files, images, mapping | 14 | `dyld_for_each_installed_shared_cache` `dyld_for_each_installed_shared_cache_ex` `dyld_for_each_installed_shared_cache_with_system_path` `dyld_shared_cache_copy_uuid` `dyld_shared_cache_for_each_file` `dyld_shared_cache_for_each_image` `dyld_shared_cache_for_each_subcache4Rosetta` `dyld_shared_cache_for_file` `dyld_shared_cache_get_base_address` `dyld_shared_cache_get_mapped_size` `dyld_shared_cache_is_mapped_private` `dyld_shared_cache_pin_mapping` `dyld_shared_cache_unpin_mapping` `dyld_shared_subcache_get_info4Rosetta` | open: `libdyld_introspection` (the two `4Rosetta` calls: `framework/LegacyAPIShims.mm`) |
| contents and names of a snapshot's images (symbolication, HWTrace) | 12 | `_dyld_framework_HWTrace_spis_enabled` `dyld_image_content_for_section` `dyld_image_content_for_segment` `dyld_image_copy_uuid` `dyld_image_for_each_section_info` `dyld_image_for_each_segment_info` `dyld_image_get_file_path` `dyld_image_get_installname` `dyld_image_local_nlist_content_4Symbolication` `dyld_image_release_4HWTrace` `dyld_image_retain_4HWTrace` `dyld_image_segment_data_4HWTrace` | open: `libdyld_introspection` |
| Mach-O files: slices, architectures, dependents, symbols | 14 | `macho_arch_name_for_cpu_type` `macho_arch_name_for_mach_header` `macho_best_slice` `macho_best_slice_in_fd` `macho_cpu_type_for_arch_name` `macho_dylib_install_name` `macho_for_each_defined_rpath` `macho_for_each_dependent_dylib` `macho_for_each_exported_symbol` `macho_for_each_imported_symbol` `macho_for_each_runnable_arch_name` `macho_for_each_slice` `macho_for_each_slice_in_fd` `macho_source_version` | open: `libdyld/utils.cpp` |
| version data | 2 | `dyldVersionNumber` `dyldVersionString` | generated by Apple's build |

### libsystem_containermanager (43)
| purpose | n | names | source |
|---|---|---|---|
| walking a container tree (size, repair, data protection) | 30 | `_container_traverse_continuation_create` `_container_traverse_continuation_free` `_container_traverse_continuation_pop` `_container_traverse_continuation_push` `_container_traverse_get_last_path_component` `_container_traverse_path_pop` `_container_traverse_path_push` `_container_traverse_state_deinit` `_container_traverse_state_init` `container_traverse_directory` `container_traverse_node_copy` `container_traverse_node_copy_unlocalized_description` `container_traverse_node_free` `container_traverse_node_get_depth_from_origin` `container_traverse_node_get_name` `container_traverse_node_get_optional_alloc_size` `container_traverse_node_get_optional_dp_class` `container_traverse_node_get_optional_file_id` `container_traverse_node_get_optional_flags` `container_traverse_node_get_optional_gid` `container_traverse_node_get_optional_link_count` `container_traverse_node_get_optional_mode` `container_traverse_node_get_optional_parent_fd` `container_traverse_node_get_optional_uid` `container_traverse_node_get_path` `container_traverse_node_get_subordinate_count` `container_traverse_node_is_directory` `container_traverse_node_is_regular_file` `container_traverse_node_is_symlink` `container_traverse_node_optional_has_acl` | closed |
| container paths on the disk (create, copy, enumerate) | 6 | `container_paths_copy_container_at` `container_paths_copy_container_from_path` `container_paths_copy_container_root_path_for_context` `container_paths_copy_uid_home_relative` `container_paths_create_uid_home_relative` `container_paths_enumerate_containers_at` | closed |
| log replication into a container | 3 | `container_log_replication_disable` `container_log_replication_enable_to_uid_relative_path` `container_log_replication_prune_for_uid` | closed |
| test seams | 4 | `CMCONTAINERSEAM_DEFAULT` `container_seam_container_reset` `container_seam_container_set_common` `gCMContainerSeam` | closed |

### libsystem_dnssd (16)
| purpose | n | names | source |
|---|---|---|---|
| record/query attributes: DNSSEC validation, failover, resolver override | 9 | `DNSServiceAttrCreate` `DNSServiceAttrFree` `DNSServiceAttrSetFailoverPolicy` `DNSServiceAttrSetValidationData` `DNSServiceAttrSetValidationPolicy` `DNSServiceAttributeSetResolverOverride` `DNSServiceGetValidationData` `kDNSServiceAttrAllowFailover` `kDNSServiceAttrValidationRequired` | closed (newer than the published mDNSResponder) |
| the `...Ex` calls: browse, resolve, query, getaddrinfo with attributes | 4 | `DNSServiceBrowseEx` `DNSServiceGetAddrInfoEx` `DNSServiceQueryRecordEx` `DNSServiceResolveEx` | closed |
| connection for another app, resolver defaults | 2 | `DNSServiceCreateDelegateConnection` `DNSServiceSetResolverDefaults` | closed |
| peer connection | 1 | `PeerConnectionRelease` | closed |

### libcompiler_rt (1) and libcommonCrypto (23)
`__chkstk_darwin` (a re-export of libsystem_pthread's in Apple's compiler_rt), and the collaborative key generation calls `CCCKG*` / `CCCKG2*`
(the CommonCrypto layer is published, the corecrypto protocol `ccckg`, `ccckg2` is not).


## Re-check without the cache (2026-12-25)

Private FreeBSD 14.5 VM, `darwinator` d98794f, `use_cache=0`, root of `libsystem/tools/full.sh`, no file of Apple's in it except
the data files named below.  The programs are the ones built on macOS 26.7.2 (unchanged binaries), so the libraries are the
only difference.  Every run: all loaded images are the root's files (`LC_UUID`).  Scripts: `test/run.sh`,
`test/full-freebsd.sh`, `test/closed-freebsd.sh`.

| test | result without the cache |
|---|---|
| `test/run.sh` | 92 of 92 checks |
| corecrypto: `corecrypto_test`, `_pk_`, `_z_`, `_m_`, `_q_` | same as macOS (1822, 4534, 16346, 438, 149 lines) |
| `commoncrypto_full_test`, `asl_test` | same as macOS (2938, 11 lines) |
| secinit, sanitizers, keymgr, trial, cache, symptoms | same as macOS |
| eligibility, darwindirectory | same as macOS with the Mac's answer files and record store copied into the root (without the store the library stops the process, as Apple's does) |

The other libraries depend on the machine, so they were also compared with **Apple's library on the same darwinator** (from the
dyld cache, `use_cache=1`, same programs and files):

| library | ours against Apple's on darwinator |
|---|---|
| containermanager, secinit | identical (646 lines; daemon calls fail with 51, no containermanagerd) |
| featureflags | the same 3325 lines, in another order (directory order) |
| symptoms | Apple's stops with an illegal instruction after 26 lines; ours gives macOS's 61 lines |
| networkextension | 25 lines: which of two identifiers with one UUID wins (dictionary order of our `libxpc`); one connection printed without a name; `sandbox_init` (no `libsandbox.1` in this root) |
| quarantine | 1 line: a call on a deleted file answers 0, Apple's 22 (macOS: 2).  Fixed, see below |
| sandbox | 5 results: with no policy in the kernel Apple's answers "in a container", ours `ENOTSUP` (chosen before, see above).  Fixed, see below |
| coreservices | 5 lines: errno 2, Apple's 1, for directories relative to `/dev`; Apple's also answers one with `/System/Volumes/Data/.Trashes/0/`.  Fixed, see below |

Found and fixed by this run:

* `libxpc`: `xpc_create_from_plist` took XML with text before `<plist>`; Apple's returns NULL (`test/plist_cache_test.c`, same
  43 lines as Apple's).
* `libsystem_networkextension`: the tracker file was not read before its first notification; Apple's reads it (its
  `cache_ok` byte starts true).  A Mac with `notifyd` never shows it.

Not covered: the replay of the Apple commands and the boot test above (run before on a private VM with `use_cache=0`, not
repeated); the new collaborative key generation test (`ckg_test`) was not run here.  Note: with the cache mapped,
`DYLD_LIBRARY_PATH` did put our `libcorecrypto` (and 39 other libraries) in place of the cached ones on this darwinator, unlike
what `isOverridablePath` suggests for a customer cache; not studied.

### The open differences, closed (2026-12-25)

Same method on a new private VM: Apple's libraries from the cache against ours on the same darwinator.

| difference | wrong side | fix |
|---|---|---|
| quarantine, deleted file (0, Apple 22) | libquarantine | Apple's empties the text buffer after every answer of the kernel (disassembly of `_qtn_file_init_with_path`) |
| sandbox, 5 answers | darwinator | `__mac_syscall("Sandbox", 4)` answers `ENOTSUP` (`ESRCH` for no process), `0x33` `ENODATA`, as measured for an unsandboxed program on macOS 26.7.2; before, Apple's library said "in a container" |
| coreservices, errno under `/dev` | darwinator and libsystem_coreservices | `getattrlist` gave the data volume's mount point for `/dev`; `statfs` in a chroot gave the path outside; without create Apple's does not test that the directory exists |
| networkextension, which identifier wins | libxpc | dictionaries iterate as Apple's: 7 buckets, djb2 of the key, newest first, a received message in its own order (`libxpc/test/dict_order_test.c`) |

After the fixes: coreservices, quarantine and sandbox identical.  networkextension differs in the `sandbox_init` line only (no
`/usr/lib/libsandbox.1.dylib` in the test root; nothing of ours builds it); three lines of an asynchronous event are sometimes
missing from one run of ours (timing).

New tests, compared with macOS 26.7.2 (`test/closed.sh`, `test/closed-freebsd.sh`): `libunc` (2 lines), `libcompiler_rt`
(every helper with fixed inputs, 102 lines; the half precision calls take and return a 16 bit integer), `libkxld` (links a test
kext against another, plus its errors, 24 lines).  All three identical.  `kxld_link_split_file` is only looked up.

Open:

* darwinator has no Quarantine policy: `_qtn_file_apply_to_path` succeeds and stores nothing, reading a file gives `EINVAL`
  where macOS gives the attribute or `ENOENT`; `_qtn_proc_init_with_self` differs the same way.
* `test/closed.sh containermanager` differed by one item on the Mac VM used here (two containers instead of one in a list);
  not touched by this work, not studied.

## Recount of 2026-12-25, from the built binaries

Full root of `tools/full.sh` (`libsystem` main 41cd41b, FreeBSD 14.5 lab VM): **43 libraries, 0 strong imports unresolved**.  Export tries read with
`llvm-objdump --exports-trie`, compared with `dyld_info -exports` of macOS 26.7.2 (25G332) for the same 44 libraries, re-exports and `$ld$` names left out
(`libsystem_kernel`, `_platform`, `_pthread`: the lists in `libsystem/exports`).  **Names only, not behaviour.**

| library | Apple | ours | missing |
|---|---|---|---|
| libcorecrypto | 1088 | 862 | 226 |
| libcorecrypto_trace | 1088 | 862 | 226 |
| libcorecrypto_noasm | 1073 | 847 | 226 |
| the other 41 libraries, each complete | 8413 | 8413 | 0 |
| **total** | **11662** | **10984** | **678** |

Complete: libcache, libcommonCrypto, libcompiler_rt, libcopyfile, libdispatch, libdyld, libkeymgr, libkxld, liblaunch, libmacho, libquarantine, libremovefile, libsystem_asl, libsystem_blocks, libsystem_c, libsystem_collections, libsystem_configuration, libsystem_containermanager, libsystem_coreservices, libsystem_darwin, libsystem_darwindirectory, libsystem_dnssd, libsystem_eligibility, libsystem_featureflags, libsystem_info, libsystem_kernel, libsystem_m, libsystem_malloc, libsystem_networkextension, libsystem_notify, libsystem_platform, libsystem_pthread, libsystem_sandbox, libsystem_sanitizers, libsystem_secinit, libsystem_symptoms, libsystem_trace, libsystem_trial, libunc, libunwind, libxpc.

What is left is `libcorecrypto` only (the same names in its `_trace` and `_noasm` variants).  Another session was still adding to it when this
was measured, so its three rows are a snapshot.

### The libraries finished in this round

| library | added | checked against macOS 26.7.2 |
|---|---|---|
| `libcommonCrypto` (CCCKG, CCCKG2: unpublished, reverse engineered) | 23 | `src/commoncrypto/mac.sh`: the same 72 lines in the four pairings of Apple's and our two parties |
| `libdyld` | 68 | `test/dyld_test.c` (run on macOS; names all exported) |
| `libsystem_dnssd` (attribute SPI, `...Ex` calls) | 16 | `src/libdnssd/spi-mac.sh`: the test is its own mDNSResponder, the same 97 lines of request bytes and answers |
| `libsystem_containermanager` (tree walk, lookups on disk, log replication) | 43 | `test/closed.sh OUT containermanager`: the same 1200 lines |
| `libcompiler_rt` (`___chkstk_darwin`) | 1 | a jump to `libsystem_pthread`'s routine |

Behaviour of 26.7.2 kept on purpose: `container_paths_copy_uid_home_relative` always answers NULL, `container_paths_create_uid_home_relative`
of types 2 and 3 (and so enabling log replication) stops the process.  Differences left: the dnssd tracker TLV of Apple's client is not sent, the
containermanager SPI logs less than Apple's.

### Run under darwinator (private VM, `use_cache=0`, the full root in a chroot)
`ckg_test`: the same 72 lines as macOS.  `dnssd_spi_test`: the same bytes except the delegate connection (the kernel here allows
`SO_DELEGATED_UUID`, macOS refuses it to an ordinary user).  `dyld_test`: no crash (the first run found one, fixed); the task process
info and snapshot calls answer an error (darwinator registers no `TASK_DYLD_INFO`, and there is no `Dyld.framework`).
`closed_test containermanager`: runs to the end, but the tree walk skips the content of directories that hold only files, because
**darwinator's `ATTR_DIR_ENTRYCOUNT` is `st_nlink - 2`, the number of subdirectories** (`src/syscalls_event.c`); macOS counts every
entry.  To fix in darwinator; `ATTR_CMN_DATA_PROTECT_FLAGS` also differs (0, macOS gives the class).

**Fixed in darwinator** (`tests/c/xnuanswers.c`; one Mac-built binary prints the same lines on macOS 26.7.2 and darwinator, 25 as a user,
28 as root): `ATTR_DIR_ENTRYCOUNT` counts every entry; `ATTR_CMN_DATA_PROTECT_FLAGS` is 3 (devfs: `EINVAL`, or left out of the returned
set); `task_info(TASK_DYLD_INFO)` and `proc_info` `SET_DYLD_IMAGES` as XNU; `SO_DELEGATED` / `SO_DELEGATED_UUID` for another program need
root or `com.apple.private.network.socket-delegate` (`EACCES`), `getsockopt` of them is `ENOPROTOOPT`.  `dyld_test`: the process info and
snapshot calls now succeed, but list fewer images than on the Mac (images of the shared cache are missing; not looked at; the test VM's
dyld and cache were not checked to be a matching pair).  Still different: `ATTR_DIR_LINKCOUNT` is `st_nlink` (APFS: 1).

## Behaviour pass of 2026-12-25 (full root of `main`, private VM, `use_cache=0`)
43 libraries, 0 strong imports unresolved. `test/expected.sh` (on a Mac) records what the programs of `test/` print, `test/expected-freebsd.sh`
runs the same binaries in the root. `test/base_test.c` is new: libdispatch, pthread, platform, libc, removefile, unwind, the XPC object API and
notifications had no behaviour test. Under launchd of `d` with `notifyd`, every line is the same as on macOS 26.7.2 (with the Mac's time zones
and `ro_RO` locale copied into the root; without them local time and the locale differ).

Fixed:
* `mach_error_string()` answered from a zeroed table; `libsystem_kernel` now builds xnu's `error_codes.c`.
* `_dyld_process_info_create()` about the caller itself returned NULL; `_dyld_process_snapshot` had no bytes (the published `AAREncoder.cpp` is
  emptied; `dyld/src/AAREncoder.cpp` is ours). darwinator answers `mach_vm_remap_new`.
* `pthread_setname_np()` failed under darwinator, so `pthread_getname_np()` was empty.
* `kern.bootsessionuuid` was missing.

The same as macOS: `run.sh` (0 failed), the closed libraries secinit, sanitizers, keymgr, trial, cache, eligibility, darwindirectory, symptoms,
unc, compiler_rt, kxld, and darwin, macho, blocks, asl, commoncrypto (both), the trace suites.

Differences left, from the machine or from a missing service (not from the libraries): featureflags `_os_feature_enabled_simple_impl` answers the
caller's default (there is no feature table); coreservices and sysdir (no dirhelper outside launchd, root against a user); quarantine and sandbox
(no kernel policy); containermanager (uid, file system order and sizes); networkextension (the kernel has no NECP attributes); dnssd (no
mDNSResponder); copyfile (UFS sizes and times); libinfo (other users and groups); libm (at most 2 ulp, except the documented `tgamma`, `lgamma`
and simd predicates). `malloc_test`: `malloc_size` of a `posix_memalign` aligned to 256 KiB is 65536 instead of 36864 since `libsystem_kernel`
has the error tables; the size depends on where the allocator places the block.

The Apple command cases: 90 of 869 fail on this bare root without launchd, the same set with the libraries before and after this pass (UFS
against APFS, no `sysmond`, no `opendirectoryd`, no `/Library/Developer`, other users). `libsandbox.1` is still missing.
`iso/build.sh` installs the whole `usr/lib` of the full root into `/usr/share/pearos/system-root`; nothing loads it by default.

## libsandbox and the kernel's Quarantine and Sandbox policies (2026-12-25)

No function of `libsystem_darwin`, `libquarantine` or `libsystem_sandbox` "answers nothing" any more (the tables above are older
measurements).  What was missing is below them.

| piece | where | checked against macOS 26.7.2 |
|---|---|---|
| `/usr/lib/libsandbox.1.dylib`, all 36 exports | `libsystem` `src/closed/libsandbox` | compiler: the same 35 lines on the Mac and in the root |
| `Quarantine` policy (attribute by path, descriptor, mount point; quarantine of a process; marks on what it creates; limits of the sandbox kind) | `darwinator` `src/macpolicy.c` | the same 453 lines |
| `Sandbox` policy, state only (apply, the same profile again, `EPERM` for another, built in names, `sandbox_check()` without an operation, a pid that does not exist) | `darwinator` `src/macpolicy.c` | the same 34 lines |

* Test: `libsystem/test/policy_test.c` (`test/closed.sh` records on a Mac, `test/closed-freebsd.sh` compares); `darwinator/tests/c/syscalls.c`
  has the kernel checks for CI.
* **No profile is evaluated.**  `sandbox_init()` succeeds and `sandbox_check(pid, NULL, 0)` says 1, but every operation is allowed.
  The engine is the plan of [SEATBELT-PLAN.md](SEATBELT-PLAN.md), still the owner's decision.  Our libsandbox does not run Scheme: it
  finds errors of syntax, version and files, not unknown operations, filters or missing parameters, and error texts have no backtrace.
* Difference on purpose: `Quarantine` refuses a file that the caller neither owns nor can read (macOS marks it).
* Not done: the path exclusion pattern of a process quarantine is not kept; `ENOTSUP` for libsandbox's user state, network approval,
  inspect, bundle verifier and container path calls.  In `closed_test sandbox` the root still differs from the Mac in
  `sandbox_check_by_uniqueid` (answers 0), mach extensions (`sandbox_issue_mach_extension`) and `rootless_*` (needs the SIP policy);
  the same before and after this change.
* macOS answers `__mac_syscall("Sandbox", 4)` with `ESRCH` in a forked child that has not executed a program; darwinator says `ENOTSUP`.


## The last differences on FreeBSD (2026-12-25, evening)

Private FreeBSD 14.5 VM, `use_cache=0`, `libsystem` c329383 full root, expectations recorded the same day on macOS 26.7.2.

### `networkextension_test`: 942 lines of difference, now 291

The library was not the cause: Apple's `libsystem_networkextension` run on the same darwinator differs from ours in 3 lines
(two asynchronous events that depend on timing, one dyld message).

| lines | cause | state |
|---|---|---|
| about 650 | darwinator ignored `SO_NECP_ATTRIBUTES` and the tracker marks, and answered an ignored socket option for a descriptor that is not a socket | fixed (`darwinator` d543315; `tests/c/xnuanswers.c`, the same 44 lines pass on macOS) |
| about 285 | no `nesessionmanager`: the manager is not running, so sessions have no status and no events | missing service |
| 2 | `kern.osversion` is `23G0` in darwinator, `25G332` on the Mac | fix on darwinator branch `darwin-25.6`, not merged (see note "Darwin 25.6.0") |
| 4 | signing identifier of process 1 and `CS_OPS_CDHASH` of an ad-hoc program | darwinator gap, open |

### The Apple command cases: 79 of 869 differ

With the full root, `cache-libs`, ICU, CoreFoundation, `SecTask` and OpenDirectory at the Mac's paths, `launchd`, `notifyd`,
`opendirectoryd`, `sysmond`, the group `everyone` and `/Library/Developer`.  Without the daemons and the group: 86.
No difference is in one of our libraries or commands.

| cases | cause | kind |
|---|---|---|
| 29 `ls`, 21 `du`/`stat`/`mtree` | UFS directory sizes, link counts, block counts and access times | machine |
| 11 `pax`/`tar`/`cpio`/`find` | directory order (the sorted output is the same) | machine |
| 6 `df` | device names, no APFS data volume | machine |
| 2 `cp -c` | UFS has no clones | machine |
| 3 `id`, `logname`, `hostname` | other user and host | machine |
| 2 `ipcs` | the clock | machine |
| `shar` | `/bin/sh` is FreeBSD's, not the `bash` of macOS (its `echo -n` prints `-n`) | test setup |
| `su`, `what`, `whereis` | no PAM stacks in this root, `/usr/bin/true` and compressed manual pages are FreeBSD's | test setup |
| `uname -srm` | darwinator says Darwin 23.6.0 | fix on darwinator branch `darwin-25.6`, not merged |

The four `chmod +a` cases need the group `everyone` and `opendirectoryd`, `pgrep` needs `sysmond`, `nohup` needs `launchd`.

### The shared cache was polluted by a program that overrides it (fixed)

Running a program in a root whose libraries override the dyld cache (`use_cache=1`) made every later program of the cache
crash at the `libSystem` initialiser: the first process kept its own entries for the read-only mappings, and what dyld patched
there went into the object that all share.  Fixed in `darwinator` 2b9d8c9.

## The system libraries by default: started, paused (2026-12-25)

Paused by the owner (work moved to the Swift runtime).  Code: `iso` branch `feat/system-libs-default`.  **Not on main, not tested**: only `sh -n` was run; no
image root was built and nothing was booted.  `base` needs no change so far.

What the branch does:

| piece | what |
|---|---|
| `tools/system-libs.sh` (from `build.sh`, `SYSTEMLIBS=own`, the default) | copies the staged `system-root` dylibs to `/usr/lib` and `/usr/lib/system`, and its frameworks where the image has no file of that name; puts our Mach-O dyld at `/usr/lib/dyld`; rewrites launch agents to the ELF launcher `/usr/local/libexec/dyld`; lists the added files in `/usr/share/pearos/system-libs.list` |
| `SYSTEMLIBS=aside` / `none` | staged only (the old behaviour) / left out |
| boot task `boot/wsbsd_systemlibs` (after `macdeps`) | without the cache disk: loads `darwinator`, `kern.darwinator.dyld=1`, `use_cache=0`, disables the Mach-O binmisc handlers |
| switch back | `wsbsd_systemlibs_enable="NO"` in `/etc/pearos.conf` or `pearos.systemlibs="NO"` at the loader: the ELF launcher is mounted (nullfs, file on file) over `/usr/lib/dyld`, `machrun` stays |
| `boot/wsbsd_macdeps` (cache disk attached) | removes the listed files from its copies of `/usr/lib` and `/System/Library` before mounting them, so the cache path stays as before |
| `boot/macdesktop` | ELF programs start through `/usr/local/libexec/dyld` when `/usr/lib/dyld` is a Mach-O |

Open, to check before merging:

* **`machrun`**: with the binmisc handlers off, a Mach-O application that today runs on GNUstep's Foundation and AppKit through `machrun` goes to the real dyld
  and finds no AppKit.  Measure on a booted image without the cache disk which applications work today; if any do, the handlers cannot simply be switched off.
* `boot/wsbsd_launchd` and `boot/wsbsd_macstack` start the launchd of `d` when `/usr/lib/dyld` exists and `dyld=1`: without the cache several of its jobs need
  frameworks we do not have; check for jobs that restart in a loop.
* Programs that need Apple's cache get no new ability: only libSystem and the libraries of the system root exist without it.  Whether a file of ours in `/usr/lib`
  can coexist with the cache was not tested; the branch avoids the question by hiding the files.
* `nullfs` of a file over a file on FreeBSD 14.5: not tried.  The path is a symlink in today's image; our build replaces it with a regular file.

Test plan: a private VM builds the full root (`libsystem/tools/full.sh`); a UFS disk gets the tree of an existing image (`~/.pear/isotest/dv26.iso`, older than
`launchd` as process 1, so `iso/launchd/install.sh` and `no-rc.sh` are applied to it), the current `darwinator.ko`, and `tools/system-libs.sh`; boot it with and
without `cache6.img` (read-only): login, jobs, shell, the Apple command replay, screenshot.


## Darwin 25.6.0 (paused 2026-12-25)

The owner approved trying `25.6.0` / `25G332`. Only darwinator said `23.6.0` / `23G0` (`SystemVersion.plist`, `kern.osproductversion` and
`WSD_OPSET=26` already match macOS 26.7.2). The change is on darwinator branch `darwin-25.6` (965fb77).

Done: `tests/run.sh` on a private VM, old and new module: 36 ok, 4 skip (no Mac toolchain or dyld at that moment), no FAIL; 609 checks before,
611 after (two new version checks). Baseline with the old module on `dv26.iso` + `cache7.img`: 10 of 12 Mac apps running (Safari is not in the
image, Chess fails to open with -10664), no crash report; Apple command replay 193 of 822 cases fail.

Not done: apps, command replay and desktop with the new module. Run these before the merge. The image's Python has no standard library: copy
`lib/python3.12` into the VM and set `PYTHONHOME`.
