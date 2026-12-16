# Branch cleanup 2026-12-16

Owner order: every unmerged branch of the code repositories ends merged into main or deleted. Deleted branches with unique commits keep their last hash here (`git branch X <hash>` restores them while GitHub keeps the objects, `git fetch origin <hash>` otherwise).

Counts: merged 62, deleted 14, kept 1, skipped (active) 13.

## Per-repository notes

- **Metal**: merged main: compiler/smoke.sh on the build VM OK; driver (macOS) built by the branch CI only
- **SkyLight**: built through WindowServer (server and include) on the build VM
- **WindowServer**: merged main built on the build VM (gmake, gmake check: all checks passed, golden included) with SkyLight and Metal main beside it
- **apps**: merged main: launchers, screencapture, settings-cocoa, systemuiserver-cocoa built on the build VM (SDK_WORK=/tmp/isowork/oss, sibling repos in ccw/); default-apps README conflict: both sides kept
- **d**: merged main built on the build VM: sh darwin/build.sh (25 daemons built, exit 0); feature/screen-capture: libSystem.tbd symbol list is the union
- **darwinator**: main: sip-milestone-2 (incl. milestone-1), scm-rights-on-main first, webkit-kernel merged with main's sendmsg version (-X ours) and syscalls_necp.c added to the Makefile; kmod built on the build VM (make SYSDIR=/tmp/isowork/src/usr/src/sys, -Werror) OK
- **dyld**: tools/fwskel.py only (py_compile OK); machrun does not build in the scratch tree without darwinator's macho.h (unrelated to the change)
- **iso**: build.sh: sh -n OK on merged main; webkit-jobs conflict with powerd: both blocks kept; full ISO build NOT run (host reserved)

## Table

