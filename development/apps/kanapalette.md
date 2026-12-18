# Japanese Kana Palette (apps/kanapalette)

Original: `50onPaletteServer`, `com.apple.50onPaletteIM` 1.1.0, measured on the Mac VM, 2026-12-18.

## Measured

- A floating panel 144 x 575 at (17,91), level 19, LSUIElement, no title. Tabs: あ, ア, A. A grid of 5 columns and 20 rows of 24 x 18 buttons (blank cells have no button). Space, Delete, Return. Convert and Confirm on the hiragana tab; "Use Half-width" on the katakana tab and "Use Full-width" on the Latin tab; four arrow buttons.
- The original posts key events (`pressSpaceButton:`, `pressBackSpaceButton:`, `pressReturnButton:`, `pressConvertButton:`; it needs `kTCCServicePostEvent`).

## Ours

Same panel. The buttons post a CGEvent with the character, or the virtual key for Space, Delete, Return and the arrows. The check boxes transliterate to half-width or full-width.

## Not verified

Convert as Space and Confirm as Return are assumed. The Katakana tab was not captured. Our tab control is a segmented control, not an NSTabView, so the accessibility shape differs.
