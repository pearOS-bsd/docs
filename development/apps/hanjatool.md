# Hanja Tool (apps/hanjatool)

Original: `com.apple.inputmethod.Korean.HanjaTool` 6.4, in the Resources of KoreanIM's `KIM_Extension.appex`, measured on the Mac VM (macOS 26.7.2), 2026-12-18.

## Measured

- Window "HanjaTool" 419 x 310 at (729,330): a table Hangul / Hanja (185 / 192 wide), Add, Remove, Search. Menus: Hanja Tool, Edit, Window.
- Add opens a sheet 317 x 129 (Hangul:, Hanja:, Cancel, Save). Save is enabled when both fields are non-empty; Return saves.
- Data: the Dictionary Services package `~/Library/Dictionaries/KoreanHanjaUserIDXDictionary` (an IDX trie). A record has the Hangul as key and the data "Hangul TAB Hanja" in UTF-16BE. Functions: `IDXCreateDictionaryPackage`, `IDXCreateIndexObject`, `IDXAddRecord`, `IDXDeleteRecord`, `IDXPerformSearch`, `IDXGetMatchDataPtr`.
- Checks, from a decompile of `DictionaryController` (this used Ghidra through rea, before the owner's plan allowed it: see STATE.md): Hangul over 7 syllables; Hangul not all Hangul; Hanja and Hangul of different length; a non-Hanja character; a Hangul syllable the system dictionary does not know; a duplicate (-7109); any other failure. An error plays Basso and shows an alert sheet "There was an error adding to the Hanja Dictionary." with the reason.

## Ours

Same window, sheet and logic. The IDX functions are loaded from CoreServices at run time. The system dictionary is read at run time from the Korean input method's `HanjaTool.app`, so no Apple data is in the repository. English strings only.

## Not verified

Non-ASCII typing by keystroke (the check used accessibility set-value), and whether the original's sheet closes after Save (it stayed open in one run driven through accessibility).
