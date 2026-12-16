# MediaRemote: what Apple's daemon does on the wire (observed on the Mac VM, 2026-12-16)

Companion of `MEDIAREMOTE-WIRE.md` (the 133 message ids read from the code).  This file is what was **observed**: the XPC dictionaries that Apple's `MediaRemote.framework` and Apple's `mediaremoted` (macOS 26.7.2, reims Mac VM, `snapshot=on`) exchange for one Now Playing round trip.  No Apple file is stored; the traces are our own tool's log of the messages of our own test programs (`traces in mediaremote-traces/`).

## Method

* `d/darwin/mediaremoted/test/observe/xi.c`: a `DYLD_INSERT_LIBRARIES` interposer for `xpc_connection_send_message*`, `xpc_connection_create_mach_service` and `xpc_connection_set_event_handler` that dumps every dictionary (keys, types, data as hex) of connections whose name contains `mediaremote` (or `XI_FILTER`).  Replies and events are wrapped, so both directions of a round trip are logged.
* A player (`pub.m`: `MPNowPlayingInfoCenter` title/artist/album/duration/elapsed/rate, state playing, `MPRemoteCommandCenter` play/pause/toggle handlers) and a reader (`cl.m`: `MRMediaRemoteGetNowPlayingInfo`, `...GetNowPlayingApplicationIsPlaying`, `MRMediaRemoteSendCommand(2)`).
* Gate: since macOS 15.4 a client without `com.apple.mediaremote.full-now-playing-read-access` (read) or `com.apple.mediaremote.send-commands` (commands) gets `MRXPC_ERROR_CODE_KEY = 3` and `MRMediaRemoteGetNowPlayingInfo` returns `(null)`.  With AMFI relaxed an ad-hoc signature with these entitlements is enough (`observe/ent.plist`).  Apple's own ControlCenter has `send-commands`.

## The wire

* Transport: Mach service `com.apple.mediaremoted.xpc` (job `com.apple.mediaremoted`, system domain, also `com.apple.mediacontrol.xpc`); one `xpc_connection_t` per process (a second connection of the same process gets "Connection interrupted" on its first message).
* Request: dictionary with `MRXPC_MESSAGE_ID_KEY` (uint64 `(category << 56) | index`); replies carry `MRXPC_ERROR_CODE_KEY` (0 = ok, 3 = refused / no such player) plus the answer keys.
* The daemon **pushes events** to every connection: `{MESSAGE_ID 0x0700000000000001, NOTIFICATION_NAME, NOTIFICATION_USERINFO_DATA}`; the user info is a binary plist.  It also **asks the player** with events `0x0700000000000002` `{PLAYER_PATH, QUEUE_REQUEST}` (the player answers with `{QUEUE}`) and `0x0800000000000001` `{PLAYER_PATH, COMMAND, COMMAND_OPTIONS}` (answer `{COMMAND_RESULT_DATA}`); the daemon relays the answer to the caller.
* An id the daemon does not know: the connection is dropped ("Connection interrupted" at the caller; the daemon keeps its pid).

