# ABI completeness

Counts how many of the names Apple's libraries export (macOS 26, x86_64 dyld shared cache) our built Mach-O libraries define.
Result: [development/ABI-COMPLETENESS.md](../../development/ABI-COMPLETENESS.md).

## Run

Needs: a Mac (ssh), the FreeBSD build VM with a finished `iso/build.sh` work folder, `gh`, `llvm-objdump`, and checkouts of
`open`, `UIFoundation`, `Foundation`, `CoreGraphics` that are up to date (`git pull`).

    OUT=$(mktemp -d)
    ssh user@mac 'sh -s' < apple-dump.sh | gzip > "$OUT/apple.txt.gz"
    LAB="ssh root@buildvm" MAC="ssh user@mac" LAB_WORK=/path/of/iso/work sh collect-ours.sh "$OUT/ours"
    python3 measure.py "$OUT/apple.txt.gz" "$OUT/ours"

`apple.txt.gz` is a symbol list of Apple's libraries: keep it outside every repository. Only counts are published.

| file | what it does |
|---|---|
| `apple-dump.sh` | runs on the Mac: `dyld_info -segments -exports` of each measured library |
| `collect-ours.sh` | gathers our dylibs: CI artifacts (CoreFoundation, Security), the build VM, a build on the Mac |
| `build-classes-mac.sh` | builds what only macOS tests build (UIFoundation, Foundation, CoreGraphics) |
| `appkit-stubs.py`, `libSystem.stubs` | the stand-ins that are hand-written in our sources |
| `measure.py` | matches the names and prints the table |

## Rules

* Apple's total: the names a library itself defines. Re-exports of another library, metaclasses, instance variables and `$ld$` markers are left out.
* Kind: ObjC class (`_OBJC_CLASS_$_`), function (address in `__text`, `__stubs` or `__resolver_help`), else data.
* A name of ours counts when it is in the export trie, is not a re-export and is not a stub.
* Stubs: generated ones are found by disassembly (they call `__CFPearStubHit` / `__pear_xpc_stub`); hand-written ones come from
  `open/stubs-extra.m`, `libSystem.stubs` and the two libraries that only answer "nothing" (`libsystem_sandbox`, `libquarantine`).
  A new stub mechanism must be added here, or it is counted as real.
