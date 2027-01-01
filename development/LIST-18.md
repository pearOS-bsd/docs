# The 18 points: running without the Mac cache disk

The list of what has to be ours before pearOS needs no file from a Mac. Audited on 2026-12-29 (SwiftUI and HIToolbox rows updated on 2026-12-31) from the repositories,
their CI on `main`, these docs and the recorded state. Per library detail: [NO-MAC-INVENTORY.md](NO-MAC-INVENTORY.md),
[CACHE-FREE.md](CACHE-FREE.md), [CACHE-LIBRARIES.md](CACHE-LIBRARIES.md).

"Done" means ours is the default in the image scripts and was checked against the Mac. No ISO holds all of it yet.
Effort is one agent's working time, an estimate.

## Left, easiest to hardest

Finished and removed from the table: points 1 (ICU, feature flags, time zones, language id), 2 (certificates), 3 (fonts), 4 (coreservicesd),
5 (cfprefsd), 6 (Swift runtime), 8 (libxpc). Updated 2027-01-01.

| rank | point | state | missing (counted) | effort |
|---|---|---|---|---|
| 8 | 18 Metal | compute and render work in a VM; on by default (from 3.5 GB of memory), the system's programs included, with a nil device when there is no usable Vulkan | full e2e not run; hardware drivers not checked | days |
| 9 | 12 CoreServices, LaunchServices | daemons `lsd`, `launchservicesd` | CoreServices: the FSEvents sub-framework (22 exports of 5137 for the umbrella) and AE nearly whole (descriptors, Apple Events, handlers, delivery between processes with macOS's Mach message and appleeventsd, object specifiers and resolution, AEBuild, streams; 3629 result lines and flattened events/messages equal to Apple's on the Mac, sender and receiver checked with Apple's; on pearOS ours-to-ours, twice in one boot, with the darwinator.ko of current main; event security handlers gate other processes' events as macOS does and aeInstallRunLoopDispatcher serves them from the run loop; no TCC check of senders, not in the image; Metadata 2026-12-30: MDItem and MDQuery (live queries included) as a client of our mds, 405 of the 570 names found imported and all exported constants, equal to Apple's client on the Mac and against our mds on a pearOS VM, not in the image, see [MDS.md](MDS.md); SharedFileList with its daemon `sharedfilelistd` of d: recent items, sidebar lists, servers, login items through BackgroundTaskManagement, equal to Apple on the Mac in every pair and on a pearOS VM, not in the image, see [SHAREDFILELIST.md](SHAREDFILELIST.md)); CarbonCore, DictionaryServices, OSServices, SearchKit missing (imports per sub-framework in the CoreServices README); LaunchServices framework started (UTType C API and kUT constants, equal to Apple's; not in the image; no LS functions or classes) | weeks |
| 10 | 9 Security.framework | default for the desktop in iso main (not yet in a built image), switch `wsbsd_security="mac"`; 2027-01-01: the libraries it needed from Apple are ours (libcoretls, CoreTrust, libcrypto.46, IOKit, Network), HTTPS works on a lab root without the cache | image build of the cache-free set, coreauthd ACL items, iCloud untested | weeks |
| 11 | 7 Core Foundation | built aside; the desktop, Finder, TextEdit and Preview run on it on a pearOS VM; 4649 of 4740 test lines equal to the Mac (2027-01-01); switch `wsbsd_corefoundation`, default `own` | about 128 stubs, Apple methods by name, a few encodings; `iconservicesagent` crash seen with it; not tried in a built image | days for the default, weeks for the rest |
| 12 | 10 SystemConfiguration, CFNetwork | `configd` and SystemConfiguration.framework (all 1125 exports) built from Apple's source; CFNetwork 649 of 953 names, WebSocket and HSTS, default in iso main (`wsbsd_cfnetwork="mac"` for Apple's); desktop and 11 applications start with it on a pearOS VM | 97 names other images import, HTTP server, CFURLProtocol C API, background sessions, stream tasks; the image build block has not run on a builder | months for CFNetwork |
| 13 | 11 ImageIO, CoreAudio client | `coreaudiod` works; our CoreAudio client framework 2026-12-29 ([CoreAudio docs/CLIENT.md](https://github.com/pearOS-bsd/CoreAudio/blob/main/docs/CLIENT.md)): same answers as Apple's on the Mac (playback loop included) and over our `coreaudiod` on pearOS, where AVAudioPlayer, `afplay` and a system sound play through it; not the default in the image. ImageIO 2026-12-29 ([IMAGEIO.md](IMAGEIO.md)): PNG, JPEG, TIFF, GIF, BMP, icns, HEIC, WebP, ICO, metadata, `sips` works; not in the image | ImageIO: PDF, RAW, PSD, JPEG 2000, textures, HEIC writing, 48 imported private functions; CoreAudio: run-loop listeners, process taps, clocked/reading calls, a booted-image test, then the image default | weeks to months |
| 14 | 15 WebKit | analysed, not built | the whole build; depends on points 7, 10, 11, 13, 14 | months |
| 15 | 17 SwiftUI | ours is the only SwiftUI for programs, with no fallback to Apple's; the desktop, TextEdit, QuickTime Player and Preview run on it in a VM; frameworks in Apple's shared cache still use Apple's SwiftUICore | 3085 of 3598 imported names; names are not proof of behaviour; with ours as SwiftUICore, AppKit's SwiftUI buttons stop TextEdit, System Settings and App Store; Mac Catalyst applications do not run (no UIKit build) | weeks |
| 16 | 14 CoreText, CoreGraphics | both partly ours, neither in the image; test programs run on pearOS | 550 of 727 public CoreGraphics functions and about 60 private imports; one-step pixel differences (tiling, CMYK, blurred shadows); CoreText: 1415 of 1423 line results equal, no kashida, no fontd | months |
| 17 | 13 Foundation | classes on our CoreFoundation, FormatStyle from swift-foundation; on the Mac VM with ours TextEdit saves and reopens documents, Preview, Stickies and Finder run; a test window shows on pearOS; 812 of 815 test lines equal | System Settings (no `AttributedString` markdown parser), Finder home alert, more of NSXPCConnection and private classes; not in the image | months |
| 18 | 19 QuartzCore | ours (layers, animations, command stream, render path) is a FreeBSD library used by our WindowServer; no Mac `QuartzCore.framework` build found, so Mac programs load Apple's from the cache; Liquid Glass is drawn in WindowServer (Apple's shaders, or a software approximation) | `QuartzCore.framework` under Apple's install name with its classes and exports; glass shaders of our own, in QuartzCore as on the Mac ([Solarium](https://github.com/pearOS-bsd/Solarium)) | months |
| 19 | 16 HIToolbox, text system, AppKit | HIToolbox partly ours (image still uses Apple's); UIFoundation with TextKit 1 and 2, RTFD, lists and tables, default in the image build (`UIFOUNDATION=mac` for Apple's); part of AppKit | HIToolbox: 143 of 501 imported symbols; UIFoundation: right-to-left selection, real non-contiguous layout; most of AppKit | years |

libSystem is not one of the 18 points: it is built and installed aside, not the default
([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md)).

## Red workflows on `main`

`IOKit` `iohid-event` (outside the list): 48 of 19236 lines differ from Apple's on the arm64 runner; it has not
passed yet. The workflows of the points above were green on 2026-12-29 (the weekly `swift suite` of `swift-runtime`
is reported in its own run). Several earlier failures were macOS runners that GitHub never assigned; a rerun is enough.
