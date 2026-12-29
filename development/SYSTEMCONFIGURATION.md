# SystemConfiguration.framework

Built from Apple's open source (configd-1405.120.5, APSL 2.0, unmodified) by `framework/build.sh` of the
[SystemConfiguration](https://github.com/pearOS-bsd/SystemConfiguration) repository, on FreeBSD.  The daemon is in [CONFIGD.md](CONFIGD.md).

## State

* All 1125 exports of macOS 26.7.2 are defined.  Added by us: constants the open source names but lacks, the retired `VPNConfiguration*` / `VPNTunnel*`
  entry points (they answer as Apple's do), and the default computer and local host names of macOS 26 (from the disassembly).
* On the Mac, one program run with Apple's framework and with ours (errors, constants, keys, dynamic store, preferences, network configuration,
  reachability, connections, VPN) and 16 `scutil` / `networksetup` commands give the same output, as a user and as root.
* On pearOS (a private VM of the `dv26.iso` desktop, our `configd` under a private launchd for the store tests) the same program gives the same output.
  The sections for preferences, network configuration and connections stop with **both** frameworks (the program waits for a Mach reply until the timeout):
  open, not specific to our framework.  System Settings starts with our framework on the logged-in desktop.
* In the image: `/usr/local/lib/pear-systemconfiguration`, switch `wsbsd_systemconfiguration` in `pearos.conf` (`own` by default, `mac` for the cache's),
  with the `DYLD_FRAMEWORK_PATH` mechanism of [SECURITY-FRAMEWORK.md](SECURITY-FRAMEWORK.md).  No image has been built with it yet.

## Not built

The `SCHelper` tool (privileged writes of preferences by non-root programs) and the `get-network-info` / `get-mobility-info` scripts.

## CFNetwork: measurement and plan

Measured on macOS 26.7.2 (`dyld_info -all_dyld_cache -imports`, `dyld_info -exports`; names looked up with `dlsym` are not counted):

| | names |
|---|---|
| exported by CFNetwork | 953 |
| imported by other images of the dyld cache (131 images) | 521, of them 39 Objective-C classes |
| imported by Foundation | 134 |
| imported by Network.framework | 123 |
| imported by the applications (Music, TV; Finder, Maps and Podcasts 2 each) | 95 |

A framework can replace the cache's only when every name the other images bind is there, so the minimum is the 521 names with real behaviour.
There is no current open source.  Proposed order, each step proven by a differential program on the Mac before the next:

1. Plain C layer: CFStream / socket streams, CFHost, CFNetService (over mDNSResponder), proxy settings (over SystemConfiguration), CFHTTPMessage.
2. Loading types and stores: NSURLRequest / Response, cookies, credentials, cache, with Apple's file formats (`Cookies.binarycookies`, `Cache.db`).
3. NSURLSession / NSURLConnection / NSURLProtocol: HTTP/1.1, then HTTP/2 (nghttp2, MIT), TLS through Security.
4. The private interface Foundation, Network and WebKit use (`_CFURL*`, `_CFHTTP*`, `_CFNetwork*`): read from the disassembly (zword); largest risk.

To check first: old Apple releases of CFNetwork (APSL, about version 129) for step 1, and swift-corelibs-foundation (Apache 2.0) for step 3.
Estimate: months.
