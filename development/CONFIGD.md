# configd and SystemConfiguration on pearOS

Written 2026-12-23.  Status: **not done**.  What exists is the kernel side ([NET-XNU.md](NET-XNU.md)), the newest open source of configd in `SystemConfiguration/upstream/configd`, and an experiment that runs Apple's own `configd` binary on pearOS to find out what the real daemon needs.  `com.apple.SystemConfiguration.configd` is still held by `d/darwin/svc-stub`.

## The design (owner's decision)

(A) XNU's network interface on FreeBSD inside darwinator ([NET-XNU.md](NET-XNU.md)); (B) Apple's open source `configd` built **unmodified** (Mach-O, `clang` + `ld64.lld`, no Apple file), its plug-ins (IPMonitor, InterfaceNamer, KernelEventMonitor, LinkConfiguration, PreferencesMonitor, QoSMarking ...) on top, `preferences.plist` and `NetworkInterfaces.plist` at Apple's paths, the jobs as launchd plists.

## Versions (the lag)

* Newest open source: `apple-oss-distributions/configd` tag **`configd-1405.120.5`** (commit `f6245c3`), now in `SystemConfiguration/upstream/configd` (see `PROVENANCE.md`).
* macOS 26.7.2 (Mac VM): `@(#)PROGRAM:configd PROJECT:configd-1405.160.3.702.2`.  The open source is behind by 40 minor versions plus Apple's closed branch (`.702.2`).  Where an answer differs, the Mac's binary is the oracle (rea/Ghidra); nothing was compared yet because the source does not run here yet.
* Bundles on the Mac (`/System/Library/SystemConfiguration`): CaptiveNetworkSupport, EAPOLController, **IPConfiguration** (the DHCP client; its source is the `bootp` repository, not configd), IPMonitor, InterfaceNamer, InternetSharingPreference, KernelEventMonitor, LinkConfiguration, PPPController (ppp repository), PreferencesMonitor, PrinterNotifications, QoSMarking, USBDeviceConfiguration.  The plug-in code of the Mac is in the dyld cache (the `.bundle` directories only hold `Info.plist` and resources).  configd's open source has IPMonitor, InterfaceNamer, KernelEventMonitor, LinkConfiguration, PreferencesMonitor, QoSMarking (`Plugins/`); IPConfiguration, PPP, EAPOL, CaptiveNetworkSupport are other repositories (bootp, ppp, EAP8021X, CaptiveNetworkSupport).

## Experiment: Apple's configd on our kernel interface

Dev VM only (the Mac's `configd` binary and the `SystemConfiguration` bundle directories copied there; nothing of Apple's is in a repository).  Our `launchd` (d/darwin/launchd) was started with the Mac's `com.apple.configd.plist` (MachServices as on the Mac, `ProgramArguments` pointing at the copy) and `notifyd`.

What happens (log of the daemon, `-v -d`):
1. configd starts under our launchd, takes all of its Mach services (`com.apple.SystemConfiguration.configd`, `.DNSConfiguration`, `.NetworkInformation`, `.IPMonitorControl`, `.PPPController`, `com.apple.network.IPConfiguration` ...), loads 12 plug-ins (`addPlugin: <private>`; os_log redacts the names) and 1 more is refused (`not in allow list`).
2. **The routing socket works with Apple's real code**: IPMonitor's `flushing IPv4 routes` walks `NET_RT_DUMP`, and removes routes with `RTM_DELETE` through the translated PF_ROUTE socket.  `flush_routes: removing route for 10.0.2.15 failed: Address already in use` is FreeBSD refusing to delete the local host route; the default route and the others were **deleted** (a `route get default` afterwards: `route has not been found`).  So with Apple's code in charge, the network is flushed at start and nothing puts it back: Apple's IPConfiguration (DHCP) or the configuration of the interface does that.  Worth knowing before configd is made the default.
3. `IPConfiguration: IPv6 linklocal modifier`, `ipv6_only_preferred`, `sysctl(<private>) failed, No such file or directory` (a sysctl name that XNU has and FreeBSD has not; names are redacted, to be found with `kern.darwinator.debug=2`), `os_boot_mode_query failed` (libsystem_kernel; a sysctl of XNU), `open(<private>) failed`.
4. `No network stack object`: **InterfaceNamer needs IOKit's `IONetworkStack` and one `IONetworkInterface` registry entry per interface** (`IOServiceGetMatchingService`, `IOServiceAddMatchingNotification`; `Plugins/InterfaceNamer/ifnamer.c`).  Without them no interface gets a name or an entry in `NetworkInterfaces.plist`, `SCNetworkInterfaceCopyAll` is empty and `scutil list` shows `no keys`.  The registry half of IOKit lives in darwinator (`src/mach_ipc.c`, the `io_nodes`): the nodes for the interfaces (BSD Name, IOMACAddress, IOInterfaceType, IOPrimaryInterface, IOBuiltin, the parent `IOEthernetController` with `IOLocation`, `IOModel`) have to be made from FreeBSD's ifnet list there.
5. `__SCNetworkConfigurationUpgrade(): update not saved [preferences.plist]`: `/Library/Preferences/SystemConfiguration` must exist (read-only root on the image: the iso creates it).

