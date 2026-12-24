# The network interface of XNU on FreeBSD (darwinator `net_xnu_*`)

Written 2026-12-23.  Code: `darwinator` branch `feat/net-xnu`, files `src/net_xnu.h`, `net_xnu_route.c`, `net_xnu_ioctl.c`, `net_xnu_rtsock.c`, `net_xnu_kev.c`, `net_xnu_sockopt.c`, `net_xnu_ifreq_tab.h`; tests `tests/c/netxnu.c` (CI, 15 checks) and `tests/net/` (comparison with a Mac).  Part (B), Apple's `configd` on top of this: [CONFIGD.md](CONFIGD.md).

## Why

A program of macOS never asks FreeBSD's kernel for the network: it asks XNU's, with XNU's numbers and structures.  The request numbers carry the size of the argument (`_IOWR('i', 17, struct ifreq)`), XNU's `struct ifreq` is 32 bytes and FreeBSD's 40, so a Darwin request number is never a FreeBSD one.  Apple's `getifaddrs()` (Libinfo) asks `sysctl(CTL_NET, PF_ROUTE, 0, 0, NET_RT_IFLIST, 0)` and reads messages of XNU's layout; `ifconfig`, `netstat`, `route`, `scutil`, `configd` do the same.  Before this work a Mach-O `ifconfig` failed at its first call (`getifaddrs: No such file or directory`).  The owner's design: bring XNU's interface to FreeBSD inside `darwinator`, so that Apple's own code (the programs from the Mac, later `configd` and its plug-ins built from Apple's source) runs unmodified.

How the translation is built: each Darwin call is read, FreeBSD's real stack is asked (a sysctl through `kernel_sysctl`, `ifunit_ref`, `kern_ioctl` with FreeBSD's structure, the interface list under the net epoch), and the answer is rebuilt in XNU's form.  Where FreeBSD has no state for something (the "functional type" of an interface, the link quality metric, wake flags ...) the answer is what macOS 26.7.2 answers on an Ethernet interface or on the loopback, measured with `tests/net/ioprobe.c` (table `src/net_xnu_ifreq_tab.h`, made by `tests/net/gen-ifreq-table.py`; these are our measurements).

## Evidence

* Layouts and numbers: Apple's open source, `apple-oss-distributions/xnu` tag `xnu-12377.121.6` (`bsd/net`, `bsd/netinet`, `bsd/netinet6`, `bsd/sys`; APSL 2.0, read for numbers only, nothing copied), `Libinfo` (getifaddrs, getifmaddrs), `network_cmds-741.100.2` (ifconfig, netstat, route, ping: what they ask).
* Checked by compiling the same structures on the Mac: `tests/net/layout.c` -> `layout.mac.txt` (sizes and offsets; e.g. `if_data` 96, `if_data64` 128, `if_msghdr` 112, `if_msghdr2` 160, `rt_msghdr` 92, `ifreq` 32, `in6_ifreq` 288, `ifmediareq` 44, `kev_in_data` 52, `kev_in6_data` 168), `siocvals.py` -> `sioc.mac.txt` (111 public request values).
* The messages as the Mac sends them: `tests/net/rtdump.c` (prints every message of `NET_RT_IFLIST`, `IFLIST2`, `DUMP`, `DUMP2` field by field) run on macOS and on pearOS; golden output in `tests/net/golden/`.  Findings that are easy to get wrong: sockaddrs are padded to 4 bytes (FreeBSD: 8); an IPv4 netmask is cut after its last non-zero byte (length 5 for /8, 7 for /24, 0 for the default route); a `sockaddr_dl` is at least 20 bytes; the scope of a link-local IPv6 address is inside the address (`fe80:5::1`) and `sin6_scope_id` is 0; `IFLIST2` appends the multicast groups of an interface as `RTM_NEWMADDR2` after its addresses; `RTM_GET` of a default route has flags `UGScg` (cloning and global); Ethernet interfaces carry the flag `0x20`, which `ifconfig` prints as `SMART`.
* `ioprobe` calls every read-only interface ioctl with XNU's numbers on an Ethernet interface and the loopback: result, errno (102 = `EOPNOTSUPP`, which is 45 on FreeBSD: the tests of macOS programs compare with 102, so the translation hands it over as 102) and the first bytes; golden output for the Mac in `tests/net/golden/mac-ioprobe-*.txt`.

