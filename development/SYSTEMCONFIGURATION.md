# SystemConfiguration.framework

Built from Apple's open source (configd-1405.120.5, APSL 2.0, unmodified) by `framework/build.sh` of the
[SystemConfiguration](https://github.com/pearOS-bsd/SystemConfiguration) repository, on FreeBSD.  The daemon is in [CONFIGD.md](CONFIGD.md).

## State

* All 1125 exports of macOS 26.7.2 are defined.  Added by us: constants the open source names but lacks, the retired `VPNConfiguration*` / `VPNTunnel*`
  entry points (they answer as Apple's do), and the default computer and local host names of macOS 26 (from the disassembly).
* On the Mac, one program run with Apple's framework and with ours (errors, constants, keys, dynamic store, preferences, network configuration,
  reachability, connections, VPN) and 16 `scutil` / `networksetup` commands give the same output, as a user and as root.
* On pearOS (2026-12-31, private VM of the `dv26.iso` desktop with that day's darwinator.ko, our `configd`): `store`, `prefs`, `network`, `reachability` and
  `connection` finish and give the same output with Apple's framework and with ours.  `SCHelper`: an ordinary user writes a root-owned preferences file and is
  refused for a file outside the entitlement, with Apple's client and with ours, as on the Mac.
* `SCHelper` (`Versions/A/Helpers`, job `com.apple.SCHelper.plist`), `get-network-info` (built on macOS by `framework/get-network-info.sh`: Swift) and
  `get-mobility-info` are part of the framework bundle.
* In the image: `/usr/local/lib/pear-systemconfiguration`, switch `wsbsd_systemconfiguration` in `pearos.conf` (`own` by default, `mac` for the cache's),
  with the `DYLD_FRAMEWORK_PATH` mechanism of [SECURITY-FRAMEWORK.md](SECURITY-FRAMEWORK.md).  No image has been built with it yet.

## Why programs waited for ever (fixed 2026-12-31)

| seen | cause |
|---|---|
| `SCNetworkConnection` never returns | the `configd` job declared `com.apple.SystemConfiguration.PPPController` (and three more names) with no plug-in behind them: launchd keeps the messages queued.  The names are no longer declared; the call answers as on the Mac (status -1) |
| preferences and network calls never return | with the darwinator.ko of the dv26 image `configd` crashed in a loop (kernel event socket, fixed in darwinator 743b421) |

## Not built

The plug-ins of other Apple projects whose names the job therefore leaves out: PPPController (project `ppp`), EAPOLController (`eap8021x`) and the captive
network support.  VPN, PPP and 802.1X do not work.

Test images older than the current `wsbsd_macdeps` keep FreeBSD ELF libraries at framework paths: there a program run with `DYLD_FRAMEWORK_PATH` does not load
CoreFoundation until they are moved away (`hide_elf`).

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
defines 474 of the 953 names.  Recorded formats (macOS 26.7.2):

| store | where | layout |
|---|---|---|
| cookies | `~/Library/HTTPStorages/<bundle id or program>.binarycookies` | `cook`, page table, one page a domain, checksum, then a property list with the accept policy |
| cache | `~/Library/Caches/<program>/Cache.db` (SQLite, `user_version` 203), large bodies in `fsCachedData/` | `cfurl_cache_response`, `_blob_data` (request and response as binary property lists), `_receiver_data` |

**Server certificates and proxies** (2026-12-31, CFNetwork main): the test has `tls` and `proxy` sections with its own HTTPS server (a certificate nobody
trusts), HTTP proxy (absolute URI and CONNECT) and SOCKS 5 proxy; they are equal to macOS 26.7.2 in CI.  What the Mac does, now done:

| case | behaviour |
|---|---|
| server certificate | the session delegate's `didReceiveChallenge` first, else the task's; asked also for tasks with a completion handler |
| dispositions | use a trust credential: go on; default and reject: system trust; cancel: -999 |
| untrusted certificate | `NSURLErrorDomain` -1202 with trust, chain, stream domain 3; stream code -9814 expired, -9843 host name, -9807 else (the Mac says -9813 for some certificates, with identical SecTrust answers; the rule is not known) |
| HTTP proxy not reachable | `kCFErrorDomainCFNetwork` 306, stream 4/-2094, no URL and no text |
| HTTPS proxy not reachable or CONNECT refused | the same with 310, -2096 |
| CONNECT headers | Host without port, Connection and Proxy-Connection keep-alive, no User-Agent |
| SOCKS | SOCKS 5 with the host name (not an address) |

**On pearOS** (dv26 test image with securityd, trustd and today's darwinator.ko; `framework/test/run-url-remote.sh`): our classes with our streams give the
Mac's output in every section; the only differences are error texts that Foundation formats.  The image's own (Apple's) CFNetwork fails HTTPS through a proxy
and SOCKS there.

Passwords and client certificates (2026-12-31, CFNetwork cfb10fc; `urltest` sections `auth` and `cert`, 353 and 120 lines, no difference):

| case | macOS 26.7.2 |
|---|---|
| 401 | task delegate only (never the session's method); Digest preferred over Basic; refusing a method offers the next one |
| no usable password, default handling, refused | the request is sent once more without a password and that answer is handed to the program |
| wrong password | asked again with `previousFailureCount` and the last credential proposed |
| password that worked | sent without being asked to the same folder and below |
| `user:password@` in the URL | used without a question, becomes the default credential |
| 407 on CONNECT | challenge with a proxy protection space (port and type of the proxy, no realm) |
| 407 on plain HTTP | no challenge: the program gets the 407 |
| ephemeral session | its own credential storage |
| client certificate asked | session method (else task), `ClientCertificate`, no distinguished names |
| no certificate and the server wants one | one more connection and question, then -1200 (stream 3/-9824) |

This found a bug of the earlier port: CFHTTPAuthentication lost the realm of every challenge (`_CFCapitalizeHeader` no longer capitalised parameter names).

HTTP/2 (2026-12-31; `urltest` section `h2`, 161 lines, no difference; server: the Python package `h2`):

| case | macOS 26.7.2 |
|---|---|
| https | ALPN offers `h2`, `http/1.1` |
| requests to one server | one connection per session, also when several start at once; through a proxy the same |
| request headers | `priority: u=3, i`; `Host` becomes `:authority`; connection headers are dropped |
| RST_STREAM from the server | -1005, stream domain POSIX 57; the connection stays |
| GOAWAY that did not take the request | tried on new connections (9 in all), then -1005, stream 4/-4 |
| connection closed by the server while unused | the next request opens a new one |

nghttp2 does the framing (`/usr/lib/libapple_nghttp2.dylib`, built by `thirdparty/cache-libs`, as Apple's CFNetwork links it).

On pearOS (image dv26, trustd and securityd running) our classes with our streams give the Mac's output in session, tls, proxy, auth, cert and h2 (only error
texts that Foundation formats differ; `connection` was run the same way, with the same result).  Before this day the streams in that test were in fact the image's own: CFStreamCreatePairWithSocketToHost is
CoreFoundation's; NSURLSession now makes them through CFHost.

NSURLConnection (CFNetwork ee5f8f1; `urltest` section `connection`, 203 lines, no difference) is on top of NSURLSession:

| case | macOS 26.7.2 |
|---|---|
| delegate | on the run loop of the starting thread, or on the delegate queue |
| `willSendRequest` | before the first request too (no redirect response); returning nil for a redirect makes the redirect the answer |
| `willCacheResponse` | offered for every 200 answer to a GET |
| authentication | modern or legacy methods; with neither the program gets the 401; cancel is -1012 |
| synchronous / asynchronous class methods, password wanted | -1012 with no response, the body still returned |
| errors | without the task keys of NSURLSession |

The second part of URL loading (2026-12-31, CFNetwork branch `feat/url-loading`; `urltest` sections `protocol`, `local`, `reuse`, `stream`, `download`,
`keychain`, `keyread`, `tls13`; run on the Mac VM with our C layer under our classes):

| case | macOS 26.7.2 |
|---|---|
| NSURLProtocol | classes of the configuration first, registered ones for the shared session and NSURLConnection; `data:`, `file:`, `about:` are classes of this kind |
| `file:` errors | -1100 missing, -1101 a folder, -1102 not readable |
| name suggested for a load without one | `Unknown`, no extension (macOS 27 adds one) |
| HTTP/1.1 | connections kept and shared, six to a server; only GET and HEAD are sent again when a kept one had gone |
| body to a delegate | as it arrives; a compressed body of known length comes whole |
| NSURLDownload | begin, willSendRequest, response, decideDestination, didCreateDestination, data, finish; a taken name gets `-1`; 404 and 401 fail with -1100 |
| permanent passwords | internet passwords in the keychain (server, port, protocol, realm as security domain, comment `default`); read by the Apple classes and back |
| shared storage | the only user of a space is its default; `allCredentials` leaves synchronizable passwords out |
| TLS | 1.2 and 1.3; `TLSMinimumSupportedProtocolVersion` and the maximum are honoured, a mismatch is -1200 |

TLS 1.3: SecureTransport ends at 1.2, so NSURLSession speaks TLS with LibreSSL (`/usr/lib/libssl.48.dylib`, a library of macOS) over the CF streams and
checks the certificate with SecTrust.  A server that asks for a client certificate is spoken to by the streams again (TLS 1.2 only).  The CFStream API stays
at 1.2, as on the Mac.

The third part (2026-12-31/2027-01-01; `cfnettest` section `cfhttp`, `urltest` sections `netservice`, `nshost`, `private`):
`CFReadStreamCreateForHTTPRequest` and the stream behind it are Apple's `CFHTTPStream.c` and `CFHTTPFilter.c` (CFNetwork 129.20); `NSHost`,
`NSNetService` and `NSNetServiceBrowser` are ours over CFHost and CFNetService; 529 of 953 names.

| case | macOS 26.7.2 |
|---|---|
| NSNetService | the TXT record a monitor sees is reported once per change, and the resolve is reported again with it; `addresses` of an unresolved service is an empty array |
| NSHost | loopback addresses come last; `localizedName` only for `currentHost` |
| shared credential storage | synchronizable passwords held in memory are not listed either |
| `_CFNetServiceCreateFromServiceName` / `URL` | port -1; an empty domain becomes `.` |
| HTTP/1.1, pearOS test | a 204 that names a body length ends the connection, so the late bytes are not read as the next answer |

### On pearOS (2027-01-01, image dv26, private VM; securityd, trustd, configd and mDNSResponder started, today's darwinator.ko of 2026-12-31)

`framework/test/run-url-remote.sh` with all sections and `run.sh` (`cfnettest`) run there.  Against the Mac's lines, with `URLTEST_POKE` (see the run loop
below): every `urltest` section equal except the ones in the table; `cfnettest` equal except `open` of a refused connect (`stream`) and the empty system
proxy dictionary (`proxy`, the test system has no network preferences).

| difference | cause | owner |
|---|---|---|
| client certificates -9808 (`cert`) | the test system's daemons were not running in that session: with securityd and trustd started by the stack, no difference | test setup |
| one proxy password case timed out (`auth`) | a refused CONNECT leaves the CF socket stream halted but "readable" and "writable"; `CFNLink` read it before looking at the CONNECT answer and blocked | CFNetwork, fixed |
| `connection` and `download` hung | `CFRunLoopRunInMode` with only its time-out to wait for sometimes never returns (reproducer `framework/test/runloop_stall.c`; macOS: 3000 of 3000 passes return). Dispatch timers, `mk_timer` and port sets work when tested alone | **open: darwinator or libdispatch; affects every program** |
| `open 0 0` for a refused connect (`stream`) | FreeBSD refused a non-blocking loopback connect inside `connect()` (211 of 2000); XNU answers `EINPROGRESS` (2000 of 2000) | darwinator, fixed (main; verified on that VM: 2000 of 2000) |
| `keychain`, `keyread`: `SecItemAdd` -60008 | no authd and no secd on that test system | test setup |
| `nshost` | names listed without any interface address; `localizedName` without a computer name is the host name | CFNetwork, fixed |

Not run on pearOS: `netservice`.

### Resume data of download tasks

`cancelByProducingResumeData:`, the error's `NSURLSessionDownloadTaskResumeData` after a lost connection, and `downloadTaskWithResumeData:` (urltest
section `resume`, six server behaviours, equal to macOS).  The data is macOS's: a keyed archive (`NSKeyedArchiveRootObjectKey`, the literal text) of a
dictionary with `NSURLSessionDownloadURL`, `...ResumeBytesReceived`, `...ResumeCurrentRequest`, `...OriginalRequest`, `...ResumeResponse`,
`...EntityTag`, `...ServerDownloadDate`, `...InfoTempFileName` (a name in the temporary directory), `...InfoVersion` 6.  Not the same: the request and
response objects inside use our own coding, so data made by Apple's CFNetwork is not read by ours, nor ours by Apple's.  Not run on pearOS yet.

### What still blocks CFNetwork from being the default

State of 2027-01-01 (CFNetwork main 86aa403, macOS 26.7.2 as the reference):

1. Names: 649 of 953 exports are defined; of the 572 names other images of the shared cache import, 97 are not: the HTTP server (`__CFHTTPServer*`),
   `__CFHTTPAuthentication*` (Network), the CFURLProtocol C interface, some CFURLCredential / CFURLResponse calls, NSURLSessionStreamTask, NSGZipDecoder,
   AVAssetDownload*, the task-info and XPC classes, FTP streams, diagnostics.
2. Background sessions (nsurlsessiond), NSURLSessionStreamTask, Brotli, NTLM, Negotiate and HTTP/3 are not there.
3. `NSURLRequest` and `NSURLResponse` are not archived in Apple's coding (caches of other programs).
4. A root without Apple's shared cache: see below.

### On a root without Apple's shared cache (2027-01-01)

`NSURLSession` fetches HTTPS (TLS 1.2 and 1.3, server trust challenge) on the reef lab root with `kern.darwinator.use_cache=0`, with pearOS'
CFNetwork, Security, SystemConfiguration, libcoretls and the Swift overlay build of Foundation.  The Swift overlay's string functions run too.
It needed lab stand-ins that are not in any repository, so this is **not** a working product yet:

1. Security.framework links libraries that only Apple's cache has (libCoreEntitlements, libMobileGestalt, libmis, libboringssl, PCSC and others,
   about 50 names) and `libcrypto.44`; SystemConfiguration and CFNetwork have IOKit, Network (`nw_*`) and `dns_async_*` names nothing provides.
   The lab used a library that logs each call and returns 0, and a copy of `libcrypto.46` under the other name.
2. Foundation does not re-export CFNetwork (`tools/build.py --apple-reexports` is off), so a program built against Apple's SDK does not find
   `NSURLSession` in Foundation.  The test program was linked with a flat namespace.
3. Reef's SystemConfiguration fails every connection (its reachability callback fires and CFNetwork ends the stream with `ENOTCONN`): pearOS'
   framework has to be in the root.
4. reef-frameworks' `libobjc.R` crashed at load with a CoreFoundation that defines `NSBlock` (fixed in `shim/libobjc.R.c`).

The image builds the framework (iso `build.sh`) and uses it by default: `wsbsd_cfnetwork="own"` in `pearos.conf`, `"mac"` for the one of the cache.  Checked on
the dv26 image with the framework of CI and the switch set by hand (that image is older than the switch): login window, desktop, TextEdit, Calculator,
System Settings, Mail, Maps, Notes, Calendar, Reminders, Messages, Photos and Music start and have our framework mapped.  No image was built for this.

urltest on pearOS: `protocol` and `download` equal macOS; `connection` differs only in how quote characters are printed.  The stall in
`-[NSRunLoop runMode:beforeDate:]` seen before was the old darwinator module of the test VM, not a fault.
