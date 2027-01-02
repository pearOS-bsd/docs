# Code signing (gap 10 of KERNEL-GAPS.md)

The kernel verifies code signatures and decides what a program may claim, as XNU and AppleMobileFileIntegrity (AMFI) do.
Code: `darwinator/src/codesign.c`; trust cache tool: `iso/tools/trustcache.py`; test: `darwinator/tests/mac/codesign.sh`.

## Evidence

* XNU `xnu-12377.121.6`: `bsd/kern/ubc_subr.c` (`cs_validate_csblob`, hash ranking), `osfmk/kern/cs_blobs.h` (flags,
  formats), `bsd/kern/kern_proc.c` (`csops`).
* AMFI of macOS 26.7.2, decompiled with Zword (`_vnode_check_signature`,
  `StaticPlatformPolicy::processEntitlements`). Entitlement keys every signature may claim: `com.apple.security.*`,
  `com.apple.private.signing-identifier`, `com.apple.developer.hardened-process[.*]`. Soft (validated, no kill):
  `com.apple.application-identifier`, `com.apple.security.application-groups*`. **Every other key is restricted**
  (`CS_KILL`, and `CS_RESTRICT` unless it is `com.apple.developer.*`, `keychain-access-groups` or one of a few
  private ones). The refusal message is "Code has restricted entitlements, but the validation of its code signature
  failed".
* Measured on the Mac VM (`tests/mac/codesign.sh`): `csops` flags for each of these cases, cdhash, the XML that the kernel
  hands out (re-serialized with the DOCTYPE), `EBADEXEC` for the cdhash of an unsigned program, `pidversion` in the audit
  token. The same binaries give **identical output** on darwinator in report mode.
* The Mac VM runs with `amfi_get_out_of_my_way=1`, so the killing itself was not observed there; the enforce rules come
  from the decompiled code.

## Settings

| `kern.darwinator.amfi` | meaning |
|---|---|
| 0 | signatures are not verified |
| **1 (default)** | verified; what would be refused is logged (`dmesg`, `amfi_violations`), nothing is refused |
| 2 | enforced; cannot be lowered while the system runs |

Enforcement kills a program with a bad signature, or with restricted entitlements whose cdhash is in no trust cache;
library validation refuses libraries; entitlement checks of the kernel answer only for a valid signature.

It stays at 1: a pearOS image has no trust cache yet, and most of its binaries are unsigned (x86_64 programs may be
unsigned, as on an Intel Mac, but a platform process then cannot load an unsigned library).

## Trust cache

Apple's format, version 1. `iso/tools/trustcache.py -o /boot/darwinator.tc DIRS...`; in `loader.conf`:

    darwinator_tc_load="YES"
    darwinator_tc_name="/boot/darwinator.tc"
    darwinator_tc_type="darwinator_trustcache"

or, as root, `sysctl kern.darwinator.trustcache_load=/path`, until `kern.darwinator.trustcache_lock=1`.

## Not as on a Mac

| difference | closing it needs |
|---|---|
| Default is report, not enforce | sign every Mach-O of the image, make the trust cache in the image build and in macdeps (Apple's programs), then boot with 2 and fix what is logged |
| Pages are verified at exec and at `F_ADDFILESIGS`, not when paged in; a file changed afterwards is not noticed, and a library mapped without the fcntl is not checked | a pager hook in the kernel |
| Certificate (CMS) signatures are not verified: an Apple-signed or Developer ID program is trusted only through a trust cache | `amfid` (or CoreTrust) checking the chain |
| No provisioning profiles, launch constraints or AMFI local signing | after amfid |
| A root user can add trust caches until they are locked (a Mac takes only Apple-signed ones) | signed trust caches |
| Entitlement values are read from the XML form, a Mac uses the DER form (both hashes are checked) | a DER reader |
| Without any trust cache every signed program is a platform binary (report and off modes) | the trust cache |
| `amfi_check_dyld_policy_self` tells dyld "restricted" only when enforcing | same as above |
| No sandbox enforcement (gap 17), no `get-task-allow` check in `task_for_pid` | separate work |
