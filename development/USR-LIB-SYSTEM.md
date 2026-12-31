# /usr/lib/system, library by library

The repository `libsystem` builds `/usr/lib/system`, `libSystem.B` and dyld for the system without the Mac's cache.
Compared with macOS 26.7.2 (25G332, x86_64).

## State

* `tools/full.sh DYLDREPO WORK OUT LIBDISPATCH LIBXPC LIBCXX LLVMDIR LIBOBJC` builds dyld, every library, libobjc,
  libc++ and a `libSystem.B` that re-exports all of `/usr/lib/system` (`PEAR_EXTERNAL=1`). 43 libraries, no unresolved
  strong import.
* Exports by name (re-exports and `$ld$` names left out): every library is complete, `libcorecrypto` included (1088 of
  1088, checked by CI). Names are not behaviour; the tests below compare behaviour. `libcorecrypto_trace` and `_noasm` are not
  re-exported by `libSystem.B` and nothing needs them.
* `iso/build.sh` installs the full root's `usr/lib` into `/usr/share/pearos/system-root`, with the libraries outside
  libSystem from `thirdparty/cache-libs` and ICU (`SYSTEMLIBS=none` leaves it out). Nothing loads it by default. No
  image has been built with it.

Export lists: [tools/abi-completeness/usr-lib-system.py](../tools/abi-completeness/usr-lib-system.py) and
`llvm-objdump --exports-trie` against `dyld_info -exports`.

## Testing without the cache

**`kern.darwinator.use_cache` must be 0.** A chroot does not hide the Mac's dyld cache: a program that has mapped it gets
a mix of Apple's libraries and ours. `libsystem` `test/nocache.sh` refuses to run otherwise and checks by `LC_UUID` that
every loaded image is the file of the test root.

With the cache, dyld replaces a cached library by a file only where `ProcessConfig::DyldCache::isOverridablePath()`
allows it, on a customer cache `libdispatch.dylib` (and, with AMFI bit 0x200, the four of [LIBXPC.md](LIBXPC.md)). Ours
of `libsystem_malloc` and the others are therefore used only without the cache. (On darwinator, `DYLD_LIBRARY_PATH` did
replace `libcorecrypto` and 39 other libraries of a mapped cache; not studied.)

`test/expected.sh` records on a Mac what the programs of `test/` print; `test/expected-freebsd.sh` runs the same binaries
in the root. Also `test/run.sh` (92 checks), `test/full-freebsd.sh`, `test/closed.sh` (Mac) and
`test/closed-freebsd.sh`. These comparisons use the lab's Mac VM.

## Where each library comes from

