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

## Found 2026-12-19 (Mac VM, HIToolbox decompiled with rea/Ghidra)

**Why `TISSelectInputSource` of our mode returned -50.**  `TISEnableInputSource` (HIToolbox `_TSMEnableInputSourceWithOptions`) enables a source at once only when its
property `TISPropertyInputSourceIsFromSystem` is true (or when option bit 2 is given).  For any other source (ours, a cloned copy of Apple's own AinuIM bundle under other
identifiers, in `~/Library/Input Methods` or `/Library/Input Methods`) it does NOT enable: it opens System Settings > Keyboard (`LSOpenFromURLSpec` with the pane
`com.apple.Keyboard-Settings.extension` and the flattened source as an Apple event parameter, the "add this input source" flow) and returns 0.  The source then is not in the
enabled list, `_TSMSelectInputSource_Internal` finds its reference invalid (`_isValidateInputSourceRef`: a ref is an index into the enabled-source list) and returns -50 (`paramErr`).
Plist keys were NOT the cause (our plist, the mode dict key `com.apple.AinuIM.Ainu` against the source id `com.apple.inputmethod.AinuIM.Ainu`, `TISIntendedLanguage` at the top level, are
as in Apple's and the clone of Apple's bundle fails the same way).  The preference file alone does not help.
**Fix for a program that installs an input method (what Settings does for the user):** call the private `TISEnableInputSourceWithOptions(source, 2)` (exported by HIToolbox) for
the input method and for its mode, take the references again with `TISCreateInputSourceList` (the list is rebuilt), then `TISSelectInputSource`.  Order matters for the mode: the
parent (`com.apple.inputmethod.Ainu`) is enabled first.  Tool: `apps/ainuim/test/sel2.m`.  The product path for the user is Settings > Keyboard > Input Sources > Edit > +; pearOS Settings must
offer that and enable with the same call.

**The IMK launch agent** (`/System/Library/Frameworks/InputMethodKit.framework/Resources/imklaunchagent`, job com.apple.imklaunchagent, Mach services
`com.apple.inputmethodkit.getxpcendpoint`, `.setxpcendpoint`, `.checkinendpoints`): an input method's IMKServer registers its NSXPCListener endpoint under its bundle identifier
(`setIMKXPCEndpoint:forBundleIdentifier:`; refused when the caller's signing identifier does not match: "pid N (signing-id=...) attempted to register endpoint for ..., rejected"); a client
(NSTextInputContext in the text field's process) asks `getIMKXPCEndpointForBundle:reply:` and talks to the endpoint; for extension based input methods the agent discovers them with PlugInKit
(`com.apple.textinputmethod-services`, 11 found on the VM).  So pearOS needs `imklaunchagent` (Apple's runs on the cache disk, dev stage; ours later) and launchd jobs for the IM apps.

**First input method end to end.**  Our AinuIM (apps/ainuim) built as an IMK app, installed in `~/Library/Input Methods` under com.pear.* identifiers, enabled with the call above, selected, and typed
into TextEdit with key events sent through QMP (no scripting): it types the same text as Apple's own Ainu mode for: a, ka, tu, ci, hu, sa, as, it, ah, en, ow, ay, aw, ur, ir, er, or, us, is, es, os, ik, ek, ok,
isam, irankarapte, akka, ahpe, "ainu itak" (Apple's mode and ours both drop the space that commits a word).  The harness lags by one string on some pairs (pasteboard read before the commit), so
the clean pairs only are claimed.  Table facts confirmed: final y and w are small ィ ゥ, final r is ㇻㇼㇽㇾㇿ after a i u e o, final s is ㇲ after u and ㇱ after the others, final h is ㇵ ㇶ ㇷ ㇸ ㇹ, "tu" is トゥ, "ci" is チ.

## Open

- The IMK client side on pearOS (`NSTextInputContext` finding the IMKServer through imklaunchagent and our launchd): not tested (no pearOS VM run in this turn).
- VietnameseIM (rule based) is the next input method; not written.
- Engine licences: CoreChineseEngine and CoreJapaneseEngine are Apple's closed frameworks, so they are for the dev stage only.
