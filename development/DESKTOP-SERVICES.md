# Desktop services

The services every Mac program uses: clipboard, drag and drop, Open and Save panels, user notifications,
keyboard layouts, fonts, Spotlight and printing. The aim is Apple's names, paths, wire formats and behaviour,
without needing Apple files. The cache disk is a development shortcut.

## State

| Service | Apple | pearOS |
|---|---|---|
| Clipboard | `/usr/libexec/pboard`, `com.apple.pasteboard.1` | The image runs Apple's `pboard` from the cache disk (`d/darwin/pboard/launchd/com.apple.pboard.plist`). Our daemon (`d/darwin/pboard`, job `com.apple.pboard.own.plist`) passes CoreFoundation's parity test against Apple's |
| Drag and drop | the drag pasteboard of the same daemon; drag image at window level 500 | see `DRAG-AND-DROP.md` |
| Open and Save panels | XPC service `com.apple.appkit.xpc.openAndSavePanelService`, hosted through ViewBridge | Apple's service runs (copied by `macdeps`); our own is in `d` `darwin/appkit-xpc/service`, not yet the default (`OPEN-SAVE-PANELS.md`). `d/bsd/xpcservices` is a GNUstep panel with its own JSON protocol that no Mac program can use |
| User notifications | `usernoted`, NSXPC, banners by NotificationCenter.app | `d/darwin/usernoted` serves Dock badges and the NSXPC service. No banners, no store on disk |
| Keyboard layouts | `AppleKeyboardLayouts.bundle`, `TextInputMenuAgent`, `CharacterPaletteIM` | WindowServer maps evdev to key codes with xkb; characters come from Apple's bundle on the cache disk. Four layouts of our own in `HIToolbox/keylayout/` |
| Fonts | `/System/Library/Fonts`, `com.apple.fonts` | Apple's from the cache disk; `lsd-stub` answers `com.apple.fonts` with empty replies. Substitute builder in `CoreText/fonts/` |
| Spotlight | `mds`, `mdworker`, `Metadata.framework` | `d/darwin/mds`, see `MDS.md` |
| Printing | CUPS, `cupsd` | `d/darwin/cups` (configuration and job); not installed in the image |

## Pasteboard

The client is `__CFPBXPCSendMessageWithReply(Sync)` in CoreFoundation. The server code is also in
CoreFoundation (`___CFPBStart`, `-[_CFPasteboardStore handle*:]`); `pboard` is a small program that calls it.

A request is an XPC dictionary `{com.apple.pboard.message, com.apple.pboard.pboardName, com.apple.pboard.uuid}`
built with `_CFXPCCreateXPCObjectFromCFObject` (CFString to string, CFUUID to uuid, CFData to data, CFNumber to
int64 or double, CFDate to double, arrays and dictionaries recursively, CFURL to a dictionary with
`com.apple.CFURL.magic/.string/.base`). Pasteboard names are `Apple CFPasteboard general`, `find`, `remote`,
`drag`. All keys below have the `com.apple.pboard.` prefix.

| Command | Request | Reply |
|---|---|---|
| `create` | pboardName, uuid | uuid of the pasteboard, generation, change, isOwner. Each CFPasteboardRef has its own uuid; one connection may hold several |
| `get-counts` | | generation u64, change u64 |
| `begin-generation` | | generation, change; pushes `invalidate-cache` to every client, the sender included, before the reply |
| `register-entries` | generation, change, entry-array | empty dictionary, also for a stale generation |
| `has-entries` (no reply) | generation | others get `invalidate-entries` |
| `refresh-cache` | change, includeAvailableData | generation, change, entry-array |
| `request-data` | entry {flavorName, identifier}, generation | entry with data; error -6 wrong generation, -9 unknown flavor |
| `set-data-flags` | entry, generation | new random change; errors -5, -6, -9 |
| `get-is-excluded-from-history`, `get-paste-source`, `restrict-extension`, `restrict-extension-process` | generation | `{isExcluded false}`, -10 (unentitled), `{error 0}` |
| `barrier`, `release` | | |

Daemon to client: `flush-entries`, `invalidate-cache`, `invalidate-entries`, `fulfill-promise`,
`show-approval-dialog`, `show-indirect-approval-dialog`, `cancel-indirect-approval-dialog`.

Entry dictionary: `flavorName`, `identifier` (int64), `hidden`, `dataflags`, `promise`, `uuid`, `data`;
defaults are left out. A fresh store is at generation 0 with a random 32-bit change count.

Promises: a promised entry has `promise` true and a `uuid` and no data (a promise without a uuid is dropped).
A reader's `request-data` sends the owner `fulfill-promise`, which wants a reply; the owner registers the entry
with the same identifier and uuid, the data and `dataflags` 0x20000000, and the reader is answered. A
`refresh-cache` or `request-data` of announced entries (`has-entries`) first sends the owner `flush-entries`.