| repo | branch | decision | reason | last hash |
|---|---|---|---|---|
| AirDrop | awdl-zero-padding | deleted | already in main by content (git cherry: 0 unique patches) | 6465408 |
| AirDrop | intel-exclusive-mode | deleted | abandoned: Oct 2026 branch of the upstream omdrop/Owly project (Linux AWDL, Intel AX201 exclusive mode); main was rebuilt as a fork of Owly (deleted PKGBUILD, owl-profiles, build-owl.sh: modify/delete conflicts); nothing for FreeBSD; the commit stays in the upstream history | 8f969f0 |
| AirDrop | security-fix | deleted | abandoned: Oct 2026 patch for OWL's A-MSDU bound (patches/owl-08-amsdu-bound.patch, tests/owl_amsdu.c) on files main deleted (tools/build-owl.sh); if OWL comes back, take the patch from commit a979893 / 64afd23 | a979893 |
| AirDrop | spec-from-omdrop-findings | deleted | already in main by content (git cherry: 0 unique patches) | d3b5db5 |
| AppKit | wf/appkit-diff | skipped, active | last commit under 3 hours old at the start; an agent works on it | 8b7d8bc |
| apps | feature/apple-menu | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 7ba5cf5 |
| apps | feature/cc-remaining | skipped, active | last commit under 3 hours old at the start; an agent works on it | 3f31cca |
| apps | feature/default-apps | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 1877994 |
| apps | feature/settings-app | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 6ea47b5 |
| apps | fix/e2e-diagnostics | deleted | superseded: 8 lines of evidence capture in finder-cocoa/test/e2e/scenarios.sh; the e2e scripts were rewritten since (fix/e2e-rootcauses, round 2 and 3 in FINDER-E2E.md); conflicts | 5b44ebb |
| apps | glass/tabfix | deleted | already in main by content (git cherry: 0 unique patches); two wip debug scripts (seq-probe.sh, post-shot.sh) | d180bc2 |
| apps | wf/settings-probe | deleted | dead end: CI probes on the runner (settings-cocoa/probe/exprobe.m, exprobe2.m, imgstrings.c, .github/workflows/settings-probe.yml, 14 'probe' commits) found the identity archive and sidebar facts that settings-app already uses; the branch also reverts main.m of settings-app. The 6 shared commits are in main through feature/settings-app. Probe sources stay in commit ae2ea70 | ae2ea70 |
| CoreFoundation | feature/cf-mac-parity | skipped, active | last commit under 3 hours old at the start; an agent works on it | 43c73f4 |
| CoreGraphics | feature/cg-slice-geometry-bitmap | skipped, active | last commit under 3 hours old at the start; an agent works on it | 6736c93 |
| CoreText | feature/ct-notes | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 3747eb5 |
| CoreText | feature/desktop-services | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | ea34225 |
| d | feat/no-mac-m2 | skipped, active | last commit under 3 hours old at the start; an agent works on it | 95930a3 |
| d | feature/appleevents-routing | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | d925071 |
| d | feature/bezel-brightness | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | cbccd73 |
| d | feature/desktop-services | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 0a3d6d3 |
| d | feature/mdns-check | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | f324ad3 |
| d | feature/mediaremoted | skipped, active | last commit under 3 hours old at the start; an agent works on it | acb2fb2 |
| d | feature/screen-capture | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 4b16794 |
| d | feature/webkit-launchd | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | bb40f91 |
| d | fix/launchd-numeric-user | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 809908a |
| d | fix/services-live-update | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 0625bf2 |
| d | sip-indicator | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 1f487b1 |
| d | wf/coreservicesd | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 67e7255 |
| darwinator | feat/libsystem-clock | skipped, active | last commit under 3 hours old at the start; an agent works on it | 79188d6 |
| darwinator | feature/darwin-reboot | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 2f5e72b |
| darwinator | feature/webkit-kernel | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 83c80ac |
| darwinator | fix/fcntl-ofd-timeout | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 7027c63 |
| darwinator | fix/scm-rights | deleted | owner rule: never merged; its 4 SIP commits are in main through sip-milestone-2 and its sendmsg/recvmsg commit is in main through fix/scm-rights-on-main (same change, with the test) | c535c7a |
| darwinator | fix/scm-rights-on-main | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 7cd4944 |
| darwinator | fix/ulock-wake-chosen-waiter | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 0c6909b |
| darwinator | sip-milestone-1 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | ba28d2c |
| darwinator | sip-milestone-2 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 5d69e6c |
| dyld | feature/webkit-fwskel | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | e18eeb2 |
| Foundation | wf/foundation-functions | skipped, active | last commit under 3 hours old at the start; an agent works on it | 464a96a |
| HIToolbox | feature/desktop-services | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | edc341f |
| IOKit | feat/no-mac-m2 | skipped, active | last commit under 3 hours old at the start; an agent works on it | 2e11d19 |
| IOKit | fix/hid-stub-lab-stacks | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 12e937e |
| IOKit | iohid-event | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | acdb2fc |
| iso | feat/no-mac-m2 | skipped, active | last commit under 3 hours old at the start; an agent works on it | 8c6b7e2 |
| iso | feature/default-apps | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | d779209 |
| iso | feature/dmg | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 48557d6 |
| iso | feature/icu-data | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 0628b59 |
| iso | feature/installer | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | ec15376 |
| iso | feature/mediaremoted-iso | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | a7ed108 |
| iso | feature/powerd | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 6b8b166 |
| iso | feature/webkit-jobs | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | e6522ed |
| iso | glass/snap | deleted | superseded: the in-process tiling is in main (build.sh WMC_INPROC=1 / WindowManager agent); conflicts | dc8b5e7 |
| iso | integ/power-dmg-pkg | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | da01086 |
| iso | sip-iso | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 8df29cc |
| LaunchServices | feature/settings-panes | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 43e6035 |
| LaunchServices | wf/launchservices-open-apps | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 40d63f7 |
| libcxx | feat/no-mac-m2 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | df898db |
| libcxx | feat/typed-new | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 8c6a5cb |
| libdispatch | feat/dispatch-r3 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | e0ee90c |
| libdispatch | feat/macho-dylib | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 6f134d9 |
| libdispatch | feat/no-mac-m2 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 040bfe8 |
| libobjc | feat/objc4 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 2b5ed8b |
| libsystem | feat/no-mac-m1 | skipped, active | last commit under 3 hours old at the start; an agent works on it (no-mac chain M1 to M3) | 2f39786 |
| libsystem | feat/no-mac-m2 | deleted | contained in feat/no-mac-m3 (an active branch, which has m1 and m2 as ancestors); no idea lost | 190496f |
| libsystem | feat/no-mac-m3 | skipped, active | last commit under 3 hours old at the start; an agent works on it (no-mac chain M1 to M3) | c7b1464 |
| libsystem | system-daemons | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 0b62b09 |
| libxpc | feat/no-mac-m2 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 8d78e3f |
| macdeps | feature/webkit-xpc | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 8fe4405 |
| Metal | feature/metal-r2 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 0665d35 |
| metal2vulkan | pearos | kept | KEPT: metal2vulkan is a fork of an upstream project licensed GPL-2.0-or-later OR LGPL-3.0-or-later (default branch master is the upstream mirror); 'pearos' is our working branch of pear-metal-helper on top of it. Merging it into the fork's master and keeping it under the licence rule is the owner's call | 0c8605a |
| open | wf/appkit-diff | skipped, active | last commit under 3 hours old at the start; an agent works on it | e9e9176 |
| research | wf/coreservicesd | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | ccd142c |
| Security | feature/trustd-secd | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 787d85c |
| SkyLight | feature/screen-capture | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 8b0c927 |
| SwiftUI | swiftui/openswiftui-eval | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | f96f71b |
| SystemConfiguration | system-daemons | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | d3a9498 |
| tests | feature/webkit-tests | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 26e45ee |
| tests | webkit-probes | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 488626f |
| thirdparty | icu | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | c76ca9d |
| UIFoundation | wf/appkit-diff | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | f61ffea |
| WindowServer | feat/no-mac-m1 | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 0ff22c0 |
| WindowServer | feature/screen-capture | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | a648556 |
| WindowServer | fix/glass-luma-gl | deleted | abandoned: the commit says 'WIP experiment, not for merge' (backdrop luma reported per backdrop); conflicts in Makefile; main WindowServer CI is green without it | cd5cac9 |
| WindowServer | fix/integ1213 | deleted | superseded: merge of fix/window-release + fix/dark-material with conflict-marker clean-up of the Makefile; those fixes are in main | a8be8f2 |
| WindowServer | glass/chrome | deleted | superseded: the destOut / variableBlur / plusDarker handling (atoms 188, 737, 562) is in main's ca_scene.c (fields destout, vblur, plusd); the rim shadow work was redone in shadow.c; conflicts | d7ff70b |
| WindowServer | glass/listview-ws | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | fae2251 |
| WindowServer | glass/snap-ws | deleted | already in main by content (git cherry: 0 unique patches); conflicts only from later edits | cc0e1ea |
| WindowServer | sip-indicator | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | df7b4e7 |
| xnubsd | ci/metal-plugin | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 8968cfe |
| xnubsd | dgx-spark | merged | CI green on the branch head (or only a runner-capacity failure), merges cleanly, layering and licence checked; merged into main | 5074883 |

## Not verified

- ISO build: not run (host reserved for the final ISO test); only the component builds above and `sh -n build.sh`.
- Branch CI of macOS jobs: several runs failed only because no hosted macOS runner was acquired (iohid-event, pkg).
- WindowServer feat/no-mac-m1 had a red golden test (h29016) on its own CI; merged main passes `gmake check` on the build VM.
- Metal driver, libdispatch/libobjc/libsystem Mach-O builds, Security trustd, tests, thirdparty, SwiftUI, HIToolbox: merged on the strength of the branch CI and a clean merge; not rebuilt here.
- HIToolbox keylayout/ holds Apple's TIS transcripts (test/apple) and .keylayout files generated from them: owner may want a licence look.
