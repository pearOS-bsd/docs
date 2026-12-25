# AppleKeyStore

The Mac's key store service, as a darwinator kernel service. Code: `darwinator` `src/applekeystore.c`, glue in `src/mach_ipc.c`.

## What works

The kernel service answers the libaks calls in the selector table below. `securityd`'s `keybag.c` and `secd`
(build with `AKS_KERNEL=1 sh build-secd.sh`) in the `Security` repository use Apple's libaks over it.
The unlocked state is shared by all processes.

## What is missing

The DER operations of selector 0x2b (reference keys), device state (0x11), stash, escrow, backup bags, persona bags,
FileVault, smart card and Secure Enclave selectors. They answer `kIOReturnUnsupported`.

## The service

* IOKit node `AppleKeyStore` (class `AppleKeyStore`, under `IOResources`). The user client methods are the selectors below.
  `kern.darwinator.debug=1` logs every call.
* Bags use Apple's key bag format: `DATA{VERS 5, TYPE, UUID, HMCK, WRAP, SALT, ITER 100000, GRCE, CFGF, USID, GRID,
  classes 1 2 3 5..12}` plus `SIGN`. The kernel makes them with the class keys. The passcode key is PBKDF2-HMAC-SHA1
  tangled with the device key, AES key wrap RFC 3394, class 2 an X25519 pair, HMAC-SHA1 SIGN.
* The device key ("UID") is 32 random bytes made once per machine, kept in `/var/db/AppleKeyStore.uid` (root 0600),
  read only by the kernel and never given to a program.
* The system (device) bag is made at first use with no passcode and kept in `/var/db/AppleKeyStore.device.kb`.
* Session bags: a bag made (`create_bag` with session -1) or loaded by a process belongs to the effective user id of
  that process. Handle 0 for a process of that user is that bag, else the device bag. The same bag loaded twice has
  the same handle and lock state. A locked class answers `kIOReturnNotPermitted` (secd turns it into
  `errSecInteractionNotAllowed`). Classes 8 and 11 (always) stay open.
* Callers, sysctl `kern.darwinator.aks_entitlements`:
  * 1 (default): a signed program needs the entitlement of the call, read from its signature (`csops` blob):
    `com.apple.keystore.access-keychain-keys` for wrap, unwrap and ref keys; `keybag.create` for create and save;
    `keybag.load` for load and unload; `lockassertion`; `enable_cache_flow`; any of the device, console or config
    entitlements for unlock and lock. An unsigned program (our own builds) passes.
  * 2: every program is checked.
  * 0: no check.

## Tests

In `Security`:

* `tests/akshost.sh`: the module's code in a user program; its bags open in the user-space key store `src/secd/aks.c`.
* `aksprobe`: the real libaks against the service.
* `tests/aks-scenario.sh`: securityd's calls and secd as the user, with shared lock state.

## How libaks talks to the kernel

From decompiling `AppleKeyStore.framework` of macOS 26.7.2, taken from the loaded shared cache by
`Security/tests/dylibdump.c`.

* The framework opens `IOService:/IOResources/AppleKeyStore` (`IORegistryEntryFromPath`, else
  `IOServiceGetMatchingService("AppleKeyStore")`), calls `IOServiceOpen` type 0, then selector 0 once (it must
  succeed) and keeps the connection.
* Every call is `IOConnectCallMethod(conn, selector, scalarsIn, nIn, structIn, structInSize, scalarsOut, &nOut,
  structOut, &structOutSize)`. The return value is the `aks_return` (IOReturn: 0 success, 0xe00002c2 bad argument,
  0xe00002bc error). A connection that cannot be made is 0xe00002bc.
* Passcodes are not in a struct: the scalars hold the address and length of the caller's buffer, and the kernel reads
  the caller's memory.
* Calls that need more (reference keys, `aks_operation`) use selector 0x2b, with a DER dictionary as input and output
  struct (up to 0x8000 bytes).

## Selectors used by secd, securityd and the keychain

| selector | function | scalars in | struct in | out |
|---|---|---|---|---|
| 0 | open the user client | - | - | - |
| 2 | aks_create_bag | type, session (-1), passcode address, passcode length, second address, second length, flags | - | scalar: handle |
| 3 | aks_save_bag | handle | - | struct (the key bag, up to 0x8000) |
| 4 | aks_unload_bag | handle | - | - |
| 5 | aks_set_system | handle, option, passcode address, length, flags | - | - |
| 6 | aks_load_bag | - | the key bag | scalar: handle |
| 7 | aks_get_lock_state | handle | - | scalar: state |
| 0xa | aks_wrap_key | handle, key class | the key | scalar: class used, struct: wrapped key |
| 0xb | aks_unwrap_key | handle, key class | the wrapped key | struct: the key |
| 0xc | aks_unlock_bag | handle, passcode address, length, options & 1, options | - | - |
| 0xd | aks_lock_bag | handle | - | - |
| 0xe | aks_get_system | (handle) | - | scalar: handle |
| 0xf | aks_change_secret(_with_kek) | 12 scalars (handle, old and new passcode addresses and lengths, flags ...) | - | scalar, struct |
| 0x17 | aks_get_bag_uuid | handle | - | struct: 16 bytes |
| 0x1a | aks_assert_hold | handle, type, timeout | - | - |
| 0x1b | aks_assert_drop | handle, type | - | - |
| 0x28 | aks_generation | handle, option | - | scalar: generation |
| 0x2b | aks_operation: every aks_ref_key_* call | handle | DER parameters | DER result |
| 0x57 | aks_invalidate_bag | - | the key bag | - |
| 0x69 | aks_change_secret_epilogue | 4 scalars | - | - |
| 0xa0 | aks_enable_cache_flow | 1 | - | - |

The list of the framework's 154 call sites (selector, number of scalars, struct directions), with the other selectors
(stash 0x22..0x35, smart card 0x3b..0x3e, Secure Enclave 0x46..0x6b, persona 0x60..0x75, identity 0x79..0x80,
keychain backup 0x81..0x84, volume keys, attestation), is `tests/aks-selectors.txt` in `Security`.
