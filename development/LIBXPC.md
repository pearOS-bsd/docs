# libxpc: our own `/usr/lib/system/libxpc.dylib` (2026-12-15, names raised 2026-12-20)

Repository: `pearOS-bsd/libxpc`, branch `feat/xpc-replace` (round 4, 2026-12-23, not merged; earlier rounds are in `main`).  Source: ours, written from the public headers and from the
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


## Round 4 (2026-12-23, branch `feat/xpc-replace`): real programs on our libxpc, stubs 434 -> 345

Goal of the round: ours is the libxpc that real Mac programs run on, with evidence, so that the box "libxpc" of the site can turn from yellow (Apple's, from the Mac) to blue.  **Done: names and the behaviour of the programs below; NOT done: the box stays as it is until the owner decides** (see "What is not verified").

### How ours takes the place of the cache's
| where | how | state |
|---|---|---|
| Mac VM (real macOS 26.7.2, SIP off, AMFI relaxed) | `DYLD_LIBRARY_PATH=dir` per program; for the programs that launchd starts, `launchctl setenv DYLD_LIBRARY_PATH dir` in the user domain for a few minutes (new processes inherit it), unset afterwards | works for everything below |
| pearOS lab VM (FreeBSD + darwinator, Apple's cache of the Mac) | `DYLD_LIBRARY_PATH` as well, but dyld 1387 answers `cannot override a protected system dylib` for libxpc unless AMFI allows `0x200` (AMFI_DYLD_OUTPUT_ALLOW_LIBSYSTEM_OVERRIDE; the isOverridablePath code of dyld: a development cache, libxpc is one of four protected paths). darwinator answered `0xff`.  New in darwinator branch `feat/xpc-replace`: sysctl `kern.darwinator.amfi_dyld_extra` (default 0); `=0x200` for the time of a run. | works (below); the default stays 0: **owner decision** whether the stack scripts set it |
| tried and dropped: `DYLD_INSERT_LIBRARIES` with a table of 800 `__interpose` tuples {our name, the cache's name} | dyld interposes the main program and the dylibs on disk, but of the cache's own images only the uses that the cache's patch table lists as `PATCH`, not the shared GOT slots: `libsystem_featureflags` compared a type pointer through such a slot (`__xpc_type_dictionary`) and aborted (`_os_feature_enabled_SLOWPATH`).  Not a replacement; code not kept. | no |

A first try with the 0x200 default in the module made every Mach-O program of the lab VM die in `libSystem_initializer` (`libdispatch_init` patched to dyld's bad-root marker `0xbad4007`); the same bit set through the sysctl later worked in every test, so the cause was something of that first module load, **not found**.  That is why the default is 0 and the bit is a switch.

### Bugs of real functions found by running real programs on ours (all fixed, each with a test that prints the same as Apple's)
| bug | how it showed | cause, evidence |
|---|---|---|
| `xpc_pipe_create` by name did not greet the service | `id` and `dscacheutil` printed no names; Calculator died in libsecinit ("No secinitd response"); containermanagerd answered Apple's pipe request with rc 0 and dropped ours | lldb on Apple's `mach_msg2_internal`: before the first routine Apple sends `w00t` (a receive right of a new port and a send right of a second port) and sends the requests to the send right of the first; disassembly: `__xpc_pipe_create` allocates both ports when a name is given and sets the check-in flag, `_xpc_pipe_check_in_once` does it at the first routine.  A pipe from a port (launchd's) has none.  `test/pipe_test.c` |
| a handler that replaces itself | Finder and Calculator crashed in `__container_xpc_create_connection_block_invoke` | libsystem_containermanager sets a new event handler from inside the old one on the invalid event; ours released the running block.  A call now holds a reference |
| `bootstrap_check_in2` | Dock crashed in `xpc_dictionary_set_uuid` | the 4th argument is the flags, not a uuid pointer (disassembly: it calls `bootstrap_check_in3(bp, name, port, zero uuid, flags)`); `bootstrap_check_in3` is real now |
| `xpc_copy_entitlement_for_token(NULL, ...)` | mlhostd crashed in BiomeFoundation | a NULL name answers the whole dictionary; a token of -1 is no token |
| `xpc_array_get_value` out of range | found by a test | Apple aborts ("Attempt to access an out-of-bounds index."), ours answered NULL |
| reply handlers ran inside the event handler of a dispatch source | SystemUIServer died in `dispatch_assert_queue_barrier` (BoardServices asserts it in a reply handler) | the handler is a block of its queue now (`deliver_reply`) |

The two "known differences" of the earlier rounds (`id`, `dscacheutil`: "the cause is not found") are the first row: both print the same as Apple's now.

### Names made real (stubs 434 -> 345 of 800; the remaining list is `stubs.txt` of the build)
Measured with a small program that calls the name with Apple's libxpc and with ours (`test/*_test.c`, run by `test/run-mac.sh`: 27 comparisons, all identical on macOS 26.7.2; the lines of `session_test` are compared sorted, two handlers print in no fixed order); every wire detail from Apple's disassembly (`llvm-objdump` of the library extracted from the cache, rea) or from lldb reading Apple's messages.
* **bootstrap endpoints and types:** `xpc_endpoint_create_bs_named`, `_named_user`, `_service`, `xpc_endpoint_get_bs_job_handle` (launchd job routine 0x3f4; only the failure path measured), `xpc_connection_set_bs_type` / `_get_bs_type` (misuse aborts as Apple's), `xpc_connection_bs_seal_listener` (readies the listener: no answer until `xpc_connection_activate`), `__xpc_connection_set_logging`, `_xpc_runtime_process_has_entered_sandbox` (a bare `ret`), `xpc_connection_kill` (routine 0x32c, `{type 5, handle pid, name, signal}`), `launch_extension_check_in_live_4UIKit` (routine 0x2cc, `{type 5, handle pid, self}`), `xpc_copy_code_signing_identity_for_token` (csops 11), `xpc_connection_copy_bundle_id` (service routine 0x2c8, key `attrs.bundle-id`; NULL for the services measured).
* **bundles:** `xpc_bundle_create`, `_create_main`, `xpc_bundle_get_property` (the three layout variants of Apple's library: application, framework, flat directory; properties 0..12; error values 0, 2, 128).
* **activities (agent C):** `xpc_activity_register`, `_unregister`, `_set_criteria`, `_copy_criteria`, `_get_state`, `_set_state` (+ `_with_completion_status`), `_set_completion_status`, `_should_defer`, `_copy_identifier`, `_copy_dispatch_queue`, `_should_be_data_budgeted`, `_add_/_remove_eligibility_changed_handler`, `XPC_ACTIVITY_CHECK_IN`, `xpc_track_activity`.  **Correction of the earlier text:** the publisher is not dasd but UserEventAgent (log "DAS told us to run"), which talks to dasd.  A process registers with `xpc_set_event("com.apple.xpc.activity", name, criteria + _SequenceNumber)` (or connects to `com.apple.xpc.activity.unmanaged` when it is not a launchd job: `XPC_FLAGS` bit 0); the run arrives as an event `{XPCEventName, _SequenceNumber, _ReplyEndpoint}`, the process opens a connection to the endpoint and sends `{state: 2}`, the reply `{state: 2, eligible}` calls the handler.  When nobody answers (a scheduler denied by a sandbox on the Mac: same output as Apple's) there is no handler call, no crash and the activity stays in WAIT; an activity with `XPC_ACTIVITY_CHECK_IN` still gets one handler call with state CHECK_IN.  That is the state on pearOS (no UserEventAgent, no dasd).  Timing on the Mac VM with a RunAtLoad job, interval 5 s, repeating: first run at 0.10 s on both, then runs 4..16 s apart (Apple) and 4..15 s apart (ours): the scheduler decides, the pattern is equal.  There is no scheduler of ours.
* **sessions (agent B):** `xpc_session_*` (create from service, mach service, endpoint and `_xpc_session_create_from_connection_4SWIFT`, extract, handlers, activate, cancel, the three sends, instance, peer requirement setters), `xpc_listener_*` (create, anonymous, endpoint, activate, cancel, reject_peer, incoming-session handler), rich errors (a real object), the type names (`<unknown>` as in Apple's `xpc_type_get_name`), and the peer requirements: `xpc_peer_requirement_create_entitlement_exists`, `_matches_value` (Dock), `_team_identity`, `_platform_identity`, `_lwcr` with Apple's error texts, `xpc_connection_set_peer_*requirement`.  A process without any code signature cannot create a requirement; every code-signing requirement string fails to match (AMFI off, measured on the Mac VM); a listener whose check fails closes the peer silently; a client gets `XPC_ERROR_PEER_CODE_SIGNING_REQUIREMENT` and goes on.
* **small:** `xpc_copy_entitlements_data_for_token` (csops 7, 0x408 byte buffer, asked again when too small), `xpc_is_kind_of_xpc_object4NSXPC`, `xpc_dictionary_handoff_reply`, `xpc_pointer_create`, `xpc_pointer_get_value`, `xpc_array_set_pointer`, `xpc_array_get_pointer`.

### Stub hits of the cache (what the real programs call)
`dyld_info -all_dyld_cache -imports` on the Mac VM: 14,293 pairs (image, imported name) of names that Apple's libxpc exports, 533 distinct names.  Pairs on a name that is a stub of ours: **1073 (212 names) at `main` 8753803, 407 (137 names) now**.  (The earlier text said 836: another way of counting; the same list at `main` gives 1073.)  The names left with the most users: `XPC_ACTIVITY_INTERVAL_*` constants (30, 24, 13, 13, 12, 9, 9), `xpc_main` (17), `xpc_event_publisher_*` (13 each), `xpc_add_bundle` (10).  The list of the names that were really called by programs is in the next section.

### What runs on ours (Mac VM, one run each, 2026-12-23)
`launchctl setenv` of `DYLD_LIBRARY_PATH` (our library) and `PEAR_XPC_STUBLOG` for the user domain, then `killall Finder Dock cfprefsd`, and new programs; the variable removed afterwards.

| program | result |
|---|---|
| Finder, Dock (Apple's), cfprefsd (user agents), SystemUIServer | Finder and Dock alive after 2 minutes, SystemUIServer after 1 minute, no new crash report; before the round Finder died in `_xpc_session_create_from_connection_4SWIFT`, Dock in `xpc_peer_requirement_create_entitlement_matches_value`, SystemUIServer in `dispatch_assert_queue_barrier` of a reply handler |
| Control Center | **not verified**: started by hand it exits with 133 on this VM under Apple's library too; under launchd it ran before the last fixes with `xpc_copy_entitlements_data_for_token` (made real since) and `xpc_dictionary_handoff_reply` as the stubs it called; no run after them |
| TextEdit, Calculator, System Settings (sandboxed: they cannot write the stub log, so a stub hit would not show) | alive after 30 to 60 s; Calculator and Finder before the round: crash |
| `qlmanage -t` (Quick Look thumbnails of a text file and a plist) | both thumbnails made (the ThumbnailsAgent of the session was already running with Apple's library: the service side of this chain is Apple's) |
| tools: `id`, `dscacheutil -q user`, `dscl . -read`, `defaults`, `plutil`, `curl`, `sips` | same output as with Apple's |
| stub log of the whole window | no file written: no stub was called by the programs that can write there (Finder, Dock, cfprefsd, qlmanage); the earlier windows listed `xpc_dictionary_handoff_reply` (Control Center), `xpc_array_set_pointer` (exchangesyncd), `xpc_connection_copy_bundle_id`, `xpc_is_kind_of_xpc_object4NSXPC`, all made real since |

### pearOS lab VM (darwinator, the Mac's cache), `test/darwinator-chain.sh`
Own launchd tree (d's launchd, notifyd, cfprefsd daemon and agent, opendirectoryd), a client job that runs `foundation_test` (NSUserDefaults, CFPreferences, NSXPCConnection); `launchd` gets `DYLD_LIBRARY_PATH`, so launchd's children, the daemons of d and the client, all load ours; `kern.darwinator.amfi_dyld_extra=0x200` only for the run.  Result: client output identical to the run with Apple's library (`defaults: pear`, `CFPreferences: 42`, `removed: yes`, `NSXPCConnection: NSXPC 1,2,3`), the daemons answer, **no stub was called** (no stub log).  The chain ran twice with the library of the merge of the groups A and C (before the sessions and the last fixes; the lab VM was restarted by another user afterwards and its module no longer has the sysctl, and the VM was never idle again for a reload, so the final library was not run there; it is built there, 345 stubs).  Also on the lab VM with ours in place of the cache's: `xpc_test` (139 checks, `xpc_dictionary_create is in <our dylib>`), `names_test` (311 lines identical), `foundation_test`.  Two lines of `xpc_test` differ from the run with Apple's: Apple's `bootstrap_look_up` answers 0 where no launchd serves the program (ours 1102), and the two checks that Apple's library fails under darwinator (cancel of a peer) pass with ours.

### What is not verified, and what stays open
* **The box:** on the pearOS lab VM the real Finder and Dock of the Mac are not installed (the lab stack has our Dock, Control Center of Apple and d's daemons): "Dock + Finder on ours" was run on the Mac VM (real macOS), not on pearOS.  On pearOS the replacement needs `kern.darwinator.amfi_dyld_extra=0x200` (owner: default, and the cause of the first crash).  345 names are still stubs (no program of the windows above called one that is not made real since).  So the box does not turn blue on this evidence alone; **owner decision**.
* Dock's peer requirement on pearOS: matching needs `kern.darwinator.entitlements=1` (default 0: `csops` has no entitlements, every entitlement requirement is unmet, a listener with one would close all peers).
* Still stubs with users: `xpc_main` and XPC services (17 images), `xpc_event_publisher_*` (13), `xpc_add_bundle`, `xpc_activity_run/list/debug`, the `XPC_ACTIVITY_INTERVAL_*` constants (10 names: they are values in Apple's library, not strings), `xpc_dictionary_handoff_reply` only dispatches (the priority hand-off of `dispatch_mach_handoff_reply` needs a port of a dispatch_mach channel: calling it from our receive path killed the process).
* Not compared: `xpc_copy_description` of sessions, listeners, requirements (hangs in Apple's library; ours prints `<unknown: addr>`), team identity, `xpc_endpoint_get_bs_job_handle` success path, the bs type has no other effect, `xpc_connection_kill` for connections with flag 0x20, bundle `flags` other than 0, the `XPC_FLAGS` constructor of Apple's init (`xpc_track_activity` at load).
* Own invention to replace when Apple's value is found: the `validation-category` numbers of requirements (1 platform, 5 team).


## Round 5 and 6 (2026-12-23/24, branch `feat/xpc-replace`, head of libxpc `ddcef25`): all 800 names real
**Stubs 345 -> 0.**  The build prints `stubs: 0`; every name of Apple's 800 exports has an implementation, measured against Apple's library on macOS 26.7.2 (`test/run-mac.sh`: 62 comparisons, none different; the lines of `session_test` are compared sorted, `xpc_activity names` is timing-sensitive on a loaded VM).  A name that is "real" here means: read in Apple's disassembly (llvm-objdump of the library extracted from the cache, rea, lldb on Apple's `mach_msg2`) and compared by a program that runs with both libraries; the limits of each group are in the list "not equal to Apple" below.

| group (agent) | names | evidence |
|---|---|---|
| XPC services, `xpc_main`, bundles, event publishers, `xpc_service_*` (D) | `xpc_main`, `xpc_handle_service`, `xpc_copy_bootstrap` (0x2c7), `xpc_connection_set_bootstrap` (0x2c6), `xpc_add_bundle*`, `xpc_event_publisher_*` (launchd routines 0x192..0x19c), `xpc_service_*`, `xpc_service_instance_*`; `XPC_FLAGS` start-up in `_libxpc_initializer` | `test/service/run4.sh` (a real XPC service bundle, 4 pairs Apple/ours client and service: same output), `test/publisher/run.sh` (a publisher job and a subscriber, 4 pairs) |
| the rest (E) | `XPC_ACTIVITY_INTERVAL_*` values (64-bit values in `__TEXT,__const`, symbol kind S as in Apple's), `xpc_activity_run/list/debug` (control channel), about 60 `launch_*`/`_vproc*`/`_xpc_*_routine` names against the Mac's real launchd, AMFI calls, `os_system_version_*`, `reboot2/3`, DER entitlements, serialization (magic 0x42133742), `xpc_string_cache_*`, `xpc_binprefs_*`, pipe variants, QoS names, `xpc_api_misuse` as Apple's (`ud2`, "XPC API Misuse: ...") | tests `launchd*_test`, `system_test`, `values2_test`, `connection2_test`, `der_test`, `serialization_test`, `string_cache_test`, `pipe*_test`, `activity_control_test` |
| `xpc_dictionary_handoff_reply` with the priority donation (E) | our receive path is a `dispatch_mach` channel now (as Apple's); lldb shows the real `dispatch_mach_handoff_reply` is called; the order handler/reply matches Apple's in 3 rounds and the `_f` variant; a request that did not come through such a channel (pipe receive) falls back to `dispatch_async` (Apple has no such case) | `test/handoff_test.c` |
| formats and listeners (H) | `xpc_create_with_format`, `_and_arguments`, `xpc_create_reply_with_format*` (parser from the disassembly, 197 formats in forked children, crash kinds equal), `xpc_create_from_plist_with_string_cache`, `_from_plist_descriptor`, `xpc_connection_create_listener`, `_xpc_connection_create_internal_listener`, `__xpc_connection_set_event_handler_f`, `xpc_bs_main`, `os_transaction_log_active`, `_xpc_extension_type_init`, `xpc_service_set_attach_handler` (guarded receive port, routine 0x2c0) | `format_test`, `plist_cache_test`, `listener_test`, `txn_ext_test`, `attach_test` |
| file transfers, vtables, payloads, remote hooks (I) | `xpc_file_transfer_*` (11, type 0x1a000, id counter, `{s: size}`; `_cancel` crashes with SIGILL as Apple's "Not yet implemented"), `__xpc_vtables` (30 entries of 160 bytes in Apple's order; serialize/deserialize/wire_length real and used by `serial.c`), `xpc_traverse_serialized_data`, `xpc_receive_mach_msg` and the `OS_xpc_payload` class (0x40 byte ivar layout), `__xpc_pipe_handle_mig`, `xpc_pipe_routine_forward`, `xpc_install_remote_hooks`, `xpc_receive_remote_msg`, `xpc_get_attachment_endpoint`, `__xpc_dictionary_*` remote and transaction names | `transfer_test` (18 crash cases), `vtables_test`, `traverse_test` (418 lines identical), `receive_test`, `remote_test`, `request_test`, `mig_test` |
| connection activation (J) | a named client connection looks its service up and checks in at `xpc_connection_activate`, not at the first send (Apple: `_xpc_connection_activate_if_needed` -> `__xpc_connection_init`); a missing service makes it invalid at once | found on the lab stack (below); `test/activate_lookup_test.c` same as Apple's |

Not equal to Apple (known, each from the agents' reports): truncated dictionary values (Apple returns a dictionary with count 1 and no contents, ours rejects the message); parser reads past the end of a format string (Apple: heap-dependent crash or hang, ours asserts); the description entries of `__xpc_vtables` return a `char *` where Apple's append to the serializer, and the object sizes in it are Apple's numbers, not our structures'; `_xpc_distort`/platform step of `xpc_receive_mach_msg` and the remote `send_reply` hook are not implemented; `xpc_event_publisher_set_throttling` stores its window only; `_xpc_extension_type_init` description slots are inert; the attach handler was tested up to the first instance event; most launchd calls were measured in their error path only (success paths from the disassembly), the ones that reboot or change launchd state were not run; `xpc_string_cache_for_each` follows a hash order that was not reproduced (tests avoid ties).

### darwinator side (branch `feat/xpc-replace`, head `9eb59dc`, not merged; agent G)
* The 0x200 bit (`AMFI_DYLD_OUTPUT_ALLOW_LIBSYSTEM_OVERRIDE`) is read in one place of dyld 1387.2 (`Loader::getLoader`) and only matters when a file replaces a cache dylib at one of four protected paths: libSystem.B, libsystem_secinit, libsystem_sandbox, libxpc (libdispatch is replaceable whatever AMFI says).  The Mac VM (SIP off, `amfi_get_out_of_my_way=1`) answers `0x3df` for input 0 and `0x340` for a restricted program.  darwinator's answer is now `kern.darwinator.amfi_dyld_flags`, default `0x3df` (a SIP-restricted process still gets 0x1).  SIP on / developer mode off were not measured.
* The old default `0x2ff` that killed every Mach-O program at `libdispatch_init` (`0xbad4007`): **not reproduced** with the old build, a loader-default build or the new default; cache pages are copy-on-write per process, so one process cannot patch another's.  The likeliest cause is a stray `DYLD_LIBRARY_PATH`/install-path file of that run; unproven.
* Entitlements: csops now reads the entitlements from `LC_CODE_SIGNATURE` and matches the Mac on 4 signed programs (op 0 status `0x26000001` + flags, op 7 XML re-serialized with a trailing NUL, op 10 the SuperBlob, ops 11/14 8-byte header with magic 0, op 17 = 1; unsigned: EINVAL).  `kern.darwinator.entitlements=1` is the default of darwinator main; our peer requirements need it (they read op 7).  Not flipped globally by this work.

### What runs on ours, final (libxpc `ddcef25`)
* **pearOS lab VM (darwinator, the Mac's cache, G's module with the default policy):** an own launchd tree (own WindowServer socket) with d's daemons (notifyd, wsbridge, cfprefsd daemon and agent, opendirectoryd, coreservicesd, launchservicesd, usernoted, distnoted, tccd, analyticsd, uninstalld, dmd, appleeventsd, useractivityd, filecoordinationd ...), ControlCenter (Apple's), our Dock, Finder (`/root/hx/fout`), SystemUIServer: 60 s with Apple's libxpc and with ours: **the same 30 processes, the same windows, the stub log empty**.  `test/darwinator-chain.sh`-style chain (`foundation_test` against d's cfprefsd): same output.  Scripts: `tests/lab` of the darwinator branch, `~/.pear/tmp/g-stack.sh`, `g-chain.sh`.  Before the fix of J the Dock made 13 lookups instead of 41 (22 instead of 30 processes): the lookup at activation.  Quick Look and ViewBridge are not installed on the lab VM.
* **Mac VM (macOS 26.7.2), `launchctl setenv DYLD_LIBRARY_PATH` for a few minutes:** Finder, Dock, TextEdit, Calculator, System Settings and its extension, `QuickLookUIService.xpc` (two instances, started by launchd from the XPC service bundle through our `xpc_main`) all alive, `qlmanage -t` thumbnails made, stub log empty.  Control Center: not verified (exits with 133 on this VM also with Apple's).
* **Stub-hit counter: 0** (no stub exists).

### Open
* The site box: the mechanism on pearOS needs `amfi_dyld_flags` with 0x200 (default now) and `entitlements=1` for peer requirements; both are darwinator branch / main state, **not merged by this work**.  The stack scripts need no sysctl any more once the branch is merged.
* The dyld-policy answer for SIP on and the cause of the first `0xbad4007` are the two things not proven.
* Real Finder and Dock of the Mac on pearOS: the lab stack runs our Dock and our Finder build; the Mac's own were run on the Mac VM only.

## Round 7 (2026-12-24, merged into libxpc `main`, CI green: macOS 26, macOS 15, FreeBSD build on macOS): CI on GitHub runners, misuse of getters, disposal
| what | cause, evidence | fix |
|---|---|---|
| clean date description printed `" 9"` | Apple prints `"09"` for every description (measured on the Mac VM 26.7.2 with a date of day 1 to 9) | `%d` |
| FreeBSD build: `xpc_bundle_create` error 128, file transfer size 0 | the arm64-only macros `__DARWIN_ONLY_64_BIT_INO_T=1` bound `stat`, `fstat`, `readdir`, `opendir` without `$INODE64` (32-bit inode layout) | macros 0; `tools/build.sh` fails when the plain names are bound |
| typed getters on NULL or another type | `test/misuse_test.c`, each call in a forked child, output identical: `xpc_dictionary_get_bool/int64/uint64/double/date/string/data/uuid` and both `apply` stop the process (SIGILL), array getters answer 0, a missing or mistyped double is NaN, NULL to retain/release/copy/hash/copy_description is SIGSEGV, `xpc_get_type(NULL)` is NULL | `src/value.c`; the library itself calls `pear_dictionary_get_*` |
| service and service instance objects leaked | disassembly of `__xpc_service_dispose`, `__xpc_service_instance_dispose` (finalizer gets the context), `-[OS_xpc_service _xref_dispose]` (routine 0x2c2, source cancelled) | `src/xservice.c`, `src/object.m`; `test/attach_test.c` |
| tests on runners | a runner enforces AMFI: `attach_test` (`com.apple.private.xpc.service-attach`) and the event publisher (`...launchd.event-monitor`) are killed with exit 137 with Apple's library too: skipped there only, and only then. The signed entitlement case signs a copy (a file re-signed in place after it ran is killed). `xpc_endpoint_create_bs_named_user` is not in macOS 15's libxpc | `test/run-mac.sh`, `test/publisher/run.sh` |

What the runners do not check (because of AMFI) runs on the Mac VM (`test/run-mac.sh`, everything identical to Apple's).

macOS 15 has an older libxpc: on that runner only, what it does differently is normalised (misuse is SIGILL instead of SIGABRT, three texts) and what it does not have is skipped with the reason printed (peer requirements, string cache, some `launch_*` and service names, `__xpc_vtables` segfaults with Apple's library).  macOS 26 is the reference and runs without these exceptions (except the two AMFI skips).

## In the image and the default (2026-12-24)

`iso/tools/runtime-libs.sh` builds libxpc; the image carries it in `/usr/local/lib/pear-xpc` with its own switch, `rc.conf wsbsd_libxpc`
(`own`, the default; `mac` = the cache's).  With `own`, `rc.d/wsbsd_macdeps` puts the folder in the `DYLD_LIBRARY_PATH` of the programs of the desktop and
of the launchd daemons, after `dyldcheck` passes with it (`/var/log/xpccheck.log`).  It needs bit 0x200 of `kern.darwinator.amfi_dyld_flags` (default
0x3df; base 14.5p5-2 has it built in).

### Three faults found by booting it, all fixed (libxpc `e74bd78`)
| fault | cause (evidence) | fix, test |
|---|---|---|
| no status items (Wi-Fi, Control Center, clock) | two endpoints of one name were not equal, so BoardServices made a new connection for every status item and FrontBoard refused it ("Unexpectedly attempted to assign a new connection to a workspace server with an existing connection", `os_log` of Control Center: `touch /tmp/cc_os_log`, restart it). Apple's `__xpc_endpoint_equal` compares the port name | `xpc_equal` / `xpc_hash` as Apple's for endpoints, receive rights, fds, shared memory, pointers; `test/equal_test.c` |
| `openAndSavePanelService` crashed at address 0x10 | cache libraries take the pipe to launchd from libxpc's slot of `os_alloc_once` (slot 1, offset 0x18) and it was empty | the initializer fills it; `test/globals_test.c` |
| SIGILL at launch in some programs (Calculator, System Settings, Notes) in libswiftXPC (`XPCSession` cancellation handler) | some objects had a non-pointer isa and `xpc_get_type` returned that word, so the type did not compare equal to `XPC_TYPE_RICH_ERROR` | `xpc_alloc` stores the plain class pointer |

Also found: `launchservicesd` handled two clients at once (peer connections target a global queue) and crashed in `xpc_dictionary_get_string`;
fixed in LaunchServices `f4b0c48`.

### Boot test
Private 4 GB VM, UFS copy of dv26.iso with the current darwinator module, rc scripts, runtime libraries, libxpc and runningboardd; five programs opened
at each boot.  No ISO built.  Final series (with the current `lsd` and `launchservicesd`):

| | `mac` | `own`, before the last fix | `own`, final |
|---|---|---|---|
| boots | 3 | 5 | 8 |
| status items | present | present | present |
| programs that died | `QuickLookUIHelper` in every boot | `Notes`, `Calculator`, `System Settings` (2 boots) | none |

Left: one boot of about 25 with `own` stayed at the logo while shutting down (not reproduced, `mac` not measured as often); with the older `lsd` of the
image both libraries saw `ControlCenter` die now and then in libdispatch (`_dispatch_lane_class_dispose`, release of a locked queue), which is not
libxpc's.  Not tested together with `CACHE_LIBS=own` (made the default the same day) and not on a built ISO.
