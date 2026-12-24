#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Per-library table of /usr/lib/system.  usr-lib-system.py APPLE_DIR OURS_DIR CMDS_ROOT BOOT_DIR

APPLE_DIR: the libraries extracted from the dyld cache (ipsw dyld extract CACHE /usr/lib/system/X.dylib), kept outside every repository.
OURS_DIR:  our built libraries (usr/lib of the build: libSystem.B.dylib, system/*.dylib).  CMDS_ROOT: the tree of pearOS-bsd/cmds.
BOOT_DIR:  our early-boot Mach-O programs (launchd, notifyd, distnoted, opendirectoryd).  Prints only counts."""
import os, re, subprocess, sys

OBJDUMP, NM = os.environ.get("OBJDUMP", "llvm-objdump"), os.environ.get("NM", "llvm-nm")
BOOT = ("launchd", "notifyd", "distnoted", "opendirectoryd")
# source of each library: "open" = Apple or LLVM open source usable by us, "closed" = no usable source
SOURCE = {
    "libcache": "closed", "libcommonCrypto": "open (CommonCrypto; corecrypto under it is not usable)", "libcompiler_rt": "open (LLVM)",
    "libcopyfile": "open", "libcorecrypto": "closed (published for review only)", "libdispatch": "open", "libdyld": "open (dyld)",
    "libkeymgr": "open (keymgr)", "libkxld": "open (xnu)", "liblaunch": "partly (launchd-842)", "libmacho": "open (cctools)",
    "libquarantine": "closed", "libremovefile": "open", "libsystem_asl": "open (syslog)", "libsystem_blocks": "open (libclosure)",
    "libsystem_c": "open (Libc)", "libsystem_collections": "open (Libc)", "libsystem_configuration": "open (configd)",
    "libsystem_containermanager": "closed", "libsystem_coreservices": "closed", "libsystem_darwin": "closed",
    "libsystem_darwindirectory": "closed", "libsystem_dnssd": "open (mDNSResponder)", "libsystem_eligibility": "closed",
    "libsystem_featureflags": "closed", "libsystem_info": "open (Libinfo)", "libsystem_kernel": "open (xnu)", "libsystem_m": "open (Libm) partly",
    "libsystem_malloc": "open (libmalloc)", "libsystem_networkextension": "closed", "libsystem_notify": "open (Libnotify)",
    "libsystem_platform": "open (libplatform)", "libsystem_pthread": "open (libpthread)", "libsystem_sandbox": "closed",
    "libsystem_sanitizers": "closed", "libsystem_secinit": "closed", "libsystem_symptoms": "closed", "libsystem_trace": "closed",
    "libsystem_trial": "closed", "libunc": "closed", "libunwind": "open (LLVM)", "libxpc": "closed (ours is written)",
}
# whole libraries of ours whose functions only answer "nothing"
STUB_LIBS = {"libsystem_sandbox", "libquarantine", "libsystem_darwin"}


def run(*a):
    return subprocess.run(a, capture_output=True, text=True, check=True).stdout


def exports(path):
    """names the library defines itself (re-exports and $ld$ markers left out)"""
    out = run(OBJDUMP, "--macho", "--exports-trie", path)
    return {s[1] for s in (l.split() for l in out.splitlines()) if len(s) > 1 and s[0].startswith("0x") and not s[1].startswith("$ld$")}


def libs(top):
    found = {}
    for r, _, fs in os.walk(top):
        for f in fs:
            if f.endswith(".dylib"):
                found[f[:-6]] = os.path.join(r, f)
    return found


def machos(top, only=None):
    for r, _, fs in os.walk(top):
        for f in fs:
            p = os.path.join(r, f)
            if (only is None or f in only) and not os.path.islink(p) and open(p, "rb").read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
                yield p


def imports(path):
    out = run(NM, "-m", "-u", "--arch=x86_64", path)
    return {m[1] for m in re.finditer(r"external (\S+)", out)}


def main():
    apple, ours = libs(sys.argv[1]), libs(sys.argv[2])
    theirs = {n: exports(p) for n, p in apple.items()}
    mine = {n: exports(p) for n, p in ours.items() if n in theirs}
    anywhere = set().union(*(exports(p) for p in ours.values()))
    cmds = set().union(*(imports(p) for p in machos(sys.argv[3])))
    boot = set().union(*(imports(p) for p in machos(sys.argv[4], BOOT)))
    init = imports(apple.pop("libSystem.B"))
    theirs.pop("libSystem.B")
    print("| library | source | Apple | ours | missing | commands need / missing | boot need / missing | libSystem init imports / missing |")
    print("|---|---|---|---|---|---|---|---|")
    tot = [0, 0]
    rows = []
    for n, t in theirs.items():
        have = mine.get(n, set()) & t
        tot[0] += len(t)
        tot[1] += len(have)
        need = []
        for want in (cmds, boot, init):
            w = want & t
            need.append((len(w), len(w - anywhere)))
        rows.append((n, len(t), len(have), need))
    # order: what boot, init and the commands miss first, then what they use, then by missing names
    rows.sort(key=lambda r: (-sum(m for _, m in r[3]), -sum(w for w, _ in r[3]), -(r[1] - r[2]), r[0]))
    for n, t, h, need in rows:
        mark = " (answers nothing)" if n in STUB_LIBS and h else ""
        cells = " | ".join(f"{w} / {m}" if w else "-" for w, m in need)
        print(f"| {n} | {SOURCE.get(n, '?')} | {t} | {h}{mark} | {t - h} | {cells} |")
    print(f"| **total** | | {tot[0]} | {tot[1]} | {tot[0] - tot[1]} | | | |")


if __name__ == "__main__":
    main()
