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
| AinuIM | classic app, `com.apple.inputmethod.Ainu.IMK_Connection`, `AINInputController` | none (a table) | own: `apps/ainuim`, types on the Mac VM; on pearOS selected but not typing (see "pearOS chain") |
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

## The IMK chain on the Mac (measured: unified log of the Mac VM, `log show`, 2026-12-19)

1. The Ainu mode is selected (`TISSelectInputSource`, after `TISEnableInputSourceWithOptions(source, 2)`).  The `IMKClient` of the selecting process, or of any process whose text field is active, sends `imklaunchagent`
   (job `/System/Library/LaunchAgents/com.apple.imklaunchagent.plist`, program `/System/Library/Frameworks/InputMethodKit.framework/Resources/imklaunchagent`, Mach services `com.apple.inputmethodkit.launcher`, `.launchagent`,
   `.getxpcendpoint`, `.setxpcendpoint`) a legacy Mach message (id 8000, "InputMethodLauncherResultCreate") with `kInputMethodBundleIdentifierKey`, `kInputMethodExecutablePathKey`, `kInputMethodIsNSExtensionKey`.
2. The agent launches the input method through Launch Services (`LaunchServices.launchViaCSUA`) and, for extension based ones, finds them with PlugInKit (`com.apple.pluginkit.pkd`, extension point
   `com.apple.textinputmethod-services`: 11 matches on the Mac: TYIM, TCIM, Kotoeri.RomajiTyping, Kotoeri.KanaTyping, TransliterationIM, PressAndHold, VietnameseIM, ChineseHandwriting, SCIM, Korean, EmojiFunctionRowItem).
3. The input method (`IMKServer`) sends its `NSXPCListenerEndpoint` with `setxpcendpoint` (the agent logs "Received setIMKXPCEndpoint:forBundleIdentifier: from InputMethod") and the agent hands it to every client that asked with
   `getxpcendpoint` (`IMKLaunchAgent -getIMKXPCEndpointForBundle`, "NO Endpoint, Bail & Post to request completion queue" until the input method has checked in).
