#!/usr/bin/env python3
"""How much of Apple's exported names our built libraries define.  measure.py APPLE_DUMP[.gz] OURS_DIR [--markdown]

APPLE_DUMP: output of apple-dump.sh.  OURS_DIR: output of collect-ours.sh (one folder of Mach-O files for each group).
A name counts when it is in the export trie of our binary, is not a re-export and is not a known stub.  Only counts are printed."""
import gzip, os, re, subprocess, sys

OBJDUMP = os.environ.get("OBJDUMP", "llvm-objdump")
FW = r"/(%s)\.framework/(Versions/\w/)?(%s)$"


def fw(*names):
    n = "|".join(names)
    return r"^/System/Library/(Private)?Frameworks" + FW % (n, n)


# (group, row title, yellow box of the site, regex of Apple's images)
GROUPS = [
    ("SwiftUI", "SwiftUI + SwiftUICore", "SwiftUI", fw("SwiftUI", "SwiftUICore")),
    ("RenderBox", "RenderBox", "RenderBox", fw("RenderBox")),
    ("HIToolbox", "HIToolbox", "HIToolbox", r"/Carbon\.framework/.*/HIToolbox$"),
    ("UIFoundation", "UIFoundation", "Text system", fw("UIFoundation")),
    ("CoreGraphics", "CoreGraphics", "Core Graphics", fw("CoreGraphics")),
    ("CoreText", "CoreText", "Core Text", fw("CoreText")),
    ("ImageIO", "ImageIO", "Image I/O", fw("ImageIO")),
    ("WebKit", "WebKit + WebCore + JavaScriptCore", "WebKit", r"^/System/Library/Frameworks/(WebKit|JavaScriptCore)\.framework/"),
    ("AppKit", "AppKit", "(blue, partial)", fw("AppKit")),
    ("Foundation", "Foundation", "Foundation", fw("Foundation")),
    ("CoreFoundation", "CoreFoundation", "Core Foundation", fw("CoreFoundation")),
    ("CoreServices", "CoreServices (with its sub-frameworks)", "Core Services", r"^/System/Library/Frameworks/CoreServices\.framework/"),
    ("Security", "Security", "Security", fw("Security")),
    ("SystemConfiguration", "SystemConfiguration", "System Configuration", fw("SystemConfiguration")),
    ("CFNetwork", "CFNetwork", "CFNetwork", fw("CFNetwork")),
    ("CoreAudio", "CoreAudio", "Core Audio", fw("CoreAudio")),
    ("Swift", "Swift runtime and overlays (/usr/lib/swift)", "Swift runtime", r"^/usr/lib/swift/"),
    ("libobjc", "libobjc", "runtime", r"^/usr/lib/libobjc\.A\.dylib$"),
    ("libdispatch", "libdispatch", "runtime", r"/libdispatch\.dylib$"),
    ("libxpc", "libxpc", "runtime", r"/libxpc\.dylib$"),
    ("libcxx", "libc++, libc++abi, libunwind", "runtime", r"/(libc\+\+\.1|libc\+\+abi|libunwind)\.dylib$"),
    ("libSystem", "libSystem (the rest of /usr/lib/system)", "runtime", r"^/usr/lib/(libSystem\.B\.dylib$|system/(?!libdispatch|libxpc|libunwind))"),
]
# whole libraries of ours that only answer "nothing to do"
STUB_LIBS = {"libsystem_sandbox.dylib", "libquarantine.dylib"}
KINDS = ("functions", "data", "classes")


