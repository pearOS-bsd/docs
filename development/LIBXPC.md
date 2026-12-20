# libxpc: our own `/usr/lib/system/libxpc.dylib` (2026-12-15, names raised 2026-12-20)

Repository: `pearOS-bsd/libxpc`, branch `feat/macho-dylib` (not merged).  Source: ours, written from the public headers and from the
behaviour of Apple's library; Apple's is closed.  Wire protocol and launchd routines: `libxpc/docs/WIRE.md`.

## Goal
Ours must take the place of Apple's on the Mac and nobody notices: same exports (all 800 names of macOS 26.7.2's export list are
exported), same classes (`OS_xpc_*` below libdispatch's `OS_object`; an `XPC_TYPE_*` pointer is the class), same wire.

## Done (measured)
* **2026-12-20 (round 2): real 366 of the 800** (197 -> 249 -> 366, see the two sections below).  Round 1: **249 of the 800** (branch `feat/xpc-real-names`, see "Real names, round 2" below).  Before: **197 of the 800 exported names** (the 603 others exist so that every program binds and answer 0; they are listed in the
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


## Real names, round 2 (2026-12-20): 197 -> 249 (stubs 603 -> 551)
Method: (1) which stubs real programs call: `dyld_info -all_dyld_cache -imports` on the Mac VM over all images of the macOS 26.7.2 cache,
filtered to the xpc/launch/vproc/bootstrap/os_transaction families: 464 distinct names, 253 of them were stubs; ranked by number of importing images
(`xpc_activity_register` 87, `xpc_set_event_stream_handler` 85, `xpc_activity_get_state` 84, `xpc_transaction_exit_clean` 47, `xpc_dictionary_send_reply` 25,
`xpc_connection_copy_invalidation_reason` 24, `xpc_main` 17, `xpc_dictionary_expects_reply` 14, `xpc_strerror` 12 ...).  After this round 202 imported names are
stubs (import references to stubs 1410 -> 1138).  A scan of the executables on the disk (`nm -u`) was started and did not finish in the time of the run.
(2) Apple's open source has no libxpc; `launchd-842` liblaunch (Apache 2.0, in `upstream/PureDarwin-XPC`) shows `launch_data_*` over XPC objects; read only,
our `names.c` is written from what Apple's library does (measured).  (3) Each name: decompiled in Apple's libxpc (REA/Ghidra, `~/.pear/extracted/xpc/libxpc.dylib`,
sha256 33047597...70cac) and **measured by running `test/names_test.c` with Apple's library and with ours** (identical output, 3 runs, macOS 26.7.2 Mac VM).

| names | what Apple does (evidence) | ours |
|---|---|---|
| `xpc_transaction_begin/end/exit_clean/try_exit_clean/interrupt_clean_exit`, `xpc_transactions_enable` | one counter under a lock (`_xpc_transaction_begin_impl`, `_xpc_transaction_end_impl`, `_xpc_transaction_exit_clean`...); `proc_track_dirty` once and `proc_set_dirty(pid, 1/0)` on 0 -> 1 and 1 -> 0 while enabled; exit_clean ends the process (`_exit(0)`) at once when the count is 0, else when it returns to 0 with transactions enabled (measured: not enabled -> keeps running); an end below 0 is logged and the process goes on (measured) | `src/transaction.c` |
| `os_transaction_create`, `_get_description`, `_copy_description`, `_get_timestamp`, `_needs_more_time` | object = one count; the last release gives it back (`__os_transaction_xref_dispose`); timestamp `clock_gettime_nsec_np(5)`; `needs_more_time` returns 0 | `src/transaction.c` |
| `xpc_strerror` | launchd errors 107...165 have texts (`_xpc_strerror` table), else `strerror`; the 59 texts were read by calling Apple's function | `src/names.c` |
| `xpc_dictionary_send_reply`, `xpc_dictionary_expects_reply` | decompiled; measured: a received message expects a reply, the request does not any more after `create_reply`, the reply does | `src/names.c` |
| `xpc_connection_copy_invalidation_reason` | NULL while valid; text per cause (`__xpc_connection_cancelation_get_description`); measured: `xpc_connection_cancel()`, `Connection init failed at lookup with error 3 - No such process` | `src/connection.c` (only these two causes) |
| `xpc_date_get_value_absolute`, `xpc_string_create_no_copy`, `xpc_endpoint_compare`, `_xpc_runtime_is_app_sandboxed`, `_xpc_bool_create_distinct` | decompiled and measured; sandboxed = `sandbox_container_path_for_pid` gives a path | `src/names.c` |
| 37 `launch_data_*` (alloc, new_*, get_*, set_*, dict_*, array_*, copy, free, get_type) | objects of XPC (type map measured: dictionary 1, array 2, fd 3, int64 4, double 5, bool 6, string 7, data 8, uint64 = errno 9, mach receive right 10); measured quirks kept: `set_integer` always crashes, `set_bool` crashes on the constants true/false, `set_errno` does nothing, `set_opaque` only on an empty one, `copy` is a deep copy, `alloc(FD)` crashes | `src/names.c` |

Also: `xpc_array_set_value` at the index of the end appends (Apple's `launch_data_array_set_index` relies on it).

**Found but not done** (the real behaviour could not be found in the time): `xpc_set_event_stream_handler` (85 images): decompiled, it makes a listener connection
named after the stream, marks it as event channel (`xpc_connection_set_event_channel`) and passes each dictionary of each peer to the block; the
version we wrote (listener + peers) checked in with launchd (routine `0x325` ok) but received no event from a `LaunchEvents` job on the Mac, because the channel mark
changes the check-in (the strings `Channel returned listener port` and `__xpc_channel_hooks` point to another path); removed, stays a stub.  `xpc_activity_*` (about 15 names,
87 images): talks to `dasd` through a control channel (`__xpc_activity_create_control_channel`), not decompiled.  `xpc_main`/`xpc_bundle_*`/services, sessions,
`xpc_set_event`/`xpc_copy_event`, `_xpc_event_key_name`, `xpc_connection_set_instance`/`_oneshot_instance`/`_non_launching`/`_privileged` (flags decompiled, but their effect
on the lookup request is not known), `xpc_connection_copy_bundle_id` (needs `_xpc_connection_copy_attrs`), `launch_data_pack/unpack`, `launch_msg`, `vproc_*`,
`bootstrap_register*`, `xpc_dictionary_handoff_reply`: stubs.

Verified where: Mac VM (macOS 26.7.2, `snapshot=on`, closed afterwards): `names_test` identical to Apple's (3 runs), the 139-check `xpc_test`, the four client/server pairs, `foundation_test`.
Not verified: `tools.sh` (Apple's `defaults write` is killed with signal 9 under our library on this VM, with `main` too, so older than this round; macOS 26.7.2 against the 26.7.3 of CI;
not looked into); under darwinator (the lab VM's dyld could not map the cache: `syscall to map cache into shared region failed`; the module may need `dzreload.sh`, which was not
used because the VM was shared; the FreeBSD build of the library compiled and linked there, 551 stubs, as on the Mac).  CI: `libxpc.dylib on macOS` runs `names_test` through `run-mac.sh` on macOS 26 and 15 and with the FreeBSD build.


## Real names, round 3 (2026-12-20, branch `feat/xpc-real-names-2`): 249 -> 366 (stubs 551 -> 434)
Stubs left among the 464 names the cache images import: 164 (253 at the start of round 1); import references to stubs 1410 -> 836.

**The `defaults write` kill is solved: it was our library, not the harness.**  The kernel log said `FATAL exception: type=0xc reason=0x17` (EXC_GUARD, Mach port
guard `kGUARD_EXC_REQUIRE_REPLY_PORT_SEMANTICS`): launchd (and other hardened receivers) kill a sender whose reply port was made with `mach_port_allocate`; Apple's
library makes reply ports with `mach_port_construct(MPO_REPLY_PORT)`.  `xpc_new_reply_port()` does the same (falls back to allocate when the kernel refuses), used for the
launchd routines and for the reply of a message.  Found with `PEAR_XPC_TRACE=2` (died after `bootstrap_look_up(com.apple.system.notification_center)`) and `dmesg`.
`tools.sh` (defaults, plutil, curl, sips) is identical to Apple's on the Mac VM 26.7.2 now.

**Tool: a spy on `mach_msg`** (`test/probe/spy.c`, loaded with `DYLD_INSERT_LIBRARIES`) prints id, size and bytes of every message a process sends and receives; with it
the requests of Apple's library to launchd were read, and `test/lookup-flags.sh` compares them with ours.  (It does not see `mach_msg2`; a program using that path
crashed with the spy, so `xpc_activity_*` could not be read this way.)

| names | what Apple does (evidence) | ours |
|---|---|---|
| `xpc_set_event_stream_handler` (85 images) | decompiled: a listener connection named after the stream, with the event-channel mark; each peer connection gets the caller's queue and passes every dictionary to the block.  **Why no event arrived in round 1:** the check-in of an event channel is routine `0x325` with `flags` = 0x10 and `type` = 6 (ours sent 0 and 7; read with the spy).  With that, a `LaunchEvents` job of the `com.apple.notifyd.matching` stream gets its event: `XPCEventName`, `Notification`, `_State` (3 keys) | `src/events.c`, `xpc_connection_set_event_channel` |
| `xpc_set_event`, `xpc_set_event_with_flags`, `xpc_copy_event` | routines `0x190` (`stream`, `name`, `flags`, `descriptor`; answer `{token}`, no descriptor = remove; outside a job the answer is error 113) and `0x191` (`stream`, `name`; answer `{event}`, else error 118), sent to the bootstrap port without `handle` and `type`; syslog texts as decompiled.  In a job: set, copy (the descriptor comes back), remove, copy again (gone) | `src/bootstrap.c` |
| `xpc_connection_set_instance`, `_set_oneshot_instance`, `_get_instance`, `_set_non_launching`, `_set_privileged` | change the flags of the look-up request (`0x324`): instance `flags` 4 + `instance` uuid, one-shot `flags` 0x20 + uuid, non-launching 0x80, privileged 8 and `type` 1 (system domain); misuse (abort with `BUG IN CLIENT OF libxpc`) on a live connection or a listener | `src/connection.c`, `src/bootstrap.c` |
| `bootstrap_register`, `_register2`, `_check_in2`, `_look_up_per_user`, `_get_root`, `_create_service`, `_create_server`, `_unprivileged`, `_status`, `_info` | routines `0xcc` (name, flags, port, domain-port), `0xce` (flags, name, domain-port), `0xcf` (`handle` = uid, `flags` 0x200, `type` 2), `0xd3` (answer `rootport`), `0xcd`, `0xc8` (answer `{error}` 45 on this macOS); `_unprivileged`, `_status`, `_info` answer 46 without asking.  Answers equal to Apple's in `test/bs_test.c` (check-in of an unknown name works once, then 1103).  `bootstrap_check_in2` with an instance uuid and `bootstrap_subset`, `_check_in3` not measured | `src/bootstrap.c` |
| `vproc_transaction_begin/end`, `vproc_standby_begin/end`, `vproc_retain/release` | decompiled: a vproc transaction is an XPC transaction, the "handle" is the address of the function; `vproc_retain` returns the object `false` | `src/transaction.c` |
| 82 string constants | `XPC_ACTIVITY_*` keys and priorities, `XPC_COALITION_INFO_KEY_*`, `_xpc_event_key_name`, `_xpc_event_key_stream_name`, `_launch_extension_property_*`, `_launch_perfcheck_property_*`: each a pointer to a C string; the strings were read from Apple's library by `test/data_test.c` (one string per name) | `src/consts.c` |
| `xpc_copy_short_description`, `_clean_`, `_debug_` | decompiled (the type's own function); measured on every value type: a value prints as itself, a dictionary as `{ key => value }`, an array as `[<count = N>]` (short) or with its children (clean), debug = full description; fd, shmem, ports and connections not measured | `src/description.c` |
| `xpc_connection_send_notification` | message with id `0x30000000`, nobody answers; misuse for non-dictionaries and replies | `src/connection.c` |
| `xpc_mach_send_create_with_disposition`, `xpc_shmem_create_readonly` | disposition 0x11 move, 0x13 copy, 0x14 make (bad name gives a dead name); readonly entry maps read-only | `src/value.c` |
| `launch_data_pack`, `launch_data_unpack`, `launch_get_fd` | measured: 0, NULL, -1 | `src/names.c` |

**Not done, with what was found**
* `xpc_activity_*` (87 images): `xpc_activity_register` makes an activity object with a queue `com.apple.xpc.activity.<name>`, stores the criteria and sets them on that queue;
  scheduling is outside the process (`dasd`, control channel `__xpc_activity_create_control_channel`).  On the Mac an interval-5 activity of a `RunAtLoad` job did not run in
  20 s.  Registering without a scheduler would be a fake, so the names stay stubs; a start is `xpc_set_event`/the event stream above (activities arrive as events of the
  `com.apple.xpc.activity` stream) plus the control channel read with a `mach_msg2` spy.
* `xpc_main` (17): `_xpc_connection_create_service_listener` and the service routines `0x2c7` (copy_bootstrap), `0x2cb` (exit when clean), `0x2ce` (service info) of the
  `_xpc_service_routine` interface; needs an XPC service started by launchd to be read.
* `xpc_connection_kill` (routine `0x32c`, `type` 5, `handle` = pid, `name`, `signal`), `xpc_copy_bootstrap`, `launch_msg` (GetJobs returns a dictionary from launchd, CheckIn an errno object),
  `xpc_event_publisher_*` (13 images), `xpc_dictionary_handoff_reply`, sessions, listeners, rich errors, `xpc_add_bundle`, `xpc_coalition_copy_info`,
  `xpc_copy_code_signing_identity_for_token`.

Verified: Mac VM (macOS 26.7.2, snapshot, closed afterwards): `run-mac.sh` (xpc_test 139 checks, names_test, bs_test, desc_test, data_test 82 constants, foundation_test, tools.sh, the four
client/server pairs) identical to Apple's; `events.sh` and `lookup-flags.sh` on the same VM.  CI: see the workflow `libxpc.dylib on macOS` (both macOS versions, FreeBSD build on macOS).
Not verified: darwinator (the lab VM's dyld cannot map the cache after its last reboot: `syscall to map cache into shared region failed` for any Mach-O program; the module probably
has to be reloaded with `dzreload.sh`, which was not done on the shared VM, so this needs the owner); `bootstrap_check_in2` with an instance, event streams other than notifyd.