`scutil --dns`, `--nwi`, `--proxy`, `list` therefore answer with the empty state (`No DNS configuration available`, `No network information`, `no keys`) both with our `svc-stub` and with Apple's configd; the Mac VM has real values (golden files in `darwinator/tests/net/golden/`).

## What is needed, in order (the missing pieces of (A) first)

1. **IOKit registry nodes of the interfaces** in darwinator (point 4 above), plus the notifications (`IOServiceAddMatchingNotification` when an interface arrives; the kernel events of `net_xnu_kev.c` are the source).  Layer 0.  Evidence: `ifnamer.c`, the registry of the Mac VM (`ioreg -c IONetworkInterface -l`).
2. **Interface names** `en0`... ([NET-XNU.md](NET-XNU.md), "Interface names"): configd's InterfaceNamer decides names from `NetworkInterfaces.plist`; with step 1 it can rename (`SIOCSIFNAME` is not translated yet).
3. **BPF** for the DHCP client: the `IPConfiguration` bundle of Apple (bootp, `IPConfiguration.bproj`: DHCP, ARP probes, DHCPv6, RA) uses `/dev/bpf` (structures differ).  Alternative that is not Apple's: FreeBSD's `dhclient` publishing `State:/Network/Service/.../IPv4` itself: that is a protocol of our own as a shortcut, to avoid (rule 8a).
4. `sysctl` names that configd, SystemConfiguration and IPConfiguration ask (find them with the trace; `net.inet.ip.*`, `net.inet6.*`, `kern.*` ...), `net.inet*.stats` structures (netstat -s).
5. **Scoped routes** (`RTF_IFSCOPE`): IPMonitor installs a default route per interface with `rtm_index`; FreeBSD has no scoped routes.
6. Build `upstream/configd` unmodified: the libraries it links (CoreFoundation, SystemConfiguration itself with its private headers, `libdispatch`, `xpc`, `Network`, `os/log`, `IOKit`, `Security`, `dnsinfo`/`nwi` static libraries built from the same tree) and the headers of Darwin (`sys/`, `net/`, `netinet/` with the PRIVATE parts that configd includes: from xnu's `bsd/`, APSL).  The Mach-O toolchain exists (`darwinator/tests/macho-toolchain`, `d/darwin/*/build.sh`: clang `--target=x86_64-apple-macosx`, `ld64.lld`, `.tbd` files for the libraries); configd is much larger than the daemons built that way so far.
7. Our `launchd` job plists (`com.apple.configd`, as the Mac's, MachServices as listed above), `notifyd` state for `com.apple.system.config.network_change`, `nwi` shared state (`/var/run/nwi` is the Mac's name? The nwi state lives in the notify-based shared memory `com.apple.system.nwi`: to be checked on the Mac), replacing `svc-stub com.apple.SystemConfiguration.configd` in `iso/overlay/etc-rc.d-wsbsd_macstack`, `iso/build.sh` job `install`, signed with `iso/tools/pcodesign.py`.
8. Smoke comparison with the Mac VM, both ways: `scutil --dns / --proxy / --nwi / --get ComputerName / HostName`, `scutil list`, `SCNetworkReachability` of a few hosts, `SCDynamicStoreCopyConsoleUser`, `networksetup -listallnetworkservices` with Apple's real clients (from the cache) against ours.

## Not done (honest list)

* configd is not built from source; nothing replaced `svc-stub`; nothing is in `iso`; no CI beyond darwinator's.
* None of the smoke comparisons of point 8 could be made; the empty answers above are the same on both of our variants (stub and Apple's binary), the Mac's values are in the golden files.
* What the owner has to decide: the interface-name approach (rename at boot or translate), and whether a DHCP client that is not Apple's may publish the Dynamic Store keys in the meantime (it would be a stand-in until IPConfiguration runs on BPF).
