# Dock preferences

Domain `com.apple.dock`, file `~/Library/Preferences/com.apple.dock.plist`, read and written through
`cfprefsd`. Evidence: the file on macOS 26.7.2 and the strings of the Dock binary.

## The file on a Mac that was never customised

| Key | Type | Meaning |
|---|---|---|
| `version` | int 1 | required: without it tiles are not built |
| `mod-count` | int | times the Dock saved its layout; no known reader |
| `loc`, `region` | string | locale of the layout |
| `persistent-apps` | array of tiles | the application side |
| `persistent-others` | array of tiles | folders and files (Downloads) |
| `recent-apps` | array of tiles | recent applications |
| `wvous-br-corner` | int 14 | hot corner, 14 = Quick Note |
| `last-analytics-stamp` | array of one real | analytics |

Settings such as `tilesize`, `magnification` and `orientation` are absent at their defaults.

## Tiles

`{GUID, tile-type, tile-data}`. Types seen: `file-tile`, `directory-tile`.

`file-tile` data: `book` (bookmark), `bundle-identifier`, `dock-extra`, `file-data` (`_CFURLString`
`file:///....app/`, `_CFURLStringType` 15), `file-label`, `file-mod-date` (seconds since 1904), `file-type`
(41, 169, 1; meaning not known), `is-beta`, `parent-mod-date`. A `directory-tile` also has `arrangement` 2,
`displayas` 0, `showas` 1, `preferreditemsize` -1.

## First start

With no `version` key the real Dock writes the default layout from its bundle and `version` 1. With `version`
set and `persistent-apps` deleted it writes nothing. `dock-cocoa` does the same from `Resources/default.plist`,
leaving out applications that are not on disk (not observed on a Mac).

## Keys

The real Dock reads, among others: `autohide-immutable`, `position-immutable`, `mineffect-immutable`,
`contents-immutable`, `static-only`, `static-apps`, `static-others`, `min-in-place-immutable`,
`minimize-to-application-immutable`, `workspaces-edge-modifier-binding`, `wvous-{tl,tr,bl,br}-{corner,
modifier}`, `orientation`, `mineffect`, `tilesize`, `largesize`, `magnification`, `autohide`, `autohide-delay`,
`launchanim`, `show-recents`, `show-process-indicators`, `minimize-to-application`, `magnify-immutable`,
`digduration-{perframe,log,duration,angle}`, `persistent-apps`, `persistent-others`, `recent-apps`, `version`,
`loc`, `region`, `expose-sticky-time`, `force-continuity`, `use-unique-internal-dockextras`. The registered
default values are not known.

## Ours (`apps/dock-cocoa/DockPrefs.m`)

Reads these keys with `CFPreferencesCopyAppValue` and writes with `CFPreferencesSetAppValue`. Missing: `book`
and the other extra tile keys in what it writes; the effect of `autohide` and the hot corner keys; observing
`com.apple.dock.prefchanged` (some keys are polled every 1.5 s instead).
