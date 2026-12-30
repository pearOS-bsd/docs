# SharedFileList and sharedfilelistd

The lists behind `LSSharedFileList`: recent items, the Finder sidebar, servers, projects and login items.
Framework: repository `CoreServices`, `SharedFileList/`. Daemon: repository `d`, `darwin/sharedfilelistd/`.
Protocol and file facts with their evidence: `research/docs/SHAREDFILELIST-WIRE.md`.

## Tests

`sh SharedFileList/test/run.sh OUT` in `CoreServices` (macOS, the repository `d` beside it; CI jobs `check / sharedfilelist`
and `d: sharedfilelistd`). It compares the output of one probe program in every pair with Apple's pair:

| pair | macOS 26.7.2 | pearOS VM |
|---|---|---|
| Apple framework, Apple daemon | reference (213 lines) | - |
| our framework, Apple daemon | same | same |
| our framework, our daemon | same | same |
| Apple framework, our daemon | same | same |
| login items, our framework against Apple's (BackgroundTaskManagement) | same | no daemon (below) |

The classes on the wire are also checked in both directions (`test/wiretest.m`).

pearOS run (2026-12-30): ISO dv26 in a private VM, the daemon as the launchd job `com.apple.coreservices.sharedfilelistd`
next to `distnoted`, `cfprefsd`, `lsd`, `launchservicesd`, `opendirectoryd`; the probe binaries built on the Mac, 207 lines
after removing the store dump, equal to the Mac's.

## Not done

* The daemon is not in the image: it needs a Mac to build (Foundation), and no install step or launchd plist is in `iso`.
  `d/session/stack-dock-finder.sh` looks for `/root/dnew/sharedfilelistd`.
* The framework does not replace Apple's in the image.
* Login items: Apple's framework does not use sharedfilelistd for them but `BackgroundTaskManagement.framework`
  (`BTMManager`). Ours does the same. pearOS has no `backgroundtaskmanagementd`, so there the login item lists are
  empty and an insert returns NULL.
* `exportStoreToPath` (Apple's sfltool), security scoped bookmarks, sandbox checks of clients, volume events,
  migration of old preference files, alias data, authorization.
