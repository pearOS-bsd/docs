#!/bin/sh
# Collects OUR built Mach-O libraries into OUTDIR/<group>/ (groups of measure.py).  Needs gh, a finished image build on the FreeBSD build VM and a Mac.
#   LAB="ssh ... root@host" MAC="ssh ... user@host" REPOS=~/pearOS LAB_WORK=... [LAB_SMALL=...] sh collect-ours.sh OUTDIR
# LAB_WORK: the work folder of iso/build.sh.  LAB_SMALL: an output folder of libsystem (build.sh + small-libs.sh) for the small libraries the image build leaves out.
set -e
mkdir -p "$1"; O=$(cd "$1" && pwd); T=$(cd "$(dirname "$0")" && pwd)
: "${LAB:?}" "${MAC:?}" "${REPOS:=$HOME/pearOS}" "${LAB_WORK:?}" "${LAB_SMALL:=/root/cxxb/out}"
ci() {	# repo artifact file group: the newest artifact of the main branch
	id=$(gh api "repos/pearOS-bsd/$1/actions/artifacts?name=$2&per_page=50" --jq '[.artifacts[]|select(.expired|not)|select(.workflow_run.head_branch=="main")][0]|"\(.id) \(.created_at) \(.workflow_run.head_sha[0:7])"')
	echo "$4: CI artifact $2 of $1, ${id#* }" >> "$O/sources.txt"
	mkdir -p "$O/$4" "$O/zip"; gh api "repos/pearOS-bsd/$1/actions/artifacts/${id%% *}/zip" > "$O/zip/$4.zip"; unzip -oq "$O/zip/$4.zip" "$3" -d "$O/$4"
}
lab() {	# group remote-file...
	g=$1; shift; mkdir -p "$O/$g"
	for f in "$@"; do $LAB "cat $f" > "$O/$g/${f##*/}"; echo "$g: build VM $f, $($LAB "stat -f %Sm -t %F $f")" >> "$O/sources.txt"; done
}
: > "$O/sources.txt"
ci CoreFoundation CoreFoundation-x86_64 CoreFoundation CoreFoundation
ci Security security-framework-x86_64 Security Security
W=$LAB_WORK
lab AppKit $W/open-out/AppKit
lab libobjc $W/runtime-out/libobjc.A.dylib
lab libdispatch $W/runtime-out/libdispatch.dylib
lab libxpc $W/runtime-out/xpc/libxpc.dylib
lab libcxx $W/runtime-out/libc++.1.dylib $W/runtime-out/libc++abi.dylib $W/runtime-out/libunwind.dylib
S=$W/runtime/root/usr/lib
lab libSystem $($LAB "ls $S/system/*.dylib $S/libSystem.B.dylib | grep -v libunwind")
have=$(ls "$O/libSystem")
for f in $($LAB "ls $LAB_SMALL/usr/lib/system/*.dylib"); do
	case ${f##*/} in libdispatch.dylib|libxpc.dylib|libunwind.dylib) continue;; esac
	echo "$have" | grep -qx "${f##*/}" || lab libSystem "$f"
done
sh "$T/build-classes-mac.sh" "$REPOS" "$O" $MAC
for n in UIFoundation Foundation CoreGraphics; do
	echo "$n: git $(git -C "$REPOS/$n" log -1 --format=%h), built on the Mac for this measurement; in no image" >> "$O/sources.txt"
done
python3 "$T/appkit-stubs.py" "$REPOS" > "$O/AppKit.stubs"
rm -rf "$O/zip"
