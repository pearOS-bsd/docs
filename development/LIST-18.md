# The 18 points: running without the Mac cache disk

The list of what has to be ours before pearOS needs no file from a Mac. Audited on 2026-12-29 from the repositories,
their CI on `main`, these docs and the recorded state. Per library detail: [NO-MAC-INVENTORY.md](NO-MAC-INVENTORY.md),
[CACHE-FREE.md](CACHE-FREE.md), [CACHE-LIBRARIES.md](CACHE-LIBRARIES.md).

"Done" means ours is the default in the image scripts and was checked against the Mac. No ISO holds all of it yet.
Effort is one agent's working time, an estimate.

## Ranked, easiest to hardest

| rank | point | state | missing (counted) | effort |
|---|---|---|---|---|
| 1 | 5 cfprefsd | done | 0 | 0 |
| 2 | 8 libxpc | done, default | 0 of 800 names; 1 unexplained shutdown stall in about 25 boots | 0 |
| 3 | 2 certificates, Valid database | done; trustd CI red | 1 red workflow | hours |
| 4 | 1 ICU, feature flags, time zones, language id | done | 1 boot check (`langid.inv`) | hours |
| 5 | 6 Swift runtime | default in the image scripts; CI red | 2 red workflows; Core 98.7 %, UniformTypeIdentifiers 92 %, os 15 % of Apple's names; `swift-inspect dump-*` | hours for CI, days for names |
| 6 | 4 coreservicesd | ours, default | 1 routine (10051), 2 factories, directory trees above 16 entries, 1 end-to-end Finder run | 1-2 days |
| 7 | 3 fonts | ours, default | 3 script groups (CJK, emoji, symbols), 1 boot check | 1-2 days |
| 8 | 18 Metal | compute and render work in a VM | off by default; hardware drivers not checked | days |
| 9 | 12 CoreServices, LaunchServices | daemons `lsd`, `launchservicesd`; LaunchServices CI red | 1 red workflow; both frameworks (CoreServices repository empty) | hours for CI, weeks |
| 10 | 9 Security.framework | builds, cannot load | 417 of 1449 bound names; 1398 of 4594 exports; 67 of 777 files do not compile | weeks |
| 11 | 7 Core Foundation | built aside, not used | 201 stubs; 1585 of 2785 methods; Dock and Finder do not start on it | weeks |
| 12 | 10 SystemConfiguration, CFNetwork | `configd` built from Apple's source | 2 frameworks (CFNetwork has no open source) | weeks, months for CFNetwork |
| 13 | 11 ImageIO, CoreAudio client | `coreaudiod` works | 2 frameworks (ImageIO repository empty) | weeks to months |
| 14 | 15 WebKit | analysed, not built | the whole build; depends on points 7, 10, 11, 13, 14 | months |
| 15 | 17 SwiftUI (other agents) | unmodified test program runs | 2498 of 3598 imported symbols; not the system SwiftUI | months |
| 16 | 14 CoreText, CoreGraphics | CoreGraphics slice | 172 of 727 public CoreGraphics functions; CoreText 0 | months |
| 17 | 13 Foundation | exported functions and constants | the classes | months to years |
| 18 | 16 HIToolbox, text system, AppKit | keyboard layouts, first text classes, part of AppKit | HIToolbox code, most of UIFoundation and AppKit | years |

libSystem is not one of the 18 points: it is built and installed aside, not the default
([USR-LIB-SYSTEM.md](USR-LIB-SYSTEM.md)).

## Red workflows on `main`

| repository | workflow | point |
|---|---|---|
| `swift-runtime` | `build`, `swift suite` | 6 |
| `Security` | `trustd` | 2 |
| `LaunchServices` | `check` | 12 |
| `SDK` | `hygiene`, `UniformTypeIdentifiers` | 6 |
| `IOKit` | `iohid-event` | outside the list |

## Work that can run in parallel

* Fonts (point 3): only the `fonts` repository and the font step of `iso/build.sh`.
* CoreGraphics (point 14): only the `CoreGraphics` repository; 8 commits wait on `feature/cg-slice-geometry-bitmap`.
* Security.framework (point 9): only `Security/framework`.
