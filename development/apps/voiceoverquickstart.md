# VoicePear Quickstart (VoiceOver Quickstart) (apps/voiceoverquickstart)

Original: VoiceOver Quickstart (`/System/Library/PrivateFrameworks/ScreenReader.framework/...`), measured on the Mac VM, 2026-12-18.

## Measured

- A 900 x 612 "VoiceOver Tutorial" window at (190,94) and the turn-on dialog.
- "Continue without VoiceOver" is an `AXPress` on the sheet button. The chevrons turn pages without VoiceOver. The home button opens a menu, "Icon and Text" and "Icon Only"; "Icon and Text" shows labels under Faster and Slower and makes the title bar 14 points taller.
- All 11 pages of "Learn VoiceOver essentials": texts, key tiles, step boxes, grid, slider and summary, read from the accessibility tree and screenshots.

## Ours

Window, dialog and the 11 pages as measured. "Turn on VoiceOver" says it is unavailable. Pages 5, 6 and 11 were compared with screenshots; the chevron weight and the size of the Faster and Slower icons are slightly off.

## Not written

- The practice itself (it needs a running VoiceOver).
- The later collections (only 2 pages were seen).
- The steps of page 10 below its visible scroll area.