4. `CursorUIViewService` (TextInputUI's cursor UI view service) and, once a second source exists, `TextInputMenuAgent` and `TextInputSwitcher` start.
5. A key in a text field: the client (`TSMProcessRawKeyEvent` inside HIToolbox) hands it to the input method, which answers with `setMarkedText` / `insertText` on the client.  Measured with `apps/ainuim/test/tctx.m` (`TSMRAW=1`) on the Mac with
   the Ainu mode selected: the keys a, s, space, i, k, o, w give the marked text of the Ainu katakana (a, ァ, ア, ッㇱ ...), no `insertText` of the plain letters.

## pearOS chain (dev VM: dv23.iso + cache5.img + the Mac's files; all of the below found by running it)

What works (verified on the VM):

* **TIS lists the input sources only with the system cache.**  `TISCreateInputSourceList` reads `/System/Library/Caches/com.apple.IntlDataCache.le` and `.le.kbdx` (the Mac's installer makes them).  The image has none, so TIS rebuilt a
  user cache with the 240 keyboard layouts only; with the two files of the Mac the list has 318 sources, the same as the Mac, `com.apple.inputmethod.Ainu` (`KeyboardInputMethodModeEnabled`) and `com.apple.inputmethod.AinuIM.Ainu`
  (`KeyboardInputMode`) included, with the same properties (arch `TSMInputSourceArchIMKInputMethod`, URL `/System/Library/Input Methods/AinuIM.app/`, ISO language `ain`; `apps/ainuim/test/tisls.m info`).  The rebuild never scans the Input Methods
  folders in the asking process (traced with dtrace on `darwin_open`, `darwin_openat`, `darwin_stat64`, `darwin_getattrlist`: only `AppleKeyboardLayouts.bundle`), `TISRegisterInputSource` returns 0 and changes nothing, so a build with other ids
  (`com.pear.*` in `~/Library/Input Methods`) is never listed: **our AinuIM has to be installed at `/System/Library/Input Methods/AinuIM.app` with Apple's ids** (the build without the `pear` argument).
  The cache is a file format of HIToolbox (`TISFileInterrogator`, decompiled with Ghidra from the extracted cache copy: header `KBDX` 0x25, entries of 0x54 / 0x48 bytes); a generator of our own is the product answer, the Mac's files are dev only.
* **Enabling and selecting**: `apps/ainuim/test/sel2` (`TISEnableInputSourceWithOptions(source, 2)`, then select) works on pearOS exactly as on the Mac (`enable 0 select 0`; the parent source `com.apple.inputmethod.Ainu` still gives -50 on both).  `com.apple.HIToolbox` gets
  `AppleEnabledInputSources`, `AppleSelectedInputSources`, `AppleInputSourceHistory` (binary plist, same keys as the Mac); `NSTextInputContext.selectedKeyboardInputSource` of a text view reads `com.apple.inputmethod.AinuIM.Ainu`; the menu bar shows the badge
  AI (Apple's TextInputMenuAgent and ours both draw it once a second source is enabled).
* **HIToolbox's IMK client path is chosen by two files.**  `isLaunchdOptionInv` (HIToolbox, decompiled) is `-[NSFileManager fileExistsAtPath:]` of the agent's program and of `/System/Library/LaunchAgents/com.apple.imklaunchagent.plist`; without the plist
  the client takes the legacy path.  With the real plist in `/System/Library/LaunchAgents` the per-user launchd of d (it loads that folder) starts `imklaunchagent` at login (KeepAlive); it logs "Unable to start FSEventStream" (no FSEvents).
* **A launchd limit found on the way**: `d/darwin/launchd/launchd.c` held a program path in 160 bytes.  The 203 byte path of `com.apple.hiservices-xpcservice` was cut at `.xpc/` and `chroot -u` reported "Permission denied" (the existence check passed on the cut
  directory).  320 bytes now; `d` main 0ad57e8, CI greps it.  The service is looked up at the first key of every AppKit process ("Connection Invalid error for service com.apple.hiservices-xpcservice" before, found after).  Its job is in
  `d/darwin/inputmethodkit/launchd`, as is the one of TextInputUI's `CursorUIViewService` (the view service the Mac starts at the first selection).

What does not work yet: **the key is typed as a plain letter**.  On pearOS `tctx` with `TSMRAW=1` logs `insertText a` from inside `TSMProcessRawKeyEvent` (return 0) and never `setMarkedText`; `AinuIM` is never launched; `imklaunchagent` receives no Mach message at all
(dtrace on `darwin_mach_msg2`, 10 s of typing: TextEdit 1624 messages, the agent 0) and launchd's log shows no look-up of any `com.apple.inputmethodkit.*` name.  So the TSM document does not create the input method instance
(`utOpenIM4Document` / `utOpenActivateSelectedInputMethodInDoc` -> `CreateInputMethodInstance` -> `IMKInputSessionCreate`; HIToolbox symbols are in the extracted binary: `llvm-objdump -d`).  Ruled out one by one: the front process (`GetFrontProcess` equals `GetCurrentProcess`),
a TSM document (`NewTSMDocument` + `ActivateTSMDocument` return 0), source properties (equal to the Mac's), `com.apple.tsm.uiserver` (Apple's own TextInputMenuAgent and TextInputMenuCore on pearOS), Apple's TextInputSwitcher running,
CursorUIViewService and ViewBridgeAuxiliary running, selecting while the application runs (the Mac follows live), the agent job.  Open signals: `+[NSXPCSharedListener endpointForReply:withListenerName:]` for `com.apple.view-bridge` fails thousands of times
in every AppKit process on pearOS ("Connection invalid"; the Mac has no such errors), and `IMKClientGeneralDebugging` style traces go to ASL, which pearOS has no daemon for.  Next: find the gate in front of `utOpenIM4Document` (the callers are `TSMActivate...` and `SetTextServiceSelected`), most likely
the `com.apple.view-bridge` listener (the text input remote UI) or a notification (`com.apple.Carbon.TISNotify...` through distnoted) that tells the process about the selection.

Tools (all in `apps/ainuim/test`, Mach-O built on the Mac VM): `sel2`, `tisls`, `tctx`, `tctx2`; a typing run on the Mac VM with QMP key events and the unified log (`log show --predicate 'process == "imklaunchagent"'`) is the reference.  The picture
`~/.pear/pics/apps/inputmethod-pearos-ainu-selected.png` shows TextEdit on pearOS with the Ainu badge (the selection, not typing).

## VietnameseIM (second): not started on pearOS

Measured only the container: `VietnameseIM.app` has no engine of its own; `VIM_Extension.appex` (bundle id `com.apple.inputmethod.VietnameseIM`, executable `VIM_Extension`) has modes `VietnameseTelex`, `VietnameseSimpleTelex`, `VietnameseVNI`, `VietnameseVIQR`
(`TISIconLabels` VI + T / ST / VNI / VQ, `TISDoubleSpaceSubstitution` ". ").  An extension is found through PlugInKit, and `d/darwin/lsd-stub` answers `com.apple.pluginkit.pkd` with an empty list: an own pkd that answers the
`com.apple.textinputmethod-services` query with the extensions of `/System/Library/Input Methods/*/Contents/PlugIns/*.appex` is needed first, and the classic chain above has to type first.

## Open

* Why the TSM document does not create the input method instance on pearOS (above).
* Our own generator of `com.apple.IntlDataCache.le` / `.le.kbdx` (the Mac's files are Apple's, dev only).
* pkd for extension based input methods; `PluginIM` / `RegisterPluginIMApp` registration.
* Engine licences: CoreChineseEngine and CoreJapaneseEngine are Apple's closed frameworks, so they are for the dev stage only.
