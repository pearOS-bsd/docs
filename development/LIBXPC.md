# libxpc: our own `/usr/lib/system/libxpc.dylib` (2026-12-15)

Repository: `pearOS-bsd/libxpc`, branch `feat/macho-dylib` (not merged).  Source: ours, written from the public headers and from the
behaviour of Apple's library; Apple's is closed.  Wire protocol and launchd routines: `libxpc/docs/WIRE.md`.

## Goal
Ours must take the place of Apple's on the Mac and nobody notices: same exports (all 800 names of macOS 26.7.2's export list are
exported), same classes (`OS_xpc_*` below libdispatch's `OS_object`; an `XPC_TYPE_*` pointer is the class), same wire.

## Done (measured)
* **Real: 197 of the 800 exported names** (the 603 others exist so that every program binds and answer 0; they are listed in the
  build's `stubs.txt`; `PEAR_XPC_TRACE=1` names the ones a program calls).  The 197 include about 30 class and type symbols.
  Against what programs import (NO-MAC-INVENTORY, measured with the symbol tables): our own programs **87 of 87** real; Apple's programs
  we run from the disk 39 of 39; the 14 applications 21 of 23 (`__xpc_runtime_is_app_sandboxed`,
  `xpc_connection_set_peer_entitlement_exists_requirement` answer 0); everything the cache's libSystem + CoreFoundation + Foundation
  closure imports 129 of 146 (the 17: `xpc_activity_*`, `xpc_bundle_create`/`_get_property`, `xpc_copy_entitlements_data_for_token`,
  `xpc_get_service_identifier_for_token`, `xpc_traverse_serialized_data`, `XPC_ACTIVITY_*` constants, sandbox queries,
  `xpc_connection_copy_invalidation_reason`); all 253 names any cache image imports 132.  A name that is present is not proof of
  behaviour: the test below is the proof.
* Observed on macOS 26.7.3 CI (not guessed): message ids, the value types, the `w00t` handshake, large data as memory entries, large
  messages with the body out of line (size `0x3fbd`), the launchd routines `0xcf`, `0xce`, `0x324`, `0x325`, `0x12d`, the text of
  `xpc_copy_description`, `XPCErrorDescription` strings, capacity of arrays.
* **Test: Apple's library against ours, in place of Apple's** (`DYLD_LIBRARY_PATH`; the check that ours was loaded fails the run
  otherwise), on macOS 26 and 15 (CI `libxpc.dylib on macOS`):
  `xpc_test` (values, pipes, bootstrap errors, connections: 139 checks, output identical to Apple's), the four pairs client/server
  (Apple/Apple, Apple/ours, ours/Apple, ours/ours) over a launchd job, both libraries in one process (large data each way),
  `NSUserDefaults`, `CFPreferences`, `NSXPCConnection`, and Apple's own `defaults`, `plutil`, `curl` (https), `sips`: same output.
* **Under darwinator** (lab VM, the Mac's cache, no launchd there): the same test program bound to a private copy of our library
  (`xpc_test_private`, `libxpc-pear.dylib`) passes all 139 checks, including connections, file descriptors, shared memory, large data
  and Mach ports; Apple's own library there fails two of them (the cancel of a peer is not seen: darwinator does not give it the
  notification it waits for) and `bootstrap_look_up` answers 22 against our 1102.
* Built two ways: macOS with the public SDK, and on FreeBSD from the open headers of `pearOS-bsd/dyld` (no Apple file).  The FreeBSD build, put in place of Apple's on macOS 26, gives
the same output as Apple's in the same tests (CI job `freebsd-on-mac`).

## Known differences (measured, CI `More of Apple's tools`)
19 more Apple tools, each with Apple's libxpc and ours in place: 13 print the same (`sw_vers`, `uname`, `scutil`, `dscl`, `security`,
`notifyutil`, `plutil`, `defaults`, `mdutil`, `pmset`, `networksetup`, `diskutil list`, `date`); `ps -ax` differs only by the processes of
the test itself.  **Different:** `id` (no user or group names), `dscacheutil` (no user), `launchctl list` / `print` (needs
`_xpc_pipe_interface_routine` and `xpc_strerror`, not written), `system_profiler SPSoftwareDataType`.  The first two: libinfo's request to
`com.apple.system.opendirectoryd.libinfo` (a pipe routine, id `0x40000000`, found through launchd routine `0x324`, type 1, flags 8, as Apple's)
is dropped by Apple's opendirectoryd (the answer is the send-once notification, id `0x47`), while Apple's own library gets an answer.  The
request looks the same as Apple's pipe message in the probe; the cause is **not found** (next step: copy Apple's request to opendirectoryd
with a proxy port, `test/probe/wiredump.c launchd` does the plumbing, and diff it with ours).

## Not done
`xpc_activity_*`, `xpc_main` and XPC services, sessions and `xpc_listener`, rich errors, `launch_data_*`, most of `vproc`, serializer
SPI, peer requirements, `xpc_connection_copy_invalidation_reason`; transactions do not tell launchd; `_xpc_runtime_is_app_sandboxed`
answers 0 (no sandbox here).  Not run: on our own libSystem, libobjc and libdispatch (none is in one root yet); on the Mac VM (its
lock was held by another run; the macOS 26.7.3 CI runner stands in).  Under darwinator with the Mac's cache, `DYLD_LIBRARY_PATH`
does not replace the cached libxpc (the dyld there loads Apple's), so the in-place test is on macOS only.
