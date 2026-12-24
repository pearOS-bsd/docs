#!/bin/sh
# Builds on a Mac, under Apple's real names, the parts of our frameworks that no image ships (they are tested on macOS only):
# UIFoundation, Foundation and CoreGraphics.  Nothing is installed; the dylibs are only read.
# Foundation's sources only compile beside Apple's headers with their test prefixes (pear_, PF); measure.py takes them off again.
#   sh build-classes-mac.sh REPOS OUTDIR [ssh command words for the Mac ...]     (OUTDIR/<group>/<group>)
P=$1; O=$2; shift 2
R=/tmp/abi-build.$$
"$@" "mkdir -p $R"
tar -C "$P" --exclude=test --exclude=tools -cf - UIFoundation/src Foundation/ours CoreGraphics/src CoreGraphics/include | "$@" "tar -C $R -xf -"
CL="clang -arch x86_64 -w -dynamiclib -undefined dynamic_lookup"
"$@" "cd $R && $CL -fobjc-arc -IUIFoundation/src UIFoundation/src/*.m -framework Foundation -framework AppKit -o UIFoundation.out || echo FAILED UIFoundation >&2
cd Foundation/ours && $CL -fobjc-arc -DPEAR_FN_PREFIX=pear_ -DPEAR_CLASS_PREFIX=PF -Ifunctions/include -Ifunctions/test -Iclasses/include -Iclasses/src -Idecompiled/src functions/src/*.m classes/src/*.m decompiled/src/*.m -framework Foundation -o ../../Foundation.out || echo FAILED Foundation >&2
cd $R/CoreGraphics && $CL -std=gnu11 -DPCG_USE_CF -DPCG_HAVE_CF -Iinclude -Isrc src/*.c -framework CoreFoundation -o ../CoreGraphics.out || echo FAILED CoreGraphics >&2"
for n in UIFoundation Foundation CoreGraphics; do mkdir -p "$O/$n"; "$@" "cat $R/$n.out" > "$O/$n/$n"; done
"$@" "rm -rf $R"
