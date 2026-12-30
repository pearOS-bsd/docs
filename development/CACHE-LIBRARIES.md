# Libraries a cache of our own would need

A dyld shared cache is built from the individual dylibs of the system (dyld's `cache_builder` takes them as input).
pearOS runs Apple's cache from the user's Mac. A cache of our own needs every image the programs use to be built by us
(`clang -target x86_64h-apple-macos` with `ld64.lld`, or Xcode) from source that may be redistributed.
"Open" means published at github.com/apple-oss-distributions.

| # | library / group | source | state |
|---|---|---|---|
| 1 | libsystem_kernel and the rest of `/usr/lib/system`, `libSystem.B` | open (xnu, Libc, ...) | built by `libsystem`, installed aside in the image, not used by default ([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md)) |
| 2 | libdispatch | open | built and used by default ([LIBDISPATCH.md](LIBDISPATCH.md)) |
| 3 | libobjc | open | built and used by default ([LIBOBJC.md](LIBOBJC.md)) |
| 4 | libc++, libc++abi, libunwind, compiler-rt | open (LLVM) | built and used by default ([LIBCXX.md](LIBCXX.md)) |
| 5 | libxpc | headers open, implementation closed | our own ([LIBXPC.md](LIBXPC.md)) |
| 6 | CoreFoundation | open (older) | built, installed aside, not used ([COREFOUNDATION.md](COREFOUNDATION.md)) |
| 7 | Foundation, CoreGraphics, CoreText, ImageIO, ColorSync | closed | partial or none |
| 8 | QuartzCore, SkyLight, AppKit, CoreUI, UIFoundation | closed | being written by us |
| 9 | IconServices, CoreServices, LaunchServices | closed | partial; our own daemons for some |
| 10 | Security | partly open | our framework built aside; our trustd, secd, securityd used ([SECURITY-FRAMEWORK.md](SECURITY-FRAMEWORK.md)) |
| 11 | SystemConfiguration, DiskArbitration, IOKit | partly open | Apple's `configd` ([CONFIGD.md](CONFIGD.md)) and our SystemConfiguration.framework ([SYSTEMCONFIGURATION.md](SYSTEMCONFIGURATION.md)) built; DiskArbitration and IOKit frameworks from the cache |
| 12 | CFNetwork, Network | closed | from the cache |
| 13 | HIToolbox, HIServices, private frameworks | closed | from the cache; our HIToolbox has the Text Input Sources (keyboard layouts), Carbon events, CGEvent conversion, secure input, TSM documents, menus as data with key equivalents, 143 of 501 imported symbols, work paused 2026-12-30, not used by the image (`HIToolbox` repo, `docs/SYMBOLS.md`) |
| 14 | Swift runtime | open (swift), some overlays unpublished | built, default in the image scripts (below) |
| 15 | libicucore, libxml2, zlib, sqlite3, libcurl and others | open | built ([CACHE-LIBS-OPEN.md](CACHE-LIBS-OPEN.md), ICU below) |
| 16 | WebKit, JavaScriptCore | open | not built ([WEBKIT.md](WEBKIT.md)) |

UIFoundation, the text system, is the largest missing piece for an AppKit that does not use the cache.

## libicucore (`thirdparty/icu`)

* macOS 26.7.2 ships ICU 78.1 (data `icudt78l`). The matching source is apple-oss-distributions/ICU tag
  `ICU-76142.5.1.200` (the tag says 76, the tree is 78.1).
* Built from that tree with the flags of Apple's makefile and tz 2026f: 8996 of 8996 exports.
* On a macOS 26 runner and on pearOS with our data file, the same 8385 result lines as Apple's library. On the Mac VM,
  Finder, Dock, Spotlight, TextEdit, System Settings, Calendar and Calculator ran on it (`thirdparty/icu/README.md`).
  Sandboxed programs need the data at `/usr/share/icu`.
* It builds only on a Mac or a macOS runner.
* The image installs our data file ([CACHE-FREE.md](CACHE-FREE.md)). The dylib itself is not in the image.

## Swift runtime (`swift-runtime`)

* 20 libraries (with RemoteMirror), x86_64, with Apple's install names: Core, SwiftOnoneSupport, Concurrency, StringProcessing,
  RegexParser, RegexBuilder, Synchronization, Observation, `_Builtin_float` (Swift 6.3.3); Dispatch
  (libdispatch-1542.100.32) and ObjectiveC (objc4-951.7) from Apple's open source; CoreFoundation, Darwin and
  `_DarwinFoundation1-3` (Swift 5.3 sources with our additions); os, XPC, UniformTypeIdentifiers (no published source,
  our code).
* The imports of 17 desktop programs and 5 applications are all present.
* Export names against macOS 26.7.2: all of Apple's in Concurrency, StringProcessing, Regex*, OnoneSupport,
  Synchronization, Observation, `_Builtin_float`, XPC, Dispatch, ObjectiveC, Darwin, DarwinFoundation1,
  CoreFoundation; Core 98.7 %; os and UniformTypeIdentifiers all.
* Under darwinator without Apple's files (`use_cache=0`, root with our CoreFoundation and ICU) six Mac-built programs
  print the same as on macOS. With Apple's cache (`tests/cache.sh`, `tests/freebsd.sh ... CACHE`) the test programs,
  `plutil`, `dddiagnose` and an XPC client/server in all four pairs print the same as with Apple's libraries. Apple's
  Calculator looks the same with either runtime.
* XPC codable objects (`XPCEndpoint`) travel as an index into `_CodableOutOfLine4CodableObject`; the userInfo key
  `_XPCCodable` names that array while coding.
* XPC `Codable` wire format (`overlays/xpc/Coder.swift`): message `{_CodableBody, _CodableOutOfLine,
  _CodableOutOfLine4CodableObject, _CodableCoderVersion 1, _CodableIsSync}`; the body is objects separated by 0x15,
  references count from the object after the root.
* `libswiftCore` links CoreFoundation normally (Apple delay-loads it): a delay-initialised CoreFoundation does not set
  up the Block classes on our stack, and without CoreFoundation `objc_retain` of a Block crashes.
* In the amd64 image (`iso/tools/swift-runtime.sh`, `SWIFT=own`, default): files in `/usr/lib/swift`, that folder in
  `DYLD_LIBRARY_PATH` (without a `DYLD_` path variable dyld keeps a customer cache's copy). `wsbsd_swift="mac"` switches
  back. A library that lacks a name the cache images import is kept aside (`tools/incomplete.sh`). The arm64 image skips
  the archive (`SWIFT=mac`), since the runtime archive contains only x86_64 libraries.
* Not done: no ISO built with it; arm64 not built. Our `UniformTypeIdentifiers.framework` (SDK `build-uttype.sh`) has
  not been run on FreeBSD. `os_workgroup_max_parallel_threads` returns 0 because darwinator does not implement
  `bsdthread_ctl QOS_MAX_PARALLELISM`.
* Boot verified on a private VM (not from an ISO): `own` = every
  Mach process maps our files (`procstat -v`), `mac` = none does; desktop and Swift apps run in both.
  `libswiftRemoteMirror` is not in `swift-installed.txt` (the shared cache has none, so `mac` keeps ours).
  `swift-inspect` of the Mac with our `libswiftRemoteMirror`, FreeBSD with Apple's cache (2026-12-30, by hand, private VM):
  the six `dump-*` exit 0; `dump-concurrency` prints the Mac's lines (addresses aside). What it needed, in darwinator
  (a2f8746): `task_info(TASK_FLAGS_INFO)` (without it CoreSymbolication gives no symbolicator), `mach_vm_region_recurse`,
  `mach_vm_remap` from another task, `task_suspend2`/`resume2` (the token is a send-once right; threads are not stopped),
  freeing a port set by its own right, `fsgetpath` of an open file (dyld writes the shared cache's path with it). In
  `swift-runtime`: RemoteMirror built with libdispatch's lock header, or running state and async backtraces are lost.

### Apple's Clock (signal 10)

Not a Swift runtime problem (same with either). Apple's `Clock.app` copied from macOS 26.7.2 (our own Clock is fine):

1. Sandboxed app: without the `com.apple.secinitd` job it aborts in `libsystem_secinit` ("Failed to look up
   com.apple.secinitd"). The image build installs the job.
2. With secinitd: `-[UINSApplicationDelegate _sendActionsForGroupToAppropriateScenes:]` (UIKitMacHelper) raises
   `NSInternalInconsistencyException` "_mainSceneIdentifier should have been set by now!".  The FrontBoard scene request
   completes, but `didCreateUIScene:transitionContext:` and `updateMainSceneIdentifier:` are never called: the UIScene
   is not delivered. **This is the open bug.**
3. The signal is secondary: the exception unwinds into `_dispatch_client_callout`, whose personality value in the shared
   cache is `0x20019008070c10` (not an address; macOS has the same value and also crashes on a throw through it).
   `_Unwind_RaiseException + 240` calls it: SIGBUS (10) on darwinator, SIGSEGV (11) on macOS for the same test program.
   darwinator should report SIGSEGV for a general protection fault.
4. Some runs die earlier with signal 11 (`objc_autorelease`, address `0x20`; or a jump to `0xffffffff00601401`): not
   analysed.
