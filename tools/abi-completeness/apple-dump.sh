#!/bin/sh
# Runs ON A MAC (sh -s over ssh): prints segments and exports of every library that is measured, from the dyld shared cache.
# The output is a full symbol list of Apple's libraries: keep it in a scratch folder, never put it in a repository.
all=$(mktemp /tmp/abi-images.XXXXXX)
dyld_info -all_dyld_cache -uuid 2>/dev/null | grep '^/' | sed 's/ \[.*//' | sort -u > "$all"
F=/System/Library/Frameworks; P=/System/Library/PrivateFrameworks
{
for n in SwiftUI SwiftUICore CoreGraphics CoreText ImageIO WebKit JavaScriptCore Foundation CoreFoundation CoreServices Security SystemConfiguration CFNetwork CoreAudio AppKit; do
	grep -E "^$F/$n\.framework/(Versions/[A-Z]/)?$n\$" "$all"
done
grep -E "^($P/(RenderBox|UIFoundation)\.framework|$F/WebKit\.framework/Versions/A/Frameworks/WebCore\.framework)/" "$all"
grep -E "^$F/Carbon\.framework/.*/HIToolbox\$" "$all"
grep -E "^$F/CoreServices\.framework/Versions/A/Frameworks/" "$all"
grep -E "^/usr/lib/swift/|^/usr/lib/system/|^/usr/lib/(libobjc\.A|libc\+\+\.1|libc\+\+abi|libSystem\.B)\.dylib\$" "$all"
} > "$all.sel"
tr '\n' '\0' < "$all.sel" | xargs -0 dyld_info -segments -exports
rm -f "$all" "$all.sel"
