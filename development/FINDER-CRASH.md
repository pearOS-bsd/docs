# AttributeGraph in the glass Finder: two XNU behaviours it needs

The Finder linked against SDK 26 runs SwiftUI inside AppKit's glass controls. AttributeGraph depends on two
darwinator behaviours. Without them it aborts with `AG::precondition_failure` ("attribute failed to set an
initial value: N, DynamicContainerInfo<DynamicLayoutViewAdaptor>") when its node table grows, typically while
the second window of a Finder is being built.

## mach_vm_remap with copy == FALSE shares pages

`AG::data::table::grow_region` maps a region four times as big, calls `mach_vm_remap(self, &new, old_size, 0,
VM_FLAGS_OVERWRITE, self, old_base, FALSE, ...)` to put the old pages at the start of it, and keeps the old
region mapped. The rule that is running holds a pointer into the old region, while writes go through the new
one. Both addresses must show the same pages.

darwinator does this in `vm_remap_share` (`src/mach_ipc.c`): for an anonymous writable source the object behind
it is mapped at the target as a second shared mapping. The source may span several map entries and has no size
limit. File mappings and read-only pages are copied.

## madvise advice numbers differ

AttributeGraph calls `madvise` with `MADV_FREE_REUSABLE` (7) and `MADV_FREE_REUSE` (8) on table pages. On
FreeBSD 7 is `MADV_AUTOSYNC` and 8 is `MADV_NOCORE`, and `NOCORE` on part of a mapping splits it into several
map entries. `darwin_madvise` (`src/syscalls_more.c`) ignores the Mac advice values 6 to 10
(`ZERO_WIRED_PAGES`, `FREE_REUSABLE`, `FREE_REUSE`, `CAN_REUSE`, `PAGEOUT`). Values 0 to 5 are the same on both
systems.

## Tests

* Kernel: `tests/macho-toolchain/vmremap` in darwinator (also run by `tests/run.sh` when a Mac dyld is
  installed): `sh build.sh OUT; OUT/vmremap` prints five lines ending in `shared`.
* Finder: `apps/finder-cocoa/test/e2e/open-close-cycles.sh 30` opens and closes a window 30 times and checks
  that the pid stays and no `/tmp/finder-crash.txt` appears.

## Crash report

`apps/finder-cocoa/FCCrash.m` writes `/tmp/finder-crash.txt`: the call stack, the strings it points at (the
failure message and rule type), the AG update stacks of the thread and the node table. A fault while dumping is
noted and skipped, and the process dies of the first signal. Test: `finder-cocoa/test/crash/run.sh` (CI
`finder-cocoa`). The dump reads AttributeGraph offsets of one macOS build (26.7.2).

## Column view does not scroll by itself

`-[NSBrowser scrollColumnToVisible:]` does nothing under the glass AppKit (cause not known; the classic AppKit
path is not affected). `-[FCColumnContent showLastColumn:]` calls it and, if the last column is still not
visible, scrolls with `-[NSClipView scrollToPoint:]` and `reflectScrolledClipView:`.