| id | name (WIRE.md) | request | reply |
|---|---|---|---|
| `0x0200000000000018` | CopyResolvedPlayerPath | none, or `{PATH}` | `{PATH}`: origin only (15 bytes) while nobody plays, else origin + client + player (95-116 bytes) |
| `0x0200000000000024` | SetNowPlayingPlayer | `{PATH}` | `{ERROR_CODE 0}`; events ApplicationDidRegister, PlayerDidRegister, ActivePlayerDidChange |
| `0x0200000000000032` | SetSupportedCommands | `{PATH, COMMAND_INFO_ARRAY_DATA}` (bplist of an array of bplists `{kCommandInfoCommandKey, kCommandInfoEnabledKey}`) | `{ERROR_CODE 0}`; event SupportedCommandsDidChange (only when the array is present) |
| `0x0200000000000039` | SetCanBeNowPlayingAppForPlayer | `{PATH, TIMESTAMP, NOWPLAYING_APP_ENABLED}` | none (one way); events PlayerDidRegisterCanBeNowPlaying, ApplicationDidRegisterCanBeNowPlaying |
| `0x0200000000000008` | SetNowPlayingPlaybackQueue | `{PATH, QUEUE}` | `{ERROR_CODE 0}`; event PlaybackQueueChanged |
| `0x0200000000000013` | SetPlaybackState | `{PATH, TIMESTAMP, PLAYBACK_STATE}` (1 playing, 2 paused) | `{ERROR_CODE 0}`; events PlaybackStateDidChange, IsPlayingDidChange, OriginNowPlayingApplicationDidChange, ActivePlayerPathsDidChange |
| `0x0200000000000012` | GetPlaybackState | `{PATH}` | `{ERROR_CODE 0, PLAYBACK_STATE}` |
| `0x0200000000000007` | RequestNowPlayingPlaybackQueue | `{PATH, QUEUE_REQUEST}` | `{QUEUE}` (from the player; Apple's daemon answers `52 00 5a 00`, an empty queue, to a request it does not forward) |
| `0x0400000000000001` | SendCommand | `{PATH, COMMAND, COMMAND_OPTIONS}` | `{COMMAND_RESULT_DATA}` relayed from the player |
| `0x020000000000002c` | CopyDeviceInfo | `{PATH}` (origin only) | `{ERROR_CODE 3}` without the entitlement (what it returns with it was not seen) |

Notification names in Apple's order for register, commands, can-be-now-playing, queue, playing: `_MRMediaRemoteNowPlayingApplicationDidRegister`, `_MRMediaRemoteNowPlayingPlayerDidRegister`, `_MRMediaRemoteActivePlayerDidChange`, `_MRMediaRemotePlayerSupportedCommandsDidChangeNotification`, `kMRMediaRemoteNowPlayingPlayerDidRegisterCanBeNowPlaying`, `kMRMediaRemoteNowPlayingApplicationDidRegisterCanBeNowPlaying`, `_kMRNowPlayingPlaybackQueueChangedNotification`, `_MRMediaRemotePlayerPlaybackStateDidChangeNotification`, `_MRMediaRemotePlayerIsPlayingDidChangeNotification`, `_MRMediaRemoteOriginNowPlayingApplicationDidChangeNotification`, `kMRMediaRemoteActivePlayerPathsDidChange`.

User info keys (binary plist dictionary): `kMRActiveNowPlayingPlayerPathDataUserInfoKey`, `kMROriginActiveNowPlayingPlayerPathDataUserInfoKey` (both: the origin alone until the player has played, the full path from OriginNowPlayingApplicationDidChange and ActivePlayerPathsDidChange), `kMRNowPlayingPlayerPathDataUserInfoKey` (the path of the player concerned; the origin alone for ActivePlayerPathsDidChange), `_MROriginatingNotification` (the name again), and per event `kMRMediaRemotePlaybackStateUserInfoKey` (int), `_MRPlayerPlaybackQueueNowPlayingItemDidChangeUserInfoKey` (true), `kMRMediaRemoteNowPlayingApplicationIsPlayingUserInfoKey` (int) with `_MRMediaRemoteOriginLastPlayingTimestampUserInfoKey` (real, CFAbsoluteTime).

## Payloads (protobuf, decoded by hand; field numbers observed)

* Player path: `{1: origin {2 string displayName "Mac", 3 varint identifier 0x4C4F434C ('LOCL'), 5 varint 1}, 2: client {1 varint pid, 2 string identifier, 4 varint uid}, 3: player {1 string "MediaRemote-DefaultPlayer", 2 string "Default Player", 6 varint 0}}`.  Apple's daemon rewrites the client from the connection: pid and uid of the peer, identifier = its code-signing identifier (`pub-<cdhash>` for an ad-hoc signed tool, `FallbackIdentifier-<pid>` for an unsigned one).
* Playback queue: `{1 varint 0, 2 contentItem {1 string uuid, 2 metadata {1 title, 6 album, 7 artist, 14 double duration, 19 varint, 35 double elapsed}}}`; request: `{1 location, 2 length, 3, 4 and 5 doubles (artwork size 600x600?), 9, 11 string uuid, 13, 15, 16 string requester "cl-<pid>", 17, 19}`.
* Command result: `{1 playerPath, 2 varint 0, 3 {1 0, 2 1}, 4 string "None"}`; command options: binary plist `{kMRMediaRemoteOptionSenderID: "SenderDevice = <>, SenderBundleIdentifier = <cl>, SenderPID = <1174>", kMRMediaRemoteOptionCommandID: UUID, kMRMediaRemoteOptionSendOptionsNumber: 0}`.

## Result of putting ours in place of Apple's (Mac VM, 2026-12-16)

`d` `feature/mediaremoted` (`darwin/mediaremoted`): Apple's job booted out, ours started under the same Mach service name; the **unchanged** `pub` and `cl` run as before.  `MRMediaRemoteGetNowPlayingInfo` returned the player's title, artist, album, duration, elapsed time, rate and content item id, `...IsPlaying` returned 1, and `MRMediaRemoteSendCommand(2)` reached the player (`TOGGLE`).  The trace compare (`test/observe/norm.py`, ignoring pids, uuids, timestamps and path lengths): the reader's messages and replies are identical to Apple's (0 differences); the player's 11 notifications are the same names in the same order with the same plist keys; only queue requests that Apple's daemon sent after a request of the already running ControlCenter are missing (its connection belonged to the daemon that was booted out).  Apple's daemon was restored afterwards.

Differences that remain (listed in the README of `mediaremoted`): no entitlement check, the client identifier, 123 of 133 ids not served, the exact condition under which Apple forwards a queue request.

## Notes for the next steps

* `MRMediaRemoteGetNowPlayingInfo` also needs the `MediaRemote` client itself on pearOS: while the Mac cache is used (development), Apple's runs against our daemon; the product needs its own (`reef-src/frameworks/MediaRemote` is still the 2-symbol stub).
* The Now Playing tile of Control Center on pearOS (`apps/controlcenter-cocoa`) can use `MRMediaRemoteGetNowPlayingInfo` unchanged once the daemon runs (`mediaremoted` job in `/usr/libexec/pearos/jobs`).