`make-generation-local`, `set-expiration-date`, `set-is-excluded-from-history`, `paste-general-notification`
and unknown commands drop the connection of an unentitled client, in Apple's server and ours.

Ours answers only with an acknowledgement or an error: generation-local, expiration, history exclusion,
verification tokens, detect-*, restrict-extension, unique-promise-file, approval dialogs. Missing: sandbox
extensions, entitlement checks, file promise names.

Tests:

* `sh test/run.sh` on any host (mock XPC).
* `test/pbwire.c` sends the same raw messages to Apple's in-process server
  (`___CFPasteboardStartInProcessServer`) and to ours and compares every reply field.
* `test/live-macos.sh` (CI `pboard.yml`, job `live`) replaces Apple's pboard on a macOS runner with ours under
  the same label and Mach name and compares the results of real clients.
* The protocol core is `CoreFoundation/src/CFPearPasteboardCore.c` (`d/darwin/pboard` includes it from a sibling
  checkout). Our CoreFoundation also exports `__CFPBStart` and `__CFPasteboardStartServicingConnection`, so Apple's
  `pboard` program runs on it.
* CoreFoundation `tests/parity/pasteboard.c` gives the same output with Apple's and our daemon.

## User notifications

`-[UNUserNotificationServiceConnection _queue_ensureConnection]` connects to
`com.apple.usernotifications.listener` when the feature flag `UserNotifications/UserNotificationsCoreDesktop` is
on (it is on macOS 26.7.2) and to `com.apple.usernotifications.usernotificationservice` otherwise. The
interfaces are `+[UNUserNotificationService serverInterface]` (protocol `UNUserNotificationServerProtocol`, 22
required and 5 optional selectors) and `clientInterface` (3). `d/darwin/usernoted/unservice.m` serves both
names.

Implemented: authorization (granted without a dialog), settings, add (now and time interval trigger), pending,
delivered, remove, replace content, badges, categories, topics, observers and `willPresentNotification`.
Missing: calendar, location and push triggers, a store on disk, a client identity check, the banner, Focus,
summaries. Not compared with Apple's `usernoted` on a Mac. Test: `test/build.sh OUT && OUT/unwire` (Apple's
client class against this service in one process).

Dock badges use raw XPC on `com.apple.usernoted.dock` (`DOCK-SERVICES.md`); see also `USERNOTED-OBSERVED.md`.

Banners on macOS go to NotificationCenter.app through `NCNotificationCenterProtocol` over ViewBridge remote
alerts. Not implemented.

## Keyboard layouts

Apple's layouts are one private binary, `AppleKeyboardLayouts-L.dat`, in
`/System/Library/Keyboard Layouts/AppleKeyboardLayouts.bundle`; TIS lists 311 `com.apple.keylayout.*` sources.
TIS also reads `.keylayout` XML files from `/Library/Keyboard Layouts`, with the id
`org.unknown.keylayout.<name>`; `TISRegisterInputSource` makes a new file visible at once. `UCKeyTranslate`
does not depend on the keyboard type.

`HIToolbox/keylayout/` has `probe/kbprobe.c` (dumps what Apple answers), `tools/keylayout.py` (`gen`, `eval`,
`diff`) and ABC, US, Romanian and German layouts. CI `keylayout.yml` on a Mac runner: of 249 layouts generated
this way, 248 answer as Apple's (the leftover dead key state number ignored). Tibetan-Wylie cannot be written
in the format, because a `<when>` has `output` or `next`, not both.

pearOS has no TIS of its own, so no layout is served under Apple's ids.

## Fonts

Apple's fonts cannot ship. Measured on macOS: unknown family names (`SF Pro`, `New York`) resolve to Helvetica;
the UI font is the hidden `.SFNS-Regular` / `.SFNS-Bold` (family `.AppleSystemUIFont`, ascent 1980, descent 432
of 2048). Metrics are in `CoreText/fonts/apple-26.7.2-metrics.tsv`.

`fonts/tools/mksubst.py` builds a substitute under Apple's names from a free font with Apple's vertical metrics,
scaling widths if a sample differs by more than 1 %. Built and checked (within 0.5 %): `.SFNS-Regular` from
Inter, `Helvetica` from Liberation Sans, `Menlo-Regular` from DejaVu Sans Mono. Glyph shapes stay those of the
source font. Missing: the mapping in our CoreText, the other names, and a licence decision on shipping files
named Helvetica and Menlo.

## Printing

The Mac prints through upstream CUPS with Apple's filters, so no protocol of our own is needed.
`d/darwin/cups` has `cupsd.conf` and `cups-files.conf` at `/private/etc/cups`, the socket
`/private/var/run/cupsd` and the job `org.cups.cupsd`; `test/smoke.sh` passes 6 of 6 with FreeBSD cups 2.4.
Missing: install in the image, PDF filters, PrintCore and PrintingUI against it.
