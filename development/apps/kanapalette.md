# Japanese Kana Palette

Source: `apps/kanapalette`. Original `com.apple.50onPaletteIM` 1.1.0.

A 144 x 575 floating panel at level 19 with tabs for hiragana, katakana and Latin, a 5 x 20 grid, Space, Delete, Return and four arrows. The original posts key events and needs `kTCCServicePostEvent`.

Ours posts a CGEvent with the character or key code. The check boxes convert to half or full width. Convert as Space and Confirm as Return are assumptions.