## What the Apple programs show (lab: private VM from the ISO, `darwinator` of this branch)

| Apple program (taken from the Mac) | before | now |
|---|---|---|
| `ifconfig`, `ifconfig -a` | `getifaddrs: No such file or directory` | prints interfaces, flags (`UP,BROADCAST,SMART,RUNNING,SIMPLEX,MULTICAST`), options, ether, inet, inet6 with `scopeid`, `nd6 options`, `media`, `status` in the Mac's layout |
| `netstat -rn` | `sysctl: net.route.0.0.dump estimate: No such file or directory` | the routing tables as on the Mac (`UGScg`, `UCS`, `link#N`), IPv4 and IPv6 |
| `route -n get default`, `route -n get 127.0.0.1`, `route add/delete -net`, `-inet6` | `writing to routing socket: Invalid argument` | the same lines as the Mac, `add net 192.168.77.0: gateway 10.0.2.2`, `delete net` |
| `ping` | `setsockopt(SO_TRAFFIC_CLASS: Protocol not available`, then a busy loop in `select` | replies from 127.0.0.1, 10.0.2.2, `localhost` |
| `netstat -i` | `sysctl IFDATA_SUPPLEMENTAL: No such file or directory` | works after the `net.link.generic` answers (this branch, last commits; see the matrix for what is in it) |

## Matrix

done = translated and checked against the Mac or the source; partial = translated, some members or cases missing; not = not translated (the call fails or answers like an unknown request).

### sysctl (`syscalls_more.c` -> `net_xnu_route.c`)
| call | state | notes |
|---|---|---|
| `CTL_NET, PF_ROUTE, 0, af, NET_RT_IFLIST` | done | `RTM_IFINFO` 112 bytes, `RTM_NEWADDR`; checked by `rtdump` and by Apple's `getifaddrs`; `lo0` is not index 1 (FreeBSD numbers the interfaces in its own order) |
| `NET_RT_IFLIST2` | done | `RTM_IFINFO2` 160 bytes with `if_data64`, `RTM_NEWMADDR2` (gateway, interface, group); `ifm_snd_maxlen` guessed from the type (loop 256, Ethernet 128), `snd_len`, `snd_drops`, `timer` are 0 |
| `NET_RT_DUMP`, `NET_RT_DUMP2`, `NET_RT_FLAGS` (with `RTF_LLINFO` for the ARP table) | partial | `RTAX_IFA` added; flags synthesised (`CLONING`, `PRCLONING`, `GLOBAL`); `rtm_use`, `expire` copied from FreeBSD's; no `RTF_WASCLONED` host routes (FreeBSD keeps ARP / ND in its own tables); `RTM_GET2` has refcnt 0 |
| `NET_RT_STAT`, `NET_RT_TRASH` | partial | an empty answer |
| `CTL_NET, PF_LINK, NETLINK_GENERIC`: `IFMIB_SYSTEM/IFCOUNT`, `IFMIB_IFDATA/GENERAL`, `IFMIB_IFALLDATA`, `IFDATA_SUPPLEMENTAL` | done / partial | general data as `ifmibdata` of XNU (180 bytes, `if_data64`); supplemental (extended counters) is all zeros |
| other `net.*` by name (`sysctlbyname`, `sysctlnametomib` with `net.` names) | partial | the name goes to FreeBSD's tree (a registry makes a number `{111, n}` of it); integers and strings have the same shape, structures do not |
| `net.inet.ip.stats`, `tcp.stats`, `udp.stats`, `icmp.stats`, `ip6.stats`, pcblists (`netstat -s`, `netstat -an`) | not | the structures differ in size and members (`netstat -s -p ip`: ENOMEM) |

