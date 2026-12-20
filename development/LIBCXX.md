# libc++, libc++abi, libunwind: ours in place of Apple's

Date: 2026-12-20.  Repository: `libcxx` (branch `fix/exports-typed-new`).  Question: can our C++ runtime (LLVM 21, built on FreeBSD as Mach-O x86_64, no Apple file) replace the one in the Mac's dyld cache?  Short answer: **for everything that was run, yes**; what was not run is listed at the end.

## 1. Export names against macOS 26.7 (names only)

Method: the dyld cache of the dev cache disk (`cache6.img`, macOS 26.7, x86_64h) read with `ipsw dyld macho --symbols` (symbol table of `/usr/lib/libc++.1.dylib`, `/usr/lib/libc++abi.dylib`, `/usr/lib/system/libunwind.dylib`; defined, external, not private); ours with `llvm-nm -gU`.  Apple's files and the full name lists stay in `~/.pear/cxx/` (not in any repository).

| library | Apple exports | ours before | missing before | ours after | missing after |
|---|---|---|---|---|---|
| libc++.1 | 1,965 | 2,001 | 1 | 2,002 | 0 |
| libc++abi | 388 | 378 | 16 | 394 | 0 |
| libunwind | 43 | 42 | 1 | 43 | 0 |

The 18 names that were missing, by namespace:

* global operators (16): the typed `operator new / new[] / delete / delete[]` of macOS 26 (`-ftyped-memory-operations`): `(size, std::__type_descriptor_t, nothrow_t)`, `(size, td, align_val_t)`, `(size, td, align_val_t, nothrow_t)`, `delete(p, td, size)`, `(p, td, size, align)`, `(p, td, nothrow)`, `(p, td, align)`, `(p, td, align, nothrow)`.  LLVM's `vendor/apple/shims.cpp` has the descriptor in the **last** position, which no Apple client binds to: the argument order of Apple's is descriptor second.  `compat/typed-new.cpp` has Apple's order (forwards to the untyped operators).
* `std::__1`: `__internal_log_hardening_failure(char const*)` (`compat/hardening.cpp`; behaviour read from the disassembly: each caller reported once, at most 16 callers; ours writes to stderr, Apple's uses `os_log`).
* libunwind: `unw_resume_with_frames_walked` (`compat/unw-resume.cpp`; the disassembly is the same virtual call as `unw_resume`).

Extra names that ours has (23, all libc++/libc++abi): the 6 typed shims of LLVM with the descriptor last, `___muloti4` (compiler-rt), 8 `to_chars` helpers and 4 tables of the ryu code, `std::__1::DoIOSInit` (4).  Apple has these as hidden symbols.  Harmless.

Layout differences (found on the way): Apple's `libc++.1` and `libc++abi` re-export nothing (`NoReexportedDylibs`); libunwind comes through `libSystem.B`, the SDK's `.tbd` files carry the link-time re-exports.  Ours: `libc++.1` re-exports `libc++abi`, which re-exports `libunwind`.  An Apple client binds `__cxa_*` to libc++abi, `_Unwind_*` to libSystem and `std::` names to libc++.1, all of which resolve with ours; a program linked against ours with two-level names binds `_Unwind_Resume` to libc++abi and then does not run against Apple's (`Symbol not found: __Unwind_Resume`, seen while testing).  The first one only matters for programs we build ourselves.  Not changed (the fix belongs in `libsystem`: re-export libunwind there).

## 2. How a single process gets our libc++ on pearOS

`DYLD_LIBRARY_PATH=dir` with `libc++.1.dylib`, `libc++abi.dylib` **and `libunwind.dylib` (flat, leaf names)** in `dir`; `DYLD_PRINT_LIBRARIES=1` shows the three paths.  One obstacle (not libc++): with any `DYLD_*` path variable dyld does not use the prebuilt loaders and looks at the disk first.  On the ISO, `/System/Library/Frameworks/*/Foundation` and about 60 more files are **ELF stand-ins** of the GNUstep desktop at the paths of the cached Mach-O frameworks, so dyld fails with `Library not loaded: .../Foundation (slice is not valid mach-o file)`.  The test moves the 63 ELF files away for the test (`~/.pear/cxx/hide-elf.sh`, restored at the end; the ISO is read-only, the move is in memory).  Launchd-started programs (Dock): the executable is replaced by a two-line script that sets the variable (`~/.pear/cxx/wrap.sh`).  Same limit as in LIBXPC.md: the in-place test needs this, it is not a feature of the product.

## 3. Behaviour tests (`libcxx/test`)

`test/cxxtest.cpp` (built on FreeBSD with `test/build-test.sh`, flat namespace so one binary binds in both worlds; run by `test/run.sh`): groups containers (string, wstring, vector, map, unordered_map, shared_ptr, variant, pmr), streams (cout, cerr, wcout, fstream, iomanip), locales (classic, custom facets, codecvt, collate, `put_time`), filesystem (create, copy_file, rename, recursive iterator, symlink, canonical, space, permissions, errors), threads (mutex, condition_variable, async, promise, call_once, thread_local, atomic wait/notify, shared_mutex), chrono, regex, misc (format, to_chars, random, aligned new, mt19937), exceptions (200 frames, destructors during unwind, exception_ptr, nested, bad_cast, dynamic_cast, `__cxa_demangle`, terminate handler).

Result on the VM (dv26.iso + cache6.img, pearOS GPU VM): **97 checks; identical output with Apple's libc++ and with ours in every group** (byte for byte, `diff`).  Two things are the same on both and are not libc++: `steady_clock` after `sleep_for(20 ms)` measures less than 19 ms (pearOS `mach_absolute_time` / `nanosleep`), and named locales (`en_US.UTF-8`, `locale("")`) throw `collate_byname failed to construct` (no locale files in the image).  Not available in the build of the test: `std::chrono::tzdb` (LLVM 21 headers without it).

## 4. Apple's programs with our libc++ / libc++abi / libunwind (one process at a time)

Each: started as `alex` in the GUI session with the three dylibs from `/tmp/cxx/usr/lib`, 25 s, `DYLD_PRINT_LIBRARIES` shows our three paths, process alive, screenshot (evidence in `~/.pear/cxx/shots/`, logs `res-*.txt`).  No crash file, no `Symbol not found`, no `Library not loaded` in any log.

| program | result |
|---|---|
| Calculator, TextEdit, Notes, Calendar, Contacts, Clock, Dictionary, Font Book, Stocks, Weather, Photos, Maps, Music, Reminders, Stickies, Tips, QuickTime Player, Mail, Messages, News, Books, TV, Podcasts, Home, Shortcuts, Automator, Image Capture | runs (alive after 25 s); Calculator, TextEdit screenshots show the window drawn correctly |
| System Settings | runs, window and sidebar drawn |
| Pafari (WebKit) | runs, start page drawn; the XPC services (GPU, Networking, WebContent) start; a page with JavaScript was **not** verified (`file:` is refused by the sandbox, a `data:` URL on the command line opens no window on Apple's libc++ either) |
| Finder (restarted) | runs, desktop and icons drawn |
| Dock (started by our launchd through the wrapper) | runs, drawn, services checked in |
| SystemUIServer of `/System/...` | is an ELF GNUstep program here, not testable; the Pear one is not Apple's |

Preview, Chess, Siri, Siri AI, Mission Control, Image Playground, Time Machine have no executable in the image's app folders (empty `Contents/MacOS`), no `/usr/bin` Mach-O tool exists on the image (the C++ command-line tools of the Mac are not copied by macdeps).

## 5. Not verified

* Class layouts / vtables of every libc++ class against Apple's (only through the programs above and the test; a layout difference would show as a crash in the test or the apps, none seen).  Apple's libc++ is built with its own `__config_site` (hardening, ABI flags); our headers were used for the test programs, Apple's apps use Apple's headers: that case is what section 4 covers.
* Long runs (hours), memory growth, heavy exception use inside WebKit/JavaScriptCore, SwiftUI-heavy flows beyond the first window, anything that needs `os_log`, `copyfile(3)` (our `copy_file` uses the stream fallback), locale data, `chrono::tzdb`.
* Processes started by the real `launchd` of Apple (there is none): daemons (`usernoted`, WindowServer clients started before the test) kept Apple's libc++.
* Build on the FreeBSD VM was done from `/root/nm2` work directories (LLVM 21 checkout, header tree, libSystem stub): the `libcxx` CI is only the hygiene workflow; there is no CI that builds the dylibs yet.
