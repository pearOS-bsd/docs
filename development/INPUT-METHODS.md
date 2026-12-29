# Input methods

Input methods must work and type on pearOS. Measured on macOS 26.7.2.

## State

2026-12-29: AinuIM types in TextEdit on pearOS (katakana, `irankarapte ` gives イランカラㇷ゚テ), but not reliably.
Tested on a private FreeBSD 14.5 VM: the dv26 image, the darwinator module of main (`csops` op 11), files copied
in as the new `wsbsd_macdeps` does, the CJK fonts of the fonts repository copied in (the image is older than them).

Fixed:

* The cache disk files of the input methods are used at boot (iso main `wsbsd_macdeps`, `input_methods`).
* The sandbox profiles of the Mac (`/System/Library/Sandbox/Profiles`) are copied by macdeps and linked at boot.
  Without them `pboard` exits ("com.apple.pboard: profile not found") and nothing can be typed. darwinator
  answers the built-in profile question like the Mac, so only the files were missing.

Open:

1. TSM is active in only some launches of an application (`IsTSMContextActive` 0, `ProcessHasKeyFocus` 0 in the
   others), and switching to another application and back does not recover it. Keys then go in as plain letters.
   `GetKeyFocusProcess` returns the right process serial number in both cases. Suspects: the application
   activation event arrives before the key window is set, and no later event makes TSM look again
   (`ws_activate_owners`, `set_key_window` in WindowServer). Next: decompile HIToolbox's
   `TSMAppActivationHandler` and record what the Mac sends.
   2026-12-29, second look: HIToolbox's handler makes the context active only when `CPSGetKeyFocusProcess` names
   the application itself. WindowServer answered the previous application while an activated application had no
   window on the screen yet; branch `fix/keyfocus-front` of WindowServer answers the activated one (unit test
   only; not checked on the Mac, not merged). A probe (`tsmstate`, six launches, WindowServer of main, image
   dv26) found TSM active in 6 of 6, so the failure did not reproduce and the branch is not proven to fix it.
   On the image dv26 the input source of AinuIM is `com.apple.inputmethod.AinuIM.Ainu` (Apple's bundle from the
   cache disk). Job files copied into `/usr/libexec/pearos/jobs` after boot are not loaded: copy them before the
   first login.
2. `imklaunchagent` does not start AinuIM. Tests were done after `open "/System/Library/Input Methods/AinuIM.app"`.
   The agent's message 8000 handler skips the launch when `LSCopyApplicationsWithPath` returns something, else
   calls `LSOpenURLWithCompletionHandler`. Debug keys (defaults of `com.apple.imklaunchagent`):
   `IMKLaunchAgentGeneralDebugging`, `IMKLaunchAgentXPCTracing`, `imklaunchagent_logging` (writes
   `/tmp/IMKLaunchAgentLog.txt`).
3. The menu bar shows no input source badge; TextInputMenuAgent was not seen running.

VietnameseIM is not started.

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
