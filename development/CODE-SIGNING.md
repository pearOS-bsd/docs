# Code signing (gap 10 of KERNEL-GAPS.md)

The kernel verifies code signatures and decides what a program may claim, as XNU and AppleMobileFileIntegrity (AMFI) do.
Code: `darwinator/src/codesign.c`, `coretrust.c` (certificate signatures); image: `iso/tools/signall.py`, `trustcache.py`;
tests: `darwinator/tests/mac/codesign.sh`, `tests/coretrust/run.sh`.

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

The default stays 1: see "Enforcement" below.

## Certificate signatures

As CoreTrust (`CTEvaluateAMFICodeSignatureCMS`, in the kernel): the `messageDigest` of the signed attributes is the hash of the
primary code directory, the hash agility attribute (`1.2.840.113635.100.9.2`) covers the others, the RSA PKCS#1 v1.5 signature and the
chain are verified up to the Apple Root CA, known by its SHA-256. The result:

| signer (leaf mark) | effect |
|---|---|
| Apple's software (`1.2.840.113635.100.6.22`) and a platform byte in the code directory | platform binary, no trust cache needed |
| Mac App Store (`.6.1.9`) | restricted entitlements honoured |
| Developer ID (`.6.1.13`), other Apple or non-Apple certificates | valid, nothing special |
| wrong signature or digest | the program is invalid |

That is how Apple's programs of the user's Mac (cache disk) are covered: by their own signatures, as on an Intel Mac. No list of
them is made.

## Trust cache

Apple's format, version 1. The image build (`iso/build.sh`) runs `tools/signall.py`: every Mach-O program, library and bundle
without a signature gets an ad-hoc one (existing signatures and entitlements stay), and the cdhashes of all are written to
`/boot/darwinator.tc`, loaded by the loader and locked:

    darwinator_tc_load="YES"
    darwinator_tc_name="/boot/darwinator.tc"
    darwinator_tc_type="darwinator_trustcache"
    kern.darwinator.trustcache_lock="1"

Without the lock, root adds more with `sysctl kern.darwinator.trustcache_load=/path`.

## Enforcement

`AMFI=enforce sh build.sh` puts `kern.darwinator.amfi="2"` in `loader.conf`; on an installed system the same line in
`/boot/loader.conf.local`.

Boot test 2027-01-02 (test image of 2027-01-01 with a rebuilt kernel, all its 645 unsigned Mach-O files signed, 633 cdhashes,
level 2): login window, login with the password, full desktop (`desktopcheck.sh`), 84 applications started, 0 violations; a tampered program
is killed. The daemons keep pearOS' libraries (before platform binaries were exempted from the DYLD restriction, trustd, securityd,
cfprefsd and others silently fell back to the cache's libraries).
Seen and not looked into: with `smbios product=wsbsd-gl` the VM with the rebuilt kernel reboots at the `gpu` boot task (the login test ran with
`wsbsd_gpu_enable="NO"`).

Not the default yet: that image has neither the Mach-O WindowServer nor the HID driver job that `build.sh` makes today, so the
boot of the current image under enforcement is not proven. Make it the default (`AMFI:-enforce`) when the boot test of a
current image passes with it.

## Not as on a Mac

| difference | closing it needs |
|---|---|
| Default is report, not enforce | a boot test of a current image with `AMFI=enforce` |
| Pages are verified at exec and at `F_ADDFILESIGS`, not when paged in; a file changed afterwards is not noticed, a library mapped without the fcntl is not checked, and the dyld shared cache is not verified | a pager hook in the kernel |
| Platform binaries keep `DYLD_*` variables (a Mac ignores them for restricted and hardened ones) | pearOS substituting its libraries in dyld instead of with the variables |
| Certificate signatures: no dates or revocation, elliptic curve keys are not verified | CoreTrust's rest |
| Developer ID programs with restricted entitlements are refused even with an `embedded.provisionprofile` | provisioning profiles (amfid's part) |
| No `amfid` daemon (the kernel decides alone), no launch constraints, no AMFI local signing | amfid |
| No provisioning profiles, launch constraints or AMFI local signing | after amfid |
| Trust caches are not signed (a Mac takes only Apple-signed ones); the image locks them at boot | signed trust caches |
| Entitlement values are read from the XML form, a Mac uses the DER form (both hashes are checked) | a DER reader |
| Without any trust cache every signed program is a platform binary (report and off modes) | nothing for an image: it has one |
| `amfi_check_dyld_policy_self` tells dyld "restricted" only when enforcing | enforcement as default |
| No sandbox enforcement (gap 17), no `get-task-allow` check in `task_for_pid` | separate work |
