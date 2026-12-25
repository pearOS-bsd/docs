# libxpc: our own `/usr/lib/system/libxpc.dylib`

Repository `pearOS-bsd/libxpc`. Our source (BSD-2-Clause), written from the public headers and from the behaviour of
Apple's library, which is closed. Wire protocol and launchd routines: `libxpc/docs/WIRE.md`.

Ours must take the place of Apple's so that no program notices: the same exports, the same classes (`OS_xpc_*` below
libdispatch's `OS_object`; an `XPC_TYPE_*` pointer is the class) and the same wire.

## Status

All 800 names that the libxpc of macOS 26.7.2 exports are implemented; the build prints `stubs: 0`. Each was read in
Apple's disassembly (`llvm-objdump` of the library from the cache, rea, lldb on Apple's `mach_msg2`) and compared by a
program that runs with both libraries (`test/run-mac.sh`, identical on macOS 26.7.2). The limits are listed below.

## In the image

`iso/tools/runtime-libs.sh` builds it into `/usr/local/lib/pear-xpc`. `wsbsd_libxpc` in `/etc/pearos.conf` is `own` by
default (`mac` = the cache's). With `own`, the boot task `macdeps` puts the folder in the `DYLD_LIBRARY_PATH` of the
desktop programs and launchd daemons, after `dyldcheck` passes with it (`/var/log/xpccheck.log`).

dyld lets a file replace the cache's libxpc only when AMFI answers bit 0x200
(`AMFI_DYLD_OUTPUT_ALLOW_LIBSYSTEM_OVERRIDE`); darwinator's `kern.darwinator.amfi_dyld_flags` is 0x3df by default, as
on a Mac with SIP off. Protected paths of that kind are libSystem.B, libsystem_secinit, libsystem_sandbox and libxpc.
Peer requirements on entitlements need `kern.darwinator.entitlements=1` (the default): darwinator's `csops` reads them
from `LC_CODE_SIGNATURE` as on the Mac.

In a private VM booted from an image with the parts copied over it, 8 boots with `own` had all status items and no
program died. One boot of about 25 stayed at the logo while shutting down (not reproduced). No image has been built
with it.

## How to use it

```sh
DYLD_LIBRARY_PATH=/path/with/libxpc.dylib program
```

On a Mac, for programs started by launchd: `launchctl setenv DYLD_LIBRARY_PATH dir` in the user domain, unset
afterwards. `DYLD_INSERT_LIBRARIES` with an interpose table is not a replacement: the cache's images bind through shared
GOT slots it does not change. `PEAR_XPC_TRACE=1` or `2` logs calls; `test/probe/spy.c` prints every `mach_msg` (not
`mach_msg2`).

## Facts about Apple's library

* **Wire.** `w00t` handshake; large data as memory entries; large message bodies out of line (size `0x3fbd`);
  serialization magic `0x42133742`. launchd routines include `0xcc`-`0xd3` (bootstrap), `0x12d`, `0x190`/`0x191` (set and
  copy event), `0x192`-`0x19c` (event publisher), `0x2c0`-`0x2ce` (service), `0x324` (look up), `0x325` (check in),
  `0x32c` (kill), `0x3f4`.
* **Reply ports** must be made with `mach_port_construct(MPO_REPLY_PORT)`: launchd kills a sender whose reply port came
  from `mach_port_allocate` (EXC_GUARD).
* **Pipes by name** send `w00t` (a receive right of one new port and a send right of a second) before the first request,
  and send requests to the send right. libinfo (user and group names), libsecinit and containermanagerd need this.
* **Connections** look up and check in at `xpc_connection_activate`, not at the first send. The receive path is a
  `dispatch_mach` channel; reply handlers are blocks of the connection's queue. A handler may replace itself.
* **Look-up flags:** instance 4 + uuid, one-shot 0x20 + uuid, non-launching 0x80, privileged 8 with type 1.
* **Event streams** (`xpc_set_event_stream_handler`): a listener marked as an event channel; its check-in uses flags 0x10
  and type 6.
* **Transactions:** one counter; `proc_set_dirty` on 0 to 1 and back; `exit_clean` ends the process when the count is 0.
* **Endpoints** of one name are equal (`__xpc_endpoint_equal` compares the port name); BoardServices depends on it.
* **os_alloc_once slot 1, offset 0x18** holds the pipe to launchd; cache libraries read it, so libxpc's initializer
  must fill it.
* **Objects** must have a plain class pointer as isa, or `xpc_get_type` does not match `XPC_TYPE_*`.
* **Typed getters** on NULL or a wrong type: `xpc_dictionary_get_bool/int64/uint64/double/date/string/data/uuid` and
  `apply` stop the process (SIGILL); array getters answer 0; a missing double is NaN; `retain(NULL)` is SIGSEGV.
* **Activities:** the publisher is UserEventAgent, which talks to dasd. A process registers with
  `xpc_set_event("com.apple.xpc.activity", ...)` (or `com.apple.xpc.activity.unmanaged` outside a launchd job); the run
  arrives as an event with a `_ReplyEndpoint`. pearOS has no scheduler, so activities stay in WAIT (one CHECK_IN call
  for `XPC_ACTIVITY_CHECK_IN`).
* **Peer requirements** cannot be created by an unsigned process; a listener whose check fails closes the peer
  silently, a client gets `XPC_ERROR_PEER_CODE_SIGNING_REQUIREMENT`. The `validation-category` numbers we use (1
  platform, 5 team) are our own guess.

## Differences from Apple's

* A truncated dictionary value: Apple returns a dictionary with count 1 and no contents; ours rejects the message.
* `xpc_create_with_format` reading past the end of the format: Apple crashes or hangs depending on the heap; ours
  asserts.
* The description entries of `__xpc_vtables` return a `char *`; the object sizes there are Apple's numbers.
* The `_xpc_distort` step of `xpc_receive_mach_msg` and the remote `send_reply` hook are not implemented.
* `xpc_event_publisher_set_throttling` only stores its window; `_xpc_extension_type_init` description slots are inert.
* `xpc_service_set_attach_handler` is tested up to the first instance event.
* Most launchd calls are tested on their error path only; calls that reboot or change launchd state were not run.
* `xpc_string_cache_for_each` does not follow Apple's hash order.

## Tests

`test/run-mac.sh` puts ours in place of Apple's on macOS: values, pipes, bootstrap errors, connections, the four
client/server pairs, `NSUserDefaults`, `CFPreferences`, `NSXPCConnection`, XPC service bundles, event publishers and
Apple's `defaults`, `plutil`, `curl`, `sips`. CI `libxpc.dylib on macOS` runs it on macOS 26 and 15 and with the FreeBSD
build. A runner enforces AMFI, so the attach and event publisher tests run on a Mac VM only; on macOS 15 known older
behaviour is normalised. `test/darwinator-chain.sh` runs d's daemons and a client on ours under darwinator.

On a Mac, Finder, Dock, TextEdit, Calculator, System Settings and `QuickLookUIService.xpc` run on ours. Control Center
could not be checked there (exits 133 with Apple's library too). Apple's Finder and Dock were not run on ours on pearOS.
arm64 is not tested.
