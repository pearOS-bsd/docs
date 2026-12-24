# How complete our libraries are against Apple's ABI

Measured **2026-12-24** against **macOS 26.7.2** (25G332), x86_64 dyld shared cache. Method and script:
[tools/abi-completeness](../tools/abi-completeness/README.md).

**This counts exported names, not behaviour.** A name that is exported and not a stub may still behave differently from Apple's,
do only part of the work, or be untested. The percentages are an upper bound of how much of each library is there.
Objective-C methods are not exported names: a class counts as one name however few of its methods exist. Private names count like public ones.

Cells are "ours / Apple's". "stubs" are names we export that do nothing: they are not in "real".

| library | box on the site | functions | data | ObjC classes | total | real | stubs |
|---|---|---|---|---|---|---|---|
| SwiftUI + SwiftUICore | SwiftUI | 0 / 34376 | 0 / 31085 | 0 / 34 | 0 / 65495 | 0.0 % | 0 |
| RenderBox | RenderBox | 0 / 198 | 0 / 80 | 0 / 25 | 0 / 303 | 0.0 % | 0 |
| HIToolbox | HIToolbox | 0 / 1093 | 0 / 104 | 0 / 0 | 0 / 1197 | 0.0 % | 0 |
| UIFoundation | Text system | 0 / 61 | 3 / 273 | 12 / 123 | 15 / 457 | 3.3 % | 0 |
| CoreGraphics | Core Graphics | 214 / 3286 | 6 / 927 | 0 / 8 | 220 / 4221 | 5.2 % | 0 |
| CoreText | Core Text | 0 / 496 | 0 / 503 | 0 / 8 | 0 / 1007 | 0.0 % | 0 |
| ImageIO | Image I/O | 0 / 327 | 0 / 6195 | 0 / 0 | 0 / 6522 | 0.0 % | 0 |
| WebKit + WebCore + JavaScriptCore | WebKit | 0 / 21750 | 0 / 3632 | 0 / 204 | 0 / 25586 | 0.0 % | 0 |
| AppKit | (blue, partial) | 12 / 3006 | 2004 / 4185 | 221 / 664 | 2237 / 7855 | 28.5 % | 11 |
| Foundation | Foundation | 44 / 7304 | 80 / 7119 | 11 / 349 | 135 / 14772 | 0.9 % | 0 |
| CoreFoundation | Core Foundation | 1525 / 1829 | 1139 / 1147 | 41 / 41 | 2705 / 3017 | 89.7 % | 303 |
| CoreServices (with its sub-frameworks) | Core Services | 0 / 3349 | 0 / 1705 | 0 / 83 | 0 / 5137 | 0.0 % | 0 |
| Security | Security | 1468 / 2405 | 1718 / 2081 | 5 / 54 | 3191 / 4540 | 70.3 % | 0 |
| SystemConfiguration | System Configuration | 0 / 571 | 0 / 554 | 0 / 0 | 0 / 1125 | 0.0 % | 0 |
| CFNetwork | CFNetwork | 0 / 464 | 0 / 389 | 0 / 50 | 0 / 903 | 0.0 % | 0 |
| CoreAudio | Core Audio | 0 / 578 | 0 / 63 | 0 / 1 | 0 / 642 | 0.0 % | 0 |
| Swift runtime and overlays (/usr/lib/swift) | Swift runtime | 0 / 25298 | 0 / 20032 | 0 / 23 | 0 / 45353 | 0.0 % | 0 |
| libobjc | runtime | 346 / 346 | 55 / 55 | 3 / 3 | 404 / 404 | 100.0 % | 0 |
| libdispatch | runtime | 318 / 318 | 40 / 40 | 25 / 25 | 383 / 383 | 100.0 % | 0 |
| libxpc | runtime | 667 / 667 | 131 / 131 | 1 / 1 | 799 / 799 | 100.0 % | 0 |
| libc++, libc++abi, libunwind | runtime | 1636 / 1636 | 760 / 760 | 0 / 0 | 2396 / 2396 | 100.0 % | 0 |
| libSystem (the rest of /usr/lib/system) | runtime | 4931 / 7988 | 137 / 307 | 0 / 1 | 5068 / 8296 | 61.1 % | 26 |

## Where ours is, and whether the image uses it

| library | what was measured | used by pearOS today |
|---|---|---|
| CoreFoundation | CI artifact `CoreFoundation-x86_64`, 6a2c0f8 | no (installed aside in `/usr/local/lib/pearos-cf`; Apple's is used) |
| Security | CI artifact `security-framework-x86_64`, f9bb66a | no (Apple's framework; our trustd, secd, securityd are used) |
| AppKit | `/open/AppKit` of the image build of 2026-12-24 | only for the programs started on `/open`; Apple's by default |
| CoreGraphics | `CoreGraphics/src`, built on the Mac | no |
| Foundation | `Foundation/ours`, built on the Mac (test prefixes removed) | no |
| UIFoundation | `UIFoundation/src`, built on the Mac | no |
| libobjc, libdispatch, libc++, libxpc | image build of 2026-12-24 | yes |
| libSystem | image build of 2026-12-24 (nine libraries); the small libraries from a build of 2026-12-19 | no |

0 % means we build no library for it. It does not mean nothing was done around it: HIToolbox has a keyboard layout tool,
SystemConfiguration has `configd` (the daemon, not the framework), CoreAudio has `coreaudiod`, SwiftUI has tests, WebKit is an unbuilt fork.

## Limits

* `TextCore` does not exist in this cache: the site's "Text system" box is measured as UIFoundation.
* Names we define in a different library than Apple's are not counted: our CoreFoundation has 30 names that Apple puts in Foundation;
  our AppKit has 141 that Apple puts in UIFoundation and 15 of CoreText.
* The ELF compatibility frameworks of the GNUstep path (`/System/Library/Frameworks` in the image) use another ABI and are not counted.
* Stubs are only those the script knows about. A hand-written function that answers "not available" or returns a fixed value counts as real
  (the Security framework has no stub list at all).
* String constants in AppKit are counted as real when generated from the Mac's values; values were not re-checked here.
* libSystem includes `libdyld`, built from Apple's source. libSystem is the default build, without `PEAR_EXTERNAL`.
* "100 %" for libobjc, libdispatch, libxpc and libc++ is about names only.