| library | source |
|---|---|
| libsystem_c, _kernel, _malloc, _pthread, _platform, _m, _info, _notify, _blocks, _collections, _asl (Apple's syslog), libcopyfile, libremovefile, libmacho, libkxld, libdyld, libunwind, libcompiler_rt | Apple and LLVM open source; `__chkstk_darwin` in compiler_rt jumps to libsystem_pthread's; some names written by us |
| libsystem_darwin | `Libc/libdarwin` |
| libsystem_coreservices | from the Libc code that was open, rest written |
| libsystem_dnssd | mDNSResponder; the attribute and `...Ex` calls are ours (`src/libdnssd`) |
| libcommonCrypto | ours over OpenSSL 3.5.4 `libcrypto` (static) and Apple's `libcn`; the CCCKG calls are reverse engineered |
| libcorecrypto | ours (`src/corecrypto`), BearSSL and OpenBSD ciphers, OpenSSL for the public key work, pq-crystals for Kyber |
| libsystem_trace, _containermanager, _sandbox, libsandbox, libquarantine, libcache, libkeymgr, _trial, _featureflags, _secinit, _sanitizers, _eligibility, _darwindirectory, _symptoms, _networkextension, libunc | closed at Apple: written from the behaviour and disassembly of macOS 26.7.2 (`src/closed`) |
| libxpc, libdispatch, libsystem_configuration | [LIBXPC.md](LIBXPC.md), [LIBDISPATCH.md](LIBDISPATCH.md), [CONFIGD.md](CONFIGD.md) |

## Compared with macOS 26.7.2

Same lines (program built on macOS, run on both): corecrypto (all test programs, including `cche_*`), commonCrypto
(2938 lines), CCCKG in all four pairings of Apple's and our parties, asl, trace, secinit, sanitizers, keymgr, trial,
cache, coreservices, quarantine, sandbox, darwin, macho, blocks, unc, compiler_rt, kxld, symptoms, eligibility and
darwindirectory (the last two with the Mac's answer files and record store copied into the root), libdispatch, pthread,
platform, libc, removefile, unwind, the XPC object API and notifications (under `d`'s launchd with `notifyd`, with the
Mac's time zones and locale). The dnssd calls send the same request bytes as Apple's.

libm: 96.8 % of 21,904 results bit for bit, all within 2 ulp except `tgamma`, `lgamma` and simd predicates (Apple's
shipped code differs from the open source).

## Known differences and limits

* **libcorecrypto:** PBKDF2 over MD2 and HMAC-MD2 differ (Apple's is not RFC 2104 over its MD2); RSA key pairs come from
  OpenSSL's generator, not the caller's; `cche_ciphertext_apply_galois` with a multi-element key uses the key of the
  element asked for, where Apple's uses the first; `fipspost_post` runs our own known answers (not FIPS validated).
  Behaviour kept from Apple: AES-CTR counts in the last 64 bits; CTS of one block passes it through the cipher twice;
  `ccn_write_uint` keeps the top bytes of a short buffer; DER integers with a redundant leading zero are refused;
  "Kyber" is the FIPS 203 draft; ECIES puts the ephemeral key first; EC generation draws several times from the caller's
  generator.
* **libcache** evicts the least recently used key; Apple's policy is adaptive.
* **libsystem_sandbox** and `libsandbox.1.dylib` (36 of 36): the kernel keeps state only and **no profile is evaluated**;
  every operation is allowed. Our libsandbox finds syntax, version and file errors, not unknown operations or missing
  parameters. `sandbox_check_by_uniqueid`, mach extensions and `rootless_*` differ. See
  [SEATBELT-PLAN.md](SEATBELT-PLAN.md).
* **Quarantine** (darwinator `src/macpolicy.c`): the attribute, per process quarantine and marks on created files work
  as on macOS (453 test lines); it refuses a file the caller neither owns nor can read, and does not keep the path
  exclusion pattern.
* **libsystem_networkextension** (188 of 188): no `nehelper` or `nesessionmanager`, so sessions have no status.
* **libsystem_containermanager:** `container_paths_copy_uid_home_relative` answers NULL and
  `container_paths_create_uid_home_relative` of types 2 and 3 stops the process, as on 26.7.2. It logs less than
  Apple's. It must not replace the cache's copy where Apple's containermanagerd runs.
* **libsystem_eligibility:** pearOS has no eligibilityd; the calls that change answer 54.
* **libsystem_darwindirectory:** stops the process without a record store, as Apple's; pearOS has nothing that writes
  one. **libsystem_symptoms:** pearOS has no usymptomsd.
* **libsystem_dnssd:** the tracker TLV of Apple's client is not sent.
* **libdyld:** another process's info and snapshot calls list fewer images than on the Mac.
* From missing services or the machine: featureflags answers the caller's default (no feature table), dirhelper only
  answers under launchd, no mDNSResponder in the bare root, UFS sizes and times.
* darwinator gaps: signing identifier of process 1 and `CS_OPS_CDHASH` of an ad-hoc program;
  `ATTR_DIR_LINKCOUNT` is `st_nlink` (APFS: 1).

## Facts about the formats

* **containermanager** speaks XPC dictionaries with `Command` (2 replace, 3 delete, 4 reclaim, 5/6 set/get info value,
  8 recreate, 9 regenerate UUID, 10-12 delete, 18-20 code signing info, 21 data protection, 23 disk usage, 24/30
  migration, 26 shared content, 28/29 user managed assets, 32 personas, 33/34 flush caches, 35 sandbox extension, 36
  bundle lookup, 37 repair, 38 app group, 39 query, 44 from path, 46 background tasks, 47-49 references, 50 authorize, 51
  info). Errors: `ReplyErrorExtended`. A query reply has `ReplyContainerSet` (a `CSet` with an `SROM` string table),
  tokens, infos, flags, generation. References are `CmCo:1:class:uid:uuid:T:base64(identifier):base64(path
  component):base64(persona)`. See [SECINITD.md](SECINITD.md).
* **eligibility:** answers are read from `/private/var/db/os_eligibility/eligibility.plist`,
  `/private/var/db/eligibilityd/eligibility.plist` and `eligibility_allowlists.plist`; changes go to
  `com.apple.eligibilityd` (message types 1-11). An unreadable file is not an error (answer 1).
* **darwindirectory:** `recordStore.data` in `/private/var/db/DarwinDirectory/local`, else
  `/System/Library/DarwinDirectory/system`; an XPC serialisation with `ddrsKeyBootUUID`, user and group record lists and
  ID, name and UUID maps; reload on `com.apple.darwindirectory.local`.
* **symptoms:** XPC `{payload: data}` of nested records with 4 byte headers (`symptoms/symptoms.h`).
* **networkextension:** nehelper is the Mach service `com.apple.nehelper` (`delegate-class-id`, 12 = trackers); sessions
  go to `com.apple.nesessionmanager`; `/private/var/db/com.apple.networkextension.tracker-info` is a saved trie searched
  from the end of the name; a socket to a tracker gets option `0x1125`.

To decompile a library extracted from the x86_64 cache, resolve each `__stubs` slot on the Mac (`dlopen`, read the
pointer, `dladdr`), rename the stubs before analysis and switch off Ghidra's "Non-Returning Functions" analysers.

## Apple's commands on our root

`cmds` replayed on FreeBSD 14.5 (`use_cache=0`, full root, `cache-libs`, ICU, CoreFoundation, the `SecTask` part of
Security, OpenDirectory, `launchd`, `notifyd`, `opendirectoryd`, `sysmond`, group `everyone`, `/Library/Developer`)
against 869 cases recorded on macOS 26.7.2: 79 differ, none in one of our libraries or commands. On a bare root without
the daemons, 90.

| cases | cause |
|---|---|
| `ls`, `du`, `stat`, `mtree`, `pax`, `tar`, `cpio`, `find`, `df`, `cp -c` | UFS: sizes, link and block counts, times, directory order, no clones, no APFS data volume |
| `id`, `logname`, `hostname`, `ipcs` | other user, host and clock |
| `shar`, `su`, `what`, `whereis` | the test root: FreeBSD's `/bin/sh`, no PAM stacks, FreeBSD files |

## On a booted system (2026-12-31)

FreeBSD 14.5 with our full root installed at `/usr/lib` (not a chroot), `kern.darwinator.dyld=1 use_cache=0` from
`sysctl.conf` at boot. Every image of the test programs is the file in `/usr/lib` (LC_UUID); no file of Apple's is
loaded except Apple's commands built by `cmds` and the test programs built on the Mac.

* `test/expected-freebsd.sh /` with `launchd`, `notifyd`, `opendirectoryd`, `sysmond`, run as a user (uid 501): the
  darwin, macho, blocks, asl, commoncrypto, malloc, dnssd_spi and most trace programs print the Mac's lines. As root,
  `dnssd_spi_test` differs in the delegate connection, as `SO_DELEGATED_UUID` is allowed to root.
* Command replay: 79 of 869 differ, no case that did not differ before; the `uname` cases pass.
* Found and fixed: `libSystem` gave Libc no `_dirhelper`, so `confstr(_CS_DARWIN_USER_DIR` / `_CACHE_DIR)` returned 0.

Still different: `libm` (above); `macho_for_each_runnable_arch_name` leaves out `x86_64h` (dyld decides by which
shared cache file exists); and what comes from the machine (accounts, home folders, time zone and locale files, UFS,
no mDNSResponder).

### The desktop cannot run this way

macOS keeps its frameworks only inside the dyld cache. The cache disk made by `macdeps` has two other Mach-O files under
`/System` and `/usr` (`AudioComponentRegistrar`, `libobjc-trampolines.dylib`) and no framework binary. With
`use_cache=0` there is no AppKit, CoreFoundation or SkyLight of Apple's to load, and a mapped cache brings Apple's
`/usr/lib` with it (dyld lets a file replace only the few libraries named above). Images extracted from the cache have
not been tried. So the desktop on our `/usr/lib` needs the frameworks it uses to be ours
([CACHE-LIBRARIES.md](CACHE-LIBRARIES.md)).

## Paused work (branches, not merged)

* **The system libraries by default** (`iso` `feat/system-libs-default`, not tested): copies the system root to
  `/usr/lib` and uses it without a cache disk; with a cache disk the added files are hidden again. To check before
  merging: whether Mach-O applications that run through `machrun` still work without the binmisc handlers, jobs that
  restart in a loop without Apple's frameworks, and `nullfs` of a file over a file.
