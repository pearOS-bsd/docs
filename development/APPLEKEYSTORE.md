# AppleKeyStore: the key store service of the Mac, as a darwinator kernel service

Branch `feat/applekeystore` of darwinator (not merged), `Security` `feat/secd-full` for the tests.  Status (2026-12-23): selector map done; the kernel service answers the calls of the Mac's libaks listed below; `securityd`'s `keybag.c` (branch `feat/securityd-aks` of Security, based on `feat/securityd-full`) and `secd` (`AKS_KERNEL=1 sh build-secd.sh`) use Apple's libaks over it; the unlocked state is shared by all processes.  Not done: the DER operations of selector 0x2b (reference keys), device state (0x11), stash, escrow, backup bags, persona bags, FileVault, smart card, Secure Enclave selectors: they answer kIOReturnUnsupported.

## The service (darwinator `src/applekeystore.c`, glue in `mach_ipc.c`)
* IOKit node `AppleKeyStore` (class `AppleKeyStore`, under `IOResources`), user client methods = selectors below; `kern.darwinator.debug=1` logs every call.
* Bags: Apple's key bag format (`DATA{VERS 5, TYPE, UUID, HMCK, WRAP, SALT, ITER 100000, GRCE, CFGF, USID, GRID, classes 1 2 3 5..12}` + `SIGN`), made in the kernel with the class keys, passcode key = PBKDF2-HMAC-SHA1 tangled with the device key, AES key wrap RFC 3394, class 2 an X25519 pair, HMAC-SHA1 SIGN.  The device key ("UID"): 32 random bytes made once per machine and kept in `/var/db/AppleKeyStore.uid` (root 0600), read only by the kernel and never given to a program.  The system (device) bag is made at the first use with no passcode and kept in `/var/db/AppleKeyStore.device.kb`.
* Session bags: a bag made (create_bag with session -1) or loaded by a process belongs to the effective user id of that process; handle 0 (session) of a process of that user is that bag, else the device bag.  The same bag loaded twice is the same handle with its lock state.  A locked class answers kIOReturnNotPermitted (secd turns it into errSecInteractionNotAllowed), class 8 and 11 (always) stay open.
* Callers: `kern.darwinator.aks_entitlements` 1 (default): a program with a code signature needs the entitlement of the call (`com.apple.keystore.access-keychain-keys` for wrap/unwrap/ref keys, `keybag.create` for create/save, `keybag.load` for load/unload, `lockassertion`, `enable_cache_flow`, any of the device / console / config entitlements for unlock and lock), read from its real signature (`csops` blob); an unsigned program (our own builds: no signing tool on the VM) passes.  2: every program is checked.  0: no check.
* Tests: `Security/tests/akshost.sh` (the module's code in a user program; its bags open in the user-space key store `src/secd/aks.c`), `aksprobe` (the real libaks against the service), `tests/aks-scenario.sh` (securityd's calls and secd as the user, lock state shared).


## How libaks talks to the kernel (decompiled from the Mac's AppleKeyStore.framework, macOS 26.7.2, taken from the loaded shared cache by `Security/tests/dylibdump.c`)
* The framework opens `IOService:/IOResources/AppleKeyStore` (`IORegistryEntryFromPath`; else `IOServiceGetMatchingService("AppleKeyStore")`), `IOServiceOpen` type 0, then calls **selector 0** once ("open userclient": it must succeed) and keeps the connection.
* Every call is `IOConnectCallMethod(conn, selector, scalarsIn, nIn, structIn, structInSize, scalarsOut, &nOut, structOut, &structOutSize)`; the return value of the call is the `aks_return` (IOReturn values: 0 success, 0xe00002c2 bad argument, 0xe00002bc error, ...).  A connection that cannot be made is 0xe00002bc.
* Passcodes are **not** in a struct: the scalars hold the address and length of the caller's buffer (the kernel reads the caller's memory).
* Calls that need more (reference keys, `aks_operation`) use one selector, **0x2b**, with a DER dictionary as input and output struct (up to 0x8000 bytes).

## Selectors of the functions secd, securityd and the keychain need (scalars in; struct in / out)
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

The complete list of the 154 call sites of the framework (selector, number of scalars, struct directions), with the other selectors (stash 0x22..0x35, smartcard 0x3b..0x3e, secure enclave 0x46..0x6b, persona 0x60..0x75, identity 0x79..0x80, key chain backup 0x81..0x84, volume keys, attestation, ...), is in `tests/aks-selectors.txt` of the Security repository.
