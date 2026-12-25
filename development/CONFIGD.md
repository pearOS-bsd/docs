# configd and SystemConfiguration

Apple's `configd` runs on pearOS, built from the open source, with its built-in plug-ins and IPConfiguration (DHCP,
ARP, router advertisements over `/dev/bpf`). On a wired machine it replaces the stand-in for
`com.apple.SystemConfiguration.configd`. A machine with Wi-Fi keeps the stand-in. No ISO with it has been built.

## Parts

| Part | Where |
|---|---|
| configd with IPMonitor, InterfaceNamer, KernelEventMonitor, LinkConfiguration, PreferencesMonitor, QoSMarking | `SystemConfiguration/configd` (`build.sh`), source `upstream/configd` (`configd-1405.120.5`, APSL 2.0, unmodified) |
| IPConfiguration bundle | same build, source `upstream/bootp` (`bootp-534.120.2`), Apple's Darwin-build path `NO_WIRELESS` |
| launchd job | `SystemConfiguration/configd/launchd/com.apple.configd.plist` |
| XNU network interface, `/dev/bpf` records, protocol attach ioctls | `darwinator` ([NET-XNU.md](NET-XNU.md)) |
| image and start | `iso/build.sh`, `iso/launchd/libexec/wsbsd_macstack` |

macOS 26.7.2 has configd `1405.160.3.702.2` and bootp `534.160.2`, newer than the open source. Where an answer
differs, the Mac is right.

## Start

`wsbsd_configd_enable` in `/etc/pearos.conf`: `AUTO` (default: on when `net.wlan.devices` is empty), `YES`, `NO`.
When on, the start script:

* needs `powerd` (configd asks `com.apple.PowerManagement.control` and waits for the answer);
* puts the plug-in bundles in `/System/Library/SystemConfiguration`;
* puts `NetworkConfiguration.plist` in the framework's `Resources` (without it a new network service has no
  `ConfigMethod` and nothing is configured);
* makes `/Library/Preferences/SystemConfiguration` writable.

configd flushes the default route when it starts. IPConfiguration puts it back after DHCP.

## Facts

* The `os_log` packs configd builds need 64 bytes plus the errno word (measured on the Mac). A smaller buffer
  overflows the stack in `addTimestamp`.
* configd forks to become a daemon unless `vproc_swap_integer(VPROC_GSK_IS_MANAGED)` says it is a launchd job.
  libxpc answers from bit 0 of `XPC_FLAGS`, which the Mac's launchd sets (configd has `XPC_FLAGS=9` there, powerd
  `1`). Our launchd does not set it, so the job plist does with `EnvironmentVariables`.
* The MIG subsystem of `config.defs` matches the Mac's clients: Apple's `scutil` talks to the daemon unchanged.

## Tests

* CI `configd.yml` in `SystemConfiguration` builds the daemon and the bundles.
* `configd/tests/store.scutil` run with Apple's `scutil` (get, set, add, remove, list, patterns, notifications)
  against `tests/mac-store.txt` from macOS 26.7.2: the same except the time stamps of `n.changes`.
* `darwinator/tests/c/bpf.c` (13 checks).
* Full desktop in a VM: DHCP bound, `State:/Network/Global/{IPv4,IPv6,DNS,Proxies}`, per-service `DHCP`, `IPv4`,
  `DNS`, default route, ping of the router, name resolution through the written `resolv.conf`.
* State keys compared with the Mac have the same structure. The differences come from the environment (`utun`,
  mDNSResponder, slirp's IPv6, console user, lease times).

## Open

* Wi-Fi: not tried.
* The service's `UserDefinedName` is `ether` where the Mac says `Ethernet` (the framework's localized strings are not
  found).
* configd starts at the first look-up of one of its names: our launchd does not treat `KeepAlive` as `RunAtLoad`.
* Our launchd should set `XPC_FLAGS` for every job, as the Mac's does.
* Log messages that do not stop it: `IOPMConnectionCreate` fails, `siocdradd_in6` not supported, a missing
  `sysctl`, the preboot sync of DiskArbitration.
* Only `scutil` has been compared. `networksetup` and `SCNetworkReachability` from Apple's programs have not.
