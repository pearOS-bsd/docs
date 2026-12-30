# The 18 points: running without the Mac cache disk

The list of what has to be ours before pearOS needs no file from a Mac. Audited on 2026-12-29 (SwiftUI and HIToolbox rows updated on 2026-12-31) from the repositories,
their CI on `main`, these docs and the recorded state. Per library detail: [NO-MAC-INVENTORY.md](NO-MAC-INVENTORY.md),
[CACHE-FREE.md](CACHE-FREE.md), [CACHE-LIBRARIES.md](CACHE-LIBRARIES.md).

"Done" means ours is the default in the image scripts and was checked against the Mac. No ISO holds all of it yet.
Effort is one agent's working time, an estimate.

## Ranked, easiest to hardest

| rank | point | state | missing (counted) | effort |
|---|---|---|---|---|
| 1 | 5 cfprefsd | done | 0 | 0 |
| 2 | 8 libxpc | done, default | 0 of 800 names; 1 unexplained shutdown stall in about 25 boots | 0 |
| 3 | 2 certificates, Valid database | done | 0 | 0 |
| 4 | 1 ICU, feature flags, time zones, language id | done; ours booted on pearOS: the same language as Apple's model and as the Mac for 10 of 10 texts | 0 | 0 |
| 5 | 6 Swift runtime | done 2026-12-30: default in the image scripts; all 14899 names of the core library; the six `swift-inspect dump-*` work on pearOS as on the Mac | 0 names; `task_suspend` does not stop the threads of an inspected program; arm64 not built; not tried in a built image | 0 |
| 6 | 4 coreservicesd | done 2026-12-29: all routines, the three cacheable factories and the directory tree; compared with Apple's on the Mac, Finder run on pearOS | the image needs a build with it; components of `~/Library/Components` and the AppleScript/JavaScript component files (macdeps) added 2026-12-29 | 0 |
| 7 | 3 fonts | done 2026-12-29: ours, default, with CJK, emoji and symbols; fallback equal to the Mac in 107 of 107 strings | a few symbols still draw as boxes; not tried in a built image | hours |
| 8 | 18 Metal | compute and render work in a VM; on by default (from 3.5 GB of memory), the system's programs included, with a nil device when there is no usable Vulkan | full e2e not run; hardware drivers not checked | days |
| 9 | 12 CoreServices, LaunchServices | daemons `lsd`, `launchservicesd` | CoreServices: the FSEvents sub-framework (22 exports of 5137 for the umbrella) and AE nearly whole (descriptors, Apple Events, handlers, delivery between processes with macOS's Mach message and appleeventsd, object specifiers and resolution, AEBuild, streams; 3629 result lines and flattened events/messages equal to Apple's on the Mac, sender and receiver checked with Apple's; on pearOS ours-to-ours, twice in one boot, with the darwinator.ko of current main; event security handlers gate other processes' events as macOS does and aeInstallRunLoopDispatcher serves them from the run loop; no TCC check of senders, not in the image; Metadata 2026-12-30: MDItem and MDQuery (live queries included) as a client of our mds, 405 of the 570 names found imported and all exported constants, equal to Apple's client on the Mac and against our mds on a pearOS VM, not in the image, see [MDS.md](MDS.md); SharedFileList with its daemon `sharedfilelistd` of d: recent items, sidebar lists, servers, login items through BackgroundTaskManagement, equal to Apple on the Mac in every pair and on a pearOS VM, not in the image, see [SHAREDFILELIST.md](SHAREDFILELIST.md)); CarbonCore, DictionaryServices, OSServices, SearchKit missing (imports per sub-framework in the CoreServices README); LaunchServices framework started (UTType C API and kUT constants, equal to Apple's; not in the image; no LS functions or classes) | weeks |
| 10 | 9 Security.framework | default for the desktop in iso main (not yet in a built image), switch `wsbsd_security="mac"` | 0 bound names missing (some answer "not available"); 4504 of 4594 exports; Authorization and data protection keychain proven in place on a pearOS VM; image build, coreauthd ACL items, iCloud untested | weeks |
| 11 | 7 Core Foundation | built aside; a booted desktop runs on it in a VM; switch `wsbsd_corefoundation`, default `own` | 133 stubs; about 1300 of 2569 Apple methods by name; not tried in a built image | days for the default, weeks for the rest |
| 12 | 10 SystemConfiguration, CFNetwork | `configd` and SystemConfiguration.framework (all 1125 exports, [SYSTEMCONFIGURATION.md](SYSTEMCONFIGURATION.md)) built from Apple's source; framework default in iso main (not yet in a built image) | CFNetwork: step 1 of 4 done, steps 2 and 3 started (streams, CFHost, CFNetService, HTTP message, proxies, URL requests and responses, cookies, cache, NSURLSession over HTTP/1.1; 468 of 953 names, not the default); HTTP/2, authentication, NSURLConnection, NSURLProtocol, the private interface; a built image with the darwinator kernel event fix | months for CFNetwork |
| 13 | 11 ImageIO, CoreAudio client | `coreaudiod` works; our CoreAudio client framework 2026-12-29 ([CoreAudio docs/CLIENT.md](https://github.com/pearOS-bsd/CoreAudio/blob/main/docs/CLIENT.md)): same answers as Apple's on the Mac (playback loop included) and over our `coreaudiod` on pearOS, where AVAudioPlayer, `afplay` and a system sound play through it; not the default in the image. ImageIO 2026-12-29 ([IMAGEIO.md](IMAGEIO.md)): PNG, JPEG, TIFF, GIF, BMP, icns, HEIC, WebP, ICO, metadata, `sips` works; not in the image | ImageIO: PDF, RAW, PSD, JPEG 2000, textures, HEIC writing, 48 imported private functions; CoreAudio: run-loop listeners, process taps, clocked/reading calls, a booted-image test, then the image default | weeks to months |
| 14 | 15 WebKit | analysed, not built | the whole build; depends on points 7, 10, 11, 13, 14 | months |
| 15 | 17 SwiftUI | ours is the only SwiftUI for programs, with no fallback to Apple's; the desktop, TextEdit, QuickTime Player and Preview run on it in a VM; frameworks in Apple's shared cache still use Apple's SwiftUICore | 3085 of 3598 imported names; names are not proof of behaviour; with ours as SwiftUICore, AppKit's SwiftUI buttons stop TextEdit, System Settings and App Store; Mac Catalyst applications do not run (no UIKit build) | weeks |
| 16 | 14 CoreText, CoreGraphics | both partly ours, neither in the image | 494 of 727 public CoreGraphics functions (190 of the 727 are SkyLight re-exports); PDF, patterns, ICC spaces, text in; CoreText ([CORETEXT.md](CORETEXT.md)): 368 of the 486 symbols programs import (font, descriptor, line, run, typesetter, framesetter), frames equal to Apple's, colour emoji and Apple's glyph rasteriser, no kashida, no fontd | months |
| 17 | 13 Foundation | exported functions and constants; classes from darling-foundation and the Swift 5.3 overlay on our CoreFoundation ([FOUNDATION.md](FOUNDATION.md)): 378 of 384 test lines equal to Apple's on the Mac, with `AttributedString` and `Predicate`, 34 of 41 system tool cases, `lsd` answers our NSXPCConnection; not in the image | the rest of the newer Swift API (no application shows a window yet), more of NSXPCConnection, 419 of 4490 imported methods, absent private classes | months |
| 18 | 16 HIToolbox, text system, AppKit | keyboard layouts, first text classes, part of AppKit; HIToolbox partly ours (input sources, Carbon events, menu data, secure input; CI green), the image still uses Apple's | HIToolbox: 143 of 501 imported symbols; most of UIFoundation and AppKit (29 % of the methods four Apple apps use, [APPKIT-SOURCES.md](APPKIT-SOURCES.md)); Auto Layout, find bar, rulers and PDF printing work; text alignment is not drawn, print panel untested | years |

libSystem is not one of the 18 points: it is built and installed aside, not the default
([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md)).

## Red workflows on `main`

`IOKit` `iohid-event` (outside the list): 48 of 19236 lines differ from Apple's on the arm64 runner; it has not
passed yet. The workflows of the points above were green on 2026-12-29 (the weekly `swift suite` of `swift-runtime`
is reported in its own run). Several earlier failures were macOS runners that GitHub never assigned; a rerun is enough.
