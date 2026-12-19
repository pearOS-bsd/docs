# Input methods on pearOS

Owner ruling 2026-12-19: input methods have a real role and must type. Measured on the Mac VM (macOS 26.7.2).

## What a Mac input method is

- `/System/Library/Input Methods/<Name>.app` is a container. The real input method is an extension in `Contents/PlugIns/*.appex` (extension point `com.apple.textinputmethod-services`). Its Info.plist has `InputMethodConnectionName` (the IMKServer name), `InputMethodServerControllerClass` (an `IMKInputController` subclass), `TISInputSourceID` and `ComponentInputModeDict` (the modes).
- Exceptions: AinuIM is a classic IMK app without an extension. The palettes (PressAndHold, CharacterPalette, 50on, EmojiFunctionRow, Handwriting, Dictation, AssistiveControl) are sources of type `TISTypeCharacterPalette`.
- A text field talks to the input method through TextInputServices and IMKit. The client app's `NSTextInputContext` sends key events to the IMKServer named in the plist. The controller gets `inputText:client:`, `handleEvent:client:` and `didCommandBySelector:client:`, and answers with `setMarkedText` and `insertText` on the client. Candidates use `IMKCandidates`, a window the input method owns.
- Which sources exist and which is active is handled by Text Input Sources (`TISCreateInputSourceList`, `TISEnableInputSource`, `TISSelectInputSource`). The user enables them in Settings > Keyboard > Input Sources. The choice is stored in `com.apple.HIToolbox` (`AppleEnabledInputSources`). The parent source of an input method (`com.apple.inputmethod.X`) must be enabled before its modes can be selected: a mode alone returns -50.
- Switching: the menu bar item of TextInputMenuAgent (measured: badge and menu), Control-Space (hot key 60) handled by TextInputSwitcher (no HUD seen, mechanism not found), the Globe key.

## Plan per input method

| IM | extension and connection | engine | pearOS plan |
|---|---|---|---|
| AinuIM | classic app, `com.apple.inputmethod.Ainu.IMK_Connection`, `AINInputController` | none (a table) | own: `apps/ainuim` written, selection through TIS unresolved |
| VietnameseIM | `VIM_Extension.appex`, `VietnameseIM_1_Connection`; Telex, Simple Telex, VNI, VIQR | none (rules) | own, second |
| PressAndHold | `PAH_Extension.appex`, `com_apple_palette_pressandhold_connection`, `PAHInputController` | none (accent tables) | own; needs key-repeat suppression and a popup window |
| TamilIM, TransliterationIM | extensions, rule tables (and a word list for Hindi) | none, or an open word list | own |
| KoreanIM and HanjaTool | modes 2-Set, 3-Set, 390, Gongjin/HNC Romaja | Hangul composition is an algorithm; Hanja needs a dictionary | own; open Hanja data |
| SCIM, TCIM, TYIM | `SCIM_1_Connection`, `SCIMInputController`; Pinyin, Shuangpin, Wubi, Stroke, Zhuyin, Cangjie, Jyutping | CoreChineseEngine.framework (Apple, closed) | dev: copy on the cache disk. Product: own engine (librime, BSD-3, is a candidate; dictionaries need a shippable licence) |
| JapaneseIM Kana and Romaji | `JIMKanaTypingInputController`, `com.apple.inputmethod.JIMx.KanaTyping.IMK_Connection` | CoreJapaneseEngine and TextInputCore (closed) | dev: copy on the cache disk. Product: own engine (Mozc, BSD-3, is a candidate) |
| TrackpadIM (handwriting) | palette | closed recogniser | own open recogniser, later; needs touch input |
| DictationIM | `DSRInputController`, `DictationInputMethod_1_Connection` | Apple speech models | own on-device (whisper.cpp, MIT) or Pear Cloud |
| 50onPaletteServer, EmojiFunctionRowIM, CharacterPalette | palettes | none | own (CharacterPalette written); EmojiFunctionRow follows Touch Bar support |
| PluginIM, RegisterPluginIMApp | host and login registrar of plug-in input methods | none | own: scan the Input Methods folders, `TISRegisterInputSource` |
| Assistive Control | Switch Control | none | lowest priority |

## Open

- Why `TISSelectInputSource` of our mode returns -50 (our AinuIM against Apple's, same Info.plist shape).
- The IMK client side on pearOS (`NSTextInputContext` and the IMKServer lookup through our launchd): not measured.
- Engine licences: CoreChineseEngine and CoreJapaneseEngine are Apple's closed frameworks, so they are for the dev stage only.
