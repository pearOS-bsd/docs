# AppleKeyStore: the key store service of the Mac, as a darwinator kernel service

Branch `feat/applekeystore` of darwinator (not merged), `Security` `feat/secd-full` for the tests.  Status: selector map done (this page), service in progress.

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
