# Hanja Tool

Source: `apps/hanjatool`. Original `com.apple.inputmethod.Korean.HanjaTool` 6.4.

## Data

The user dictionary is the Dictionary Services package `~/Library/Dictionaries/KoreanHanjaUserIDXDictionary` (an IDX trie). A record has the Hangul word as key and "Hangul TAB Hanja" in UTF-16BE. Functions: `IDXCreateDictionaryPackage`, `IDXCreateIndexObject`, `IDXAddRecord`, `IDXDeleteRecord`, `IDXPerformSearch`, `IDXGetMatchDataPtr`.

A new entry is refused if the Hangul is over 7 syllables or not all Hangul, the lengths differ, a character is not Hanja, a syllable is unknown to the system dictionary, or it is a duplicate (-7109).

## Ours

Same window (419 x 310), add sheet and checks. The IDX functions are loaded from CoreServices and the system dictionary is read from the input method's `HanjaTool.app` at run time. English strings only.
