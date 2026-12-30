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

**Step 1 is done** (2026-12-30, CFNetwork main): Apple released CFNetwork 129.20 under APSL 2.0 (apple-oss-distributions/CFNetwork), so the step starts from
Apple's source.  CFStream socket streams, CFHost, CFNetService, CFHTTPMessage and authentication are built from it; the proxy functions, which that release
does not have, are written from what macOS 26.7.2 does; PAC files run on JavaScriptCore.  It builds on FreeBSD without a Mac, and CI compares it with
macOS 26 section by section (constants, message, auth, host, service, stream, tls, proxy): no difference.  418 of the 953 names are defined, so it does not
replace the cache's framework yet.

**The pearOS failures of step 1 were the test image's, except one kernel bug** (2026-12-30).  The run used an image of 2026-12-19; on that image, with
today's darwinator.ko, securityd, trustd, configd and mdnsd, every section equals the Mac's output except the reachability flags of `CFHost`, which need
`com.apple.dnssd.service` (with the image's `com.apple.mDNSResponder` job the SCNetworkReachability callback gives the Mac's 0x30002).

| seen | cause | owner |
|---|---|---|
| TLS `-9808` with certificate validation | no `securityd`: `SecTrustCopyPublicKey` goes through CDSA, whose module directory asks `com.apple.SecurityServer` | image (iso builds securityd now) |
| the cache's CFNetwork hangs in TLS | gone with securityd, trustd and mdnsd running | image |
| empty proxy dictionary, zero reachability flags | no configd; and configd died: `setsockopt(SO_RCVBUF)` on the kernel event socket answered `ENOTSOCK`, KernelEventMonitor gave up and configd then dispatched to a NULL queue | **darwinator** (fixed, main 743b421) |
| a refused loopback connect reported by the open call | gone with today's darwinator.ko | darwinator |

`securityd` and the other daemons need the Mac's sandbox profiles (`/System/Library/Sandbox/Profiles`, `macdeps/system-resources.sh`).

**Steps 2 and 3, first part** (2026-12-30, CFNetwork `framework/src/URL`, our Objective-C): NSURLRequest and NSURLResponse, NSHTTPCookie and its storage,
NSCachedURLResponse and NSURLCache, NSURLSession over HTTP/1.1.  `framework/test/run-url.sh` builds the classes under other names next to the system's and
runs both against the same local server: the nine sections are equal, and cookies and cache written by one are read the same by the other.  The framework now
defines 468 of the 953 names.  Recorded formats (macOS 26.7.2):

| store | where | layout |
|---|---|---|
| cookies | `~/Library/HTTPStorages/<bundle id or program>.binarycookies` | `cook`, page table, one page a domain, checksum, then a property list with the accept policy |
| cache | `~/Library/Caches/<program>/Cache.db` (SQLite, `user_version` 203), large bodies in `fsCachedData/` | `cfurl_cache_response`, `_blob_data` (request and response as binary property lists), `_receiver_data` |

Not done: HTTP/2, connection reuse, authentication challenges and credential storage, background sessions, streamed bodies, WebSocket, NSURLConnection,
NSURLProtocol.  Not tested: TLS through NSURLSession (the test server speaks plain HTTP), and the classes on pearOS (they build on FreeBSD, run only on the Mac).
Estimate: months.
