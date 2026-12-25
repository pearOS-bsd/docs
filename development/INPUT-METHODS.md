# Input methods

Input methods must work and type on pearOS. Measured on macOS 26.7.2.

## State

No input method types on pearOS yet. Selection works, the menu bar shows the badge, and the chain starts
AinuIM. Since the last test, darwinator got `csops` op 11 (CS_OPS_IDENTITY), which was the known break; typing
has not been tried again. VietnameseIM is not started.

## What a Mac input method is

* `/System/Library/Input Methods/<Name>.app` is a container. The input method is an extension in
  `Contents/PlugIns/*.appex` (point `com.apple.textinputmethod-services`). Its `Info.plist` has
  `InputMethodConnectionName`, `InputMethodServerControllerClass` (an `IMKInputController` subclass),
  `TISInputSourceID`, `ComponentInputModeDict`.
* AinuIM is a classic IMK application. The palettes (PressAndHold, CharacterPalette, 50on, EmojiFunctionRow,
  Handwriting, Dictation, AssistiveControl) are sources of type `TISTypeCharacterPalette`.
* The client's `NSTextInputContext` sends keys to the IMKServer. The controller gets `inputText:client:`,
  `handleEvent:client:`, `didCommandBySelector:client:` and answers with `setMarkedText` and `insertText`.
  Candidates are an `IMKCandidates` window of the input method.
* Enabled sources are stored in `com.apple.HIToolbox` (`AppleEnabledInputSources`,
  `AppleSelectedInputSources`, `AppleInputSourceHistory`). The parent source (`com.apple.inputmethod.X`) is
  enabled before its modes, else selecting returns -50.
* Switching: the menu of TextInputMenuAgent, Control-Space (hot key 60, TextInputSwitcher), the Globe key.

### Enabling from a program

`TISEnableInputSource` enables at once only a source with `TISPropertyInputSourceIsFromSystem`. For others it
opens Settings > Keyboard and returns 0, and `TISSelectInputSource` then returns -50. Settings uses the private
`TISEnableInputSourceWithOptions(source, 2)`: enable parent and mode with it, list the sources again, then
select (`apps/ainuim/test/sel2.m`). pearOS Settings must offer this.

## The chain on the Mac

1. On selection or in a focused text field, the `IMKClient` sends `imklaunchagent`
   (`InputMethodKit.framework/Resources/imklaunchagent`, job `com.apple.imklaunchagent`; services
   `com.apple.inputmethodkit.launcher`, `.launchagent`, `.getxpcendpoint`, `.setxpcendpoint`) message 8000 with
   `kInputMethodBundleIdentifierKey`, `kInputMethodExecutablePathKey`, `kInputMethodIsNSExtensionKey`.
2. The agent checks that the bundle is in an Input Methods folder, its id contains `inputmethod` and has a
   connection name, then launches it through Launch Services; extensions are found with PlugInKit.
3. The input method's IMKServer registers its NSXPC listener endpoint
   (`setIMKXPCEndpoint:forBundleIdentifier:`). The agent compares the caller's signing identifier
   (`csops` op 11) with the bundle id and drops it if they differ.
4. Clients get the endpoint with `getIMKXPCEndpointForBundle:reply:`. `CursorUIViewService`,
   TextInputMenuAgent and TextInputSwitcher start.
5. A key: `TSMProcessRawKeyEvent` in HIToolbox hands it to the input method.

## What pearOS needs

| Need | Detail |
|---|---|
| `/System/Library/Caches/com.apple.IntlDataCache.le` and `.le.kbdx` | TIS lists input methods only from them (318 sources with, 240 layouts without). TIS never scans the folders and `TISRegisterInputSource` does nothing. They are Apple's files (dev only); a generator is needed (header `KBDX` 0x25, entries of 0x54 or 0x48 bytes) |
| the input method at `/System/Library/Input Methods/` with Apple's ids | from the cache entry. `apps/ainuim/bsd.manifest` installs our AinuIM there |
| `GetKeyFocusProcess` (30139) answering the process's registered PSN | otherwise the text services never become active (`IsTSMContextActive` 0). Done |
| a file at `/System/Library/LaunchAgents/com.apple.imklaunchagent.plist` | HIToolbox takes the legacy path without it. It must be a stub with no RunAtLoad, KeepAlive or MachServices: the stack launchd's job (`d/darwin/inputmethodkit/launchd`) owns the services |
| jobs for `com.apple.hiservices-xpcservice`, `com.apple.SafariPlatformSupport.Helper` (serves `com.apple.view-bridge`; without it every focused text view looks it up thousands of times a second), CursorUIViewService, TextInputSwitcher | `d/darwin/inputmethodkit/launchd`, installed by `iso/build.sh`; the programs come from the Mac |
| program paths over 160 bytes in launchd | done (320) |
| `csops` op 11 | done in darwinator |
| `pkd` answering `com.apple.textinputmethod-services` with the extensions | missing (`d/darwin/lsd-stub` answers an empty list). Needed for extension based input methods |

Start nothing by hand after installing on a test VM: a second stack launchd steals the services.

## Plan per input method

| Input method | Engine | Plan |
|---|---|---|
| AinuIM | a table | ours, `apps/ainuim`; types the same as Apple's on the Mac |
| VietnameseIM (`VIM_Extension.appex`; Telex, Simple Telex, VNI, VIQR) | rules | ours, second |
| PressAndHold | accent tables | ours; needs key repeat suppression and a popup |
| TamilIM, TransliterationIM | rule tables, word list for Hindi | ours |
| KoreanIM, HanjaTool | Hangul algorithm, Hanja dictionary | ours, open data |
| SCIM, TCIM, TYIM | Apple's CoreChineseEngine | dev: Apple's; product: our engine (librime is a candidate) |
| JapaneseIM | Apple's CoreJapaneseEngine | dev: Apple's; product: our engine (Mozc is a candidate) |
| TrackpadIM | closed recognizer | ours, later |
| DictationIM | Apple speech models | ours, on device (whisper.cpp) or Pear Cloud |
| 50on, EmojiFunctionRow, CharacterPalette | none | ours (CharacterPalette written) |
| PluginIM, RegisterPluginIMApp | host and registrar | ours |
| Assistive Control | Switch Control | last |

The AinuIM table: final y and w are small ィ ゥ; final r is ㇻㇼㇽㇾㇿ after a i u e o; final s is ㇲ after u, else
ㇱ; final h is ㇵ ㇶ ㇷ ㇸ ㇹ; "tu" is トゥ, "ci" is チ.

## Tools

`apps/ainuim/test`: `sel2`, `tisls`, `tctx`, `tsmact`, `tsmstate`, `lldb2.py`. On the Mac the reference is
`log show --predicate 'process == "imklaunchagent"'`.
