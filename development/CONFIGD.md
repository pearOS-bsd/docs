# configd and SystemConfiguration on pearOS

Updated 2026-12-24.  Status: **Apple's configd runs** on pearOS, built from the open source, with its built-in plug-ins and IPConfiguration (DHCP, ARP, router
advertisements over `/dev/bpf`).  On a wired machine it replaces the `svc-stub` of `com.apple.SystemConfiguration.configd`; a machine with Wi-Fi keeps the stand-in.

## Parts

| Part | Where |
|---|---|
| configd + IPMonitor, InterfaceNamer, KernelEventMonitor, LinkConfiguration, PreferencesMonitor, QoSMarking | `SystemConfiguration/configd` (`build.sh`), source `upstream/configd` (`configd-1405.120.5`, APSL 2.0, unmodified) |
| IPConfiguration bundle | same build, source `upstream/bootp` (`bootp-534.120.2`), Apple's Darwin-build path `NO_WIRELESS` |
| launchd job | `SystemConfiguration/configd/launchd/com.apple.configd.plist` |
| kernel: XNU's network interface, `/dev/bpf` records, protocol attach ioctls | `darwinator` ([NET-XNU.md](NET-XNU.md)) |
| image and start | `iso/build.sh`, `iso/overlay/etc-rc.d-wsbsd_macstack` |

The Mac (26.7.2) has configd `1405.160.3.702.2` and bootp `534.160.2`: the open source is behind.  Where an answer differs, the Mac is the oracle.

## Start

`wsbsd_configd_enable` in `rc.conf`: `AUTO` (default: yes when `net.wlan.devices` is empty), `YES`, `NO`.  With `YES` the script also needs `powerd`
(configd asks `com.apple.PowerManagement.control` and waits for the answer), puts the plug-in bundles in `/System/Library/SystemConfiguration`,
`NetworkConfiguration.plist` in the framework's `Resources` (without it a new network service has no `ConfigMethod` and nothing is configured) and makes
`/Library/Preferences/SystemConfiguration` writable.  configd flushes the default route when it starts; IPConfiguration puts it back after DHCP.

## Facts learned (evidence)

* `os_log` packs that configd builds itself need 64 bytes plus the errno word (measured on the Mac); a smaller buffer overflows the stack in `addTimestamp`.
* configd forks to become a daemon unless `vproc_swap_integer(VPROC_GSK_IS_MANAGED)` says it is a launchd job.  In libxpc (`lldb` on the Mac) that answer comes
  from the process's own flags: bit 0 of the environment variable `XPC_FLAGS`, which the Mac's launchd sets (configd there has `XPC_FLAGS=9`, powerd `1`).
  d's launchd does not set it yet, so the job does with `EnvironmentVariables`.
* The MIG subsystem of `config.defs` matches the Mac's clients: Apple's `scutil` talks to the built daemon unchanged.

## Tests

* `SystemConfiguration` CI (`configd.yml`) builds the daemon and the bundles.
* `configd/tests/store.scutil` with Apple's `scutil` (get, set, add, remove, list, patterns, notifications) against `tests/mac-store.txt` from macOS 26.7.2:
  the same except the time stamps of `n.changes`.
* `darwinator/tests/c/bpf.c` (13 checks).
* Full desktop on a private VM (login, Dock, Finder): DHCP bound, `State:/Network/Global/{IPv4,IPv6,DNS,Proxies}`, per-service `DHCP`/`IPv4`/`DNS`, default
  route, ping of the router, name resolution through the written `resolv.conf`.
* The state keys compared with the Mac: same structure; the differences are of the environment (`utun`, mDNSResponder, slirp's IPv6, console user, lease times).

## Open

* Wi-Fi: not tried; `AUTO` keeps the stand-in there.
* The service's `UserDefinedName` is `ether` where the Mac says `Ethernet` (the framework's localized strings are not found).
* configd starts at the first look-up of one of its names: d's launchd does not take `KeepAlive` to mean `RunAtLoad`.
* d's launchd should set `XPC_FLAGS` for every job, as the Mac's does; then the variable leaves the plist.
* Log messages that do not stop it: `IOPMConnectionCreate` fails, `siocdradd_in6` not supported, a `sysctl` that FreeBSD lacks, the preboot sync of
  DiskArbitration.
* `SystemConfiguration` clients compared so far: `scutil`.  `networksetup`, `SCNetworkReachability` from Apple's programs: not compared.