### ioctl on sockets, group `i` (`net_xnu_ioctl.c`)
| request | state |
|---|---|
| `SIOCGIFFLAGS`, `SIOCSIFFLAGS`, `SIOCGIFMETRIC`, `SIOCSIFMETRIC`, `SIOCGIFMTU`, `SIOCSIFMTU`, `SIOCGIFDEVMTU` | done |
| `SIOCGIFADDR`, `DSTADDR`, `BRDADDR`, `NETMASK` (IPv4, mask cut as XNU does), `SIOCSIFNETMASK`, `SIOCSIFBRDADDR`, `SIOCDIFADDR` | done |
| `SIOCAIFADDR` (IPv4 alias) | done (not run against a Mac) |
| `SIOCGIFCONF` | done |
| `SIOCGIFMEDIA`, `SIOCGIFXMEDIA` | partial: type Ethernet, subtype always autoselect, duplex and `flow-control` from the active media; `SIOCSIFMEDIA` not |
| `SIOCGIFCAP`, `SIOCSIFCAP` | done (the capability bits are XNU's: `IFCAP_RXCSUM` 1, `TXCSUM` 2, `VLAN_MTU` 4 ...; loopback answers 0x1203 as the Mac) |
| `SIOCGIFLLADDR`, `SIOCGIFTYPE`, `SIOCGIFFUNCTIONALTYPE`, `SIOCGIFEFLAGS`, and the 50 other read-only requests of `ioprobe` | done / measured: the table answers what the Mac answers (66 of 70 identical to the Mac on `en0`; the others differ by MAC address, capabilities of the NIC, IPv6 statistics) |
| `SIOCGIFAFLAG_IN6`, `SIOCGIFALIFETIME_IN6`, `SIOCGIFSTAT_IN6`, `SIOCGIFSTAT_ICMP6`, `SIOCGIFINFO_IN6` | partial: FreeBSD's ioctl with FreeBSD's structure, flags renumbered (`ND6_IFF_DAD` 0x200 = not `NO_DAD`); `SIOCGIFSTAT_IN6` counters are 0 where FreeBSD keeps none |
| `SIOCIFCREATE`, `SIOCIFCREATE2`, `SIOCIFDESTROY` | done (clone names are FreeBSD's: `lo`, `gif`, `stf`, `bridge`, `vlan`; `bond` is `lagg` there: not mapped) |
| `SIOCAIFADDR_IN6`, `SIOCDIFADDR_IN6`, `SIOCSIFADDR*`, `SIOCSIFLLADDR`, `SIOCSIFMEDIA`, `SIOCSIFINFO_FLAGS`, `ADDMULTI/DELMULTI`, bond / vlan / bridge drivers (`SIOCSDRVSPEC`), `SIOCGIFSTATUS`, agents, NAT64, CLAT46, link parameters, queue stats | not (unknown requests answer `EOPNOTSUPP` 102; `SIOCGIFCLAT46ADDR` and `SIOCGIFNAT64PREFIX` answer `ENOENT` like the Mac; `kern.darwinator.net_trace=1` logs each) |
| group `s` (`SIOCATMARK`...), `e` (event sockets) | `e`: done (below); `s`: FreeBSD's |

### socket options (`net_xnu_sockopt.c`)
`SOL_SOCKET`: the numbers up to `SO_TYPE` are the same; `SO_NOSIGPIPE`, `SO_LINGER_SEC`, `SO_NREAD`, `SO_NWRITE` mapped; every other option that only XNU has (traffic class, defunct, restrictions, `SO_RECV_ANYIF` ...) is accepted by setsockopt and reads as 0.  `IPPROTO_IP`: `IP_RECVTTL`, `IP_RECVTOS`, `IP_DONTFRAG` renumbered (earlier work), `IP_BOUND_IF` real (interface scope), `IP_PKTINFO` accepted.  `IPPROTO_IPV6`: `RECVPKTINFO` (61 -> 36), `RECVTCLASS` (35 -> 57), `TCLASS` (36 -> 61); `IPV6_BOUND_IF` real (interface scope).  `IPPROTO_TCP`: `NODELAY`, `MAXSEG`, `NOPUSH`, `NOOPT` same; `TCP_KEEPALIVE` (0x10) -> `KEEPIDLE`, `KEEPINTVL`, `KEEPCNT`; the rest (0x105 `FASTOPEN`, 0x106 `CONNECTION_INFO` ...) accepted and ignored.  **Not done:** `TCP_CONNECTION_INFO` data, `SO_NET_SERVICE_TYPE` effects, control messages of `IPV6_RECVPKTINFO` (their numbers differ too), IPv6 `cmsg` renumbering, `SO_TRAFFIC_CLASS` as a control message.

### PF_ROUTE socket (`net_xnu_rtsock.c`)
The socket is FreeBSD's; its `read` and `write` are replaced.  Write: XNU `rt_msghdr` (92 bytes) -> FreeBSD's (152), sockaddrs padded to 8, AF 30 -> 28, the scope moved out of link-local addresses, XNU-only flags dropped.  Read: FreeBSD's replies and notifications (`RTM_ADD/DELETE/CHANGE/GET/LOSING/REDIRECT/MISS/LOCK/RESOLVE`, `RTM_IFINFO`, `RTM_NEWADDR`, `RTM_DELADDR`) -> XNU's.  `RTM_IFANNOUNCE` and `RTM_NEWMADDR` are dropped (on XNU they are kernel events).  **Done and run with Apple's `route`:** get, add, delete (IPv4 and IPv6).  Scoped routes: see "Interface-scoped routes".  **Not done:** `RTM_CHANGE` of gateways with `RTA_IFP`/`IFA` hints, `recvmsg` / `sendmsg` / `sendto` on this socket (only `read` and `write`), `RTM_GET_EXT`, `RTM_GET_SILENT`, `SO_USELOOPBACK` semantics.

### Interface-scoped routes (`net_xnu_scope.c`)
XNU keeps routes that only a lookup scoped to one interface sees (`RTF_IFSCOPE`, `rtm_index`; netstat flag `I`).  FreeBSD has no such thing but has several routing tables, so **each scoped interface gets its own FIB** (`net.fibs` grows by one at first use; the administrator's tables are not touched).  The table holds the interface's connected routes (copies that follow address and link changes), the scoped routes that programs add, and a hidden copy (`RTF_PROTO3`) of the unscoped default while that goes through the interface, so that the primary interface works when bound, as on XNU.  Routing messages with `RTF_IFSCOPE` (add, change, delete, get) are answered on the XNU routing sockets; `NET_RT_DUMP` / `DUMP2` list the scoped routes; `IP_BOUND_IF` / `IPV6_BOUND_IF` set the socket's FIB.  Checked with Apple's `route -ifscope`, `netstat -rn` (`UGScIg`) and `ping -b en0` on a private VM, and `tests/c/netscope.c` in CI.  Differences: connected routes of an interface are not listed as scoped entries (macOS lists some, `UCSI`); a socket that is not bound never uses a scoped route; FreeBSD's own tools see the tables with `netstat -rn -F N`; `net.fibs` cannot shrink, so a module reload leaves empty tables behind.

### NECP paths (`syscalls_necp.c`)
The clients belong to the `necp_open` descriptor.  A result comes from the routing tables (unscoped first, then each allowed interface's scoped table and subnets), with the parameters bound interface, required functional type, prohibited interface and type.  The descriptor is readable (poll, `EVFILT_READ`) while a result is unread; results are built again when routes, addresses or links change; `COPY_UPDATED_RESULT` with an id of zeros takes any unread client (`necp_client.c`: `necp_fd_poll`, `necp_client_copy`).  **Not done:** policy sessions (`necp_session_*`, `necp.c`), network agents (registration needs the `netagent` kernel control), nexus, observer descriptors, most result TLVs (gateway, local endpoint, interface time delta), a comparison of result bytes with a Mac.

### PF_SYSTEM (`net_xnu_kev.c`)
`socket(32, SOCK_RAW, SYSPROTO_EVENT)`: **done** for `KEV_NETWORK_CLASS`: `KEV_DL_IF_ATTACHED / IF_DETACHING / IF_DETACHED / LINK_ON / LINK_OFF / SIFFLAGS`, `KEV_INET_NEW_ADDR / ADDR_DELETED` (52-byte `kev_in_data`), `KEV_INET6_NEW_USER_ADDR / NEW_LL_ADDR / ADDR_DELETED` (168-byte `kev_in6_data`), from FreeBSD's eventhandlers (`ifnet_arrival_event`, `ifnet_departure_event`, `ifnet_link_event`, `ifnet_event`, `ifaddr_event_ext`).  `SIOCSKEVFILT`, `SIOCGKEVFILT`, `SIOCGKEVID`, `FIONBIO`, `FIONREAD`, `poll`, `kqueue` (EVFILT_READ), `read`, `recv`, `recvfrom`, `recvmsg` work.  The sizes match `layout.mac.txt` (header 24 + data).  **Not done:** `KEV_DL_SIFMTU/SIFMEDIA/ADDMULTI/DELMULTI/LINK_QUALITY_METRIC_CHANGED/...`, `KEV_INET_CHANGED_ADDR`, `SIFDSTADDR/BRDADDR/NETMASK`, `KEV_INET6_DEFROUTER`, `ARPCOLLISION`, `KEV_NETPOLICY`, `KEV_SYSTEM_CLASS` (`KEV_CTL_*`, `KEV_SOCKET_*`), vendor lookup (`SIOCGKEVVENDOR`), posting from user space.  `SYSPROTO_CONTROL` (`com.apple.net.utun_control`, `com.apple.net.necp_control`, `com.apple.network.statistics`, `CTLIOCGINFO`) is **not** done: `socket(PF_SYSTEM, SOCK_DGRAM, 2)` answers `EPROTONOSUPPORT`.
Note: before this work `socket(32, ...)` reached FreeBSD's `AF_NETGRAPH` (also 32), which has the same protocol numbers.

### Not translated at all
BPF (`/dev/bpf*`: `BIOCGDLT`, `BIOCSETIF`, struct sizes of `bpf_hdr`: `tcpdump`, DHCP clients), `arp` and `ndp` tools (`SIOCGNBRINFO_IN6`, the `RTF_LLINFO` route messages for single entries), `pf` (`/dev/pf`, `DIOC*`: different ioctl layer), IPsec (`PF_KEY`), `AF_NDRV`, the interface names (see below), `getsockopt(TCP_CONNECTION_INFO)`, `net.inet.*.stats`, `utun`.

## Interface names (decided by the owner 2026-12-23: en0 from the moment the interface appears, in the kernel)

`src/net_xnu_names.c`: darwinator hooks `ifnet_arrival_event` and renames every Ethernet-type interface of a real kind (and the `wlan` clones: Wi-Fi) with FreeBSD's own `if_rename()` to `en<N>`, N the lowest free number; virtual kinds keep their names (`lo`, `bridge`, `vlan`, `lagg`, `tap`, `epair`, `gif`, `stf` ...).  When the module loads after the interfaces exist, the existing ones are renamed once at load: wired first, Wi-Fi after them, each in FreeBSD's attach order.  That is how macOS numbers them (measured on the Mac VM: the one built-in Ethernet is `en0`, `IOBuiltin` yes, `IOPrimaryInterface` yes; macOS gives the BSD prefix `en` and the lowest free unit in `IONetworkStack`, boot order for the built-in ones, arrival order for USB adapters; Wi-Fi on a laptop is `en0` because there is no built-in Ethernet).  `kern.darwinator.if_names=0` turns it off.  Checked on the private VM: `vtnet0` became `en0` at module load, Apple's `ifconfig en0`, `netstat -rn` (`default 10.0.2.2 UGScg en0`) and the IOKit registry show `en0`; native FreeBSD tools see `en0` too (rc `ifconfig_DEFAULT` is name-free; the Wi-Fi script and Control Center were changed to find the card by its parent interface, not by the `wlan` prefix).  **Not done:** persistence by MAC address (`NetworkInterfaces.plist`: a NIC keeps its name across boots whatever the attach order; Apple's InterfaceNamer asks `IONetworkStack` for names), the Wi-Fi-before-Ethernet order of a laptop (here: wired first), a rename that `devd`-started DHCP configuration for the old name would miss (rc is to be replaced by launchd).

## IOKit registry nodes of the interfaces (`net_xnu_ioreg.c`, `mach_ipc.c`)

The registry now has `IONetworkStack` (below `IOResources`) and, for each Ethernet interface, an `IOEthernetController` with an `IOEthernetInterface` named like the interface.  Properties as the Mac's `en0` (compared with `ioreg -r -c IOEthernetInterface -l` on the Mac VM): `BSD Name`, `IOInterfaceNamePrefix`, `IOInterfaceType` 6, `IOInterfaceUnit`, `IOPrimaryInterface`, `IOBuiltin`, `IOMACAddress`, `IOLocation`, `IOMaxTransferUnit`, `IOInterfaceFlags`, `IOInterfaceState`, `IOControllerEnabled`, `IOLinkActiveCount`, `IOMediaAddressLength`, `IOMediaHeaderLength`; matching by class and by BSD name.  **Not done:** `IONetworkStackUserClient` (the methods InterfaceNamer calls to register interfaces), first-match / interest notifications when an interface arrives or goes (the kernel events of `net_xnu_kev.c` are the source), `IORequiredPacketFilters`, `IOMulticastAddressList`, `IONetworkData` statistics, the `IORegistryEntryGetName` family that `ioreg` needs for its tree (pre-existing: `ioreg` fails on every node, also on `IOSurfaceRoot`).

## Differences that are known and left

* Interface indices: FreeBSD numbers by creation (vtnet0 = 1, lo0 = 2), macOS has `lo0` = 1.
* `ifm_snd_maxlen`, `ifi_baudrate` (a 64 bit value of FreeBSD cut to 32 bits in `if_data`), `ifi_hdrlen` of VLAN-capable NICs (18) differ from the Mac's virtual NIC (14).
* No IPv6 on `vtnet0` by default: FreeBSD's `IFDISABLED` flag (`nd6 options=209<PERFORMNUD,IFDISABLED,DAD>`), the Mac has a link-local address on `en0` from the start (`secured`).  This is configuration, not translation.
* The order of the addresses in `getifaddrs` follows FreeBSD's address list (the Mac prints IPv4 before IPv6 on `lo0`).
* `kern.darwinator.net_trace=1` prints the first Darwin interface request that is not translated; `=2` all.
* Found on the way: `select()` read Darwin's `struct timeval` (32 bit `tv_usec` plus 4 bytes of padding that are not zero) as FreeBSD's 64 bit one and failed with `EINVAL`, so every program that computes a time-out (Apple's `ping`: "`n < 0`: must be EINTR, continue") spun; fixed.  `kernel_sysctl()` (unlike `userland_sysctl`) does not set the vnet: a routing sysctl from a Darwin thread was a NULL dereference (panic) until the call was wrapped in `CURVNET_SET`.

## How to run

`tests/run.sh` (CI, FreeBSD 14.5 amd64 and arm64) runs `tests/c/netxnu.c`.  The comparison with Apple's programs needs the Mac files and is run by hand on a private VM: `tests/net/vm-reload.sh` (stops the Mach-O programs, loads the module, starts launchd), `tests/net/vm-smoke.sh DIR` (every Apple tool of the table above), `rtdump`, `ioprobe`, `kevdump` built on the Mac (`tests/net/*.c`) and compared with `tests/net/golden/`.
