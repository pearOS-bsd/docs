# How the pieces fit

```text
Mac app
  open          starts the app
  AppKit        buttons, text, windows
  SkyLight      asks the window server for a window
  WindowServer  draws the screen
d               background services, launchd
darwinator, dyld, libSystem   run Mac programs on FreeBSD
FreeBSD
```

## Repositories

| repository | what it holds |
|---|---|
| `base` | the FreeBSD base system and kernel of the image |
| `darwinator` | the kernel module that runs Mach-O programs |
| `dyld` | Apple's dyld built here, and tools for the dyld cache |
| `libsystem`, `libdispatch`, `libobjc`, `libcxx`, `libxpc`, `swift-runtime` | the runtime libraries |
| `CoreFoundation`, `Foundation`, `CoreGraphics`, `Security` and others | frameworks |
| `IOKit` | the hardware registry and HID in user space |
| `d` | launchd, notifyd, wsbridge and the other daemons |
| `WindowServer`, `SkyLight` | the window server and its protocol |
| `QuartzCore`, `AppKit`, `CoreUI`, `open` | the UI layer and the app launcher |
| `LaunchServices`, `IconServices` | file types, apps and icons |
| `apps` | Dock, Finder, menu bar, login window and the applications |
| `macdeps` | scripts that take Apple's files from your own Mac |
| `iso` | builds the installer image |
| `tests` | runs real Mac apps and checks the result |

The full list is in [Repositories](development/REPOS.md).

## Compatibility rule

When a framework or daemon has a counterpart on the Mac, ours uses the same wire protocol (MIG subsystems, XPC messages, shared memory layouts), API, ABI, file formats and preference files. We find them by decompiling Apple's binary and observing a real Mac. The goal is to check both directions: an Apple client against our daemon, and our client against Apple's daemon.

Examples: WindowServer answers SkyLight's messages; Control Center reads and writes `com.apple.controlcenter.bentoboxes`; event taps are delivered as `CGYEventTap` messages.

## Process 1

`launchd` is process 1. The image build removes `rc` and `init`. No ISO has been built with this change yet. See [launchd as process 1](development/LAUNCHD-PID1.md).

## Display changes

When the screen mode changes, for example when a VM window is resized, the window server sets the new mode, resizes its surfaces and sends the notifications 100, 114 and 115 that SkyLight registers in every process (`SkyLight/docs/DISPLAY-RECONFIGURATION.md`). AppKit turns them into `NSApplicationDidChangeScreenParametersNotification`. This path is not verified with the Mac clients, so the Dock and the menu bar are also restarted.