def apple(path):
    """image path -> {name: kind}"""
    op = gzip.open if path.endswith(".gz") else open
    images, image, mode, base, code = {}, None, None, 0, []
    for line in op(path, "rt", errors="replace"):
        m = re.match(r"^(/.+?) \[\w+\]:$", line)
        if m:
            if m[1] != image:
                image, code = m[1], []
                images.setdefault(image, {})
            continue
        s = line.split()
        if line.startswith("    -"):
            mode, seg = s[0].rstrip(":"), None
        elif mode == "-segments" and s:
            if s[0].startswith("0x") and len(s) > 2 and s[1].startswith("__") and s[1].isupper():
                seg = s[1]
                if seg == "__TEXT":
                    base = int(s[0], 16)
            elif seg == "__TEXT" and len(s) == 3 and s[1] in ("__text", "__stubs", "__resolver_help"):
                # dyld_info prints a section address of a cache image with the segment base added once more
                start = int(s[0], 16) - 2 * base
                code.append((start, start + int(s[2])))
        elif mode == "-exports" and s:
            if s[0].startswith("0x"):
                name, off = s[1], int(s[0], 16)
                if name.startswith(("_OBJC_METACLASS_$_", "_OBJC_IVAR_$_", "_OBJC_EHTYPE_$_", "$ld$")):
                    continue
                kind = "classes" if name.startswith("_OBJC_CLASS_$_") else "functions" if any(a <= off < b for a, b in code) else "data"
                images[image][name] = kind
    return images


def exports(path):
    out = subprocess.run([OBJDUMP, "--macho", "--exports-trie", path], capture_output=True, text=True, check=True).stdout
    return {s[1] for s in (l.split() for l in out.splitlines()) if len(s) > 1 and s[0].startswith("0x")}


def marker_stubs(path):
    """functions whose body calls a stub reporter (generated stub files of CoreFoundation and libxpc)"""
    out = subprocess.run([OBJDUMP, "--macho", "--disassemble", path], capture_output=True, text=True, check=True).stdout
    found, name = set(), None
    for line in out.splitlines():
        if line.endswith(":") and not line[0].isspace():
            name = line[:-1]
        elif "___CFPearStubHit" in line or "___pear_xpc_stub" in line:
            found.add(name)
    return found


def unprefix(name):
    """Foundation is built with the prefixes of its tests (pear_ functions and constants, PF classes)"""
    return re.sub(r"^_OBJC_CLASS_\$_PF(NS)?", "_OBJC_CLASS_$_NS", re.sub(r"^_pear_", "_", name))


def listed(path):
    if not os.path.exists(path):
        return set()
    with open(path) as f:
        return {l.strip() for l in f if l.strip() and not l.startswith("#")}


def main():
    images, ours_dir = apple(sys.argv[1]), sys.argv[2]
    here = os.path.dirname(os.path.abspath(__file__))
    rows = []
    for group, title, box, pattern in GROUPS:
        theirs, n = {}, 0
        for image, names in images.items():
            if re.search(pattern, image) and not image.startswith("/System/iOSSupport"):
                theirs.update(names)
                n += 1
        d = os.path.join(ours_dir, group)
        mine, stubs = set(), set()
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            e = exports(os.path.join(d, f))
            if group == "Foundation":
                e = {unprefix(s) for s in e}
            mine |= e
            if f in STUB_LIBS:
                stubs |= e
            if group in ("CoreFoundation", "libxpc"):
                stubs |= marker_stubs(os.path.join(d, f))
        stubs |= listed(os.path.join(here, group + ".stubs")) | listed(os.path.join(ours_dir, group + ".stubs"))
        real = {k: sum(1 for s, t in theirs.items() if t == k and s in mine and s not in stubs) for k in KINDS}
        total = {k: sum(1 for t in theirs.values() if t == k) for k in KINDS}
        nstub = sum(1 for s in theirs if s in mine and s in stubs)
        rows.append((title, box, n, real, total, nstub))
    print("| library | box on the site | functions | data | ObjC classes | total | real | stubs |")
    print("|---|---|---|---|---|---|---|---|")
    for title, box, n, real, total, nstub in rows:
        r, t = sum(real.values()), sum(total.values())
        cells = " | ".join(f"{real[k]} / {total[k]}" for k in KINDS)
        pct = f"{100 * r / t:.1f} %" if t else "no image"
        print(f"| {title} | {box} | {cells} | {r} / {t} | {pct} | {nstub} |")


if __name__ == "__main__":
    main()
