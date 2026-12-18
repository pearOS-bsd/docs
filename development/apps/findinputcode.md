# Find Input Code (apps/findinputcode)

Original: `CIMFindInputCodeTool`, `com.apple.CCE.CIMFindInputCode` 104, in the SharedSupport of `CoreChineseEngine.framework`, measured on the Mac VM, 2026-12-18.

## Measured

- A floating utility window "Find Input Code" 454 x 302 at (131,298): a text field and a table with the columns character, Pinyin, Wubi, Stroke, Structural (56 / 63 / 63 / 123 / 117 wide). For U+4E2D it shows zhōng zhòng / k kh khk / the strokes / "kou, gun". The menus are Xcode's template menus.
- The codes come from `libmecabra` word properties (from a decompile; see the note in hanjatool.md about rea): 2 pinyin, 8 Wubixing, 9 Wubi-hua strokes, 13 structural.

## Ours

Same window, table and menus. The codes come from `/usr/lib/libmecabra.dylib` loaded at run time; without it the table stays empty. One row per character, plus one row for a multi-character word.

## Not done

The traditional-Chinese window, the original's row height and colouring rules, and the difference in the menu ("Quit and Keep Windows" shows in ours and not in the original's). The submenu contents are guesses from the Xcode template.
