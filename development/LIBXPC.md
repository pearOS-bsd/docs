# libxpc: our own `/usr/lib/system/libxpc.dylib` (2026-12-15)

Repository: `pearOS-bsd/libxpc`, branch `feat/macho-dylib` (not merged).  Source: ours, written from the public headers and from the
behaviour of Apple's library; Apple's is closed.  Wire protocol and launchd routines: `libxpc/docs/WIRE.md`.

## Goal
Ours must take the place of Apple's on the Mac and nobody notices: same exports (all 800 names of macOS 26.7.2's export list are
exported), same classes (`OS_xpc_*` below libdispatch's `OS_object`; an `XPC_TYPE_*` pointer is the class), same wire.

## Done (measured)
* **Implemented: 157 of 800 exported names** (a name that answers 0 is not counted; `PEAR_XPC_TRACE=1` names the stubs a program calls).
  Of the **87 names our own programs import** (NO-MAC-INVENTORY) all but 4 are real (`__xpc_error_key_description` and the types are
  data; missing real code: `xpc_shmem_create` is real, `_xpc_pipe_routine_reply` is real; the stubs left in that list: none called
  by the programs tested).  The libSystem + CoreFoundation + Foundation closure of the cache imports 146 names: the ones those programs
  call are implemented, the others answer 0.
* Observed on macOS 26.7.3 CI (not guessed): message ids, the value types, the `w00t` handshake, large data as memory entries, large
  messages with the body out of line (size `0x3fbd`), the launchd routines `0xcf`, `0xce`, `0x324`, `0x325`, `0x12d`, the text of
  `xpc_copy_description`, `XPCErrorDescription` strings, capacity of arrays.
* **Test: Apple's library against ours, in place of Apple's** (`DYLD_LIBRARY_PATH`; the check that ours was loaded fails the run
  otherwise), on macOS 26 and 15 (CI `libxpc.dylib on macOS`):
  `xpc_test` (values, pipes, bootstrap errors, connections: 139 checks, output identical to Apple's), the four pairs client/server
  (Apple/Apple, Apple/ours, ours/Apple, ours/ours) over a launchd job, both libraries in one process (large data each way),
  `NSUserDefaults`, `CFPreferences`, `NSXPCConnection`, and Apple's own `defaults`, `plutil`, `curl` (https), `sips`: same output.
* Built two ways: macOS with the public SDK, and on FreeBSD from the open headers of `pearOS-bsd/dyld` (no Apple file).

## Not done
`xpc_activity_*`, `xpc_main` and XPC services, sessions and `xpc_listener`, rich errors, `launch_data_*`, most of `vproc`, serializer
SPI, peer requirements, `xpc_connection_copy_invalidation_reason`; transactions do not tell launchd; `_xpc_runtime_is_app_sandboxed`
answers 0 (no sandbox here).  Not run: under darwinator on our own libSystem (needs libobjc, libdispatch of ours).  Under darwinator
with the Mac's cache, `DYLD_LIBRARY_PATH` does not replace the cached libxpc (the Mac's dyld there loads Apple's), so the test there is
only Apple's own.
