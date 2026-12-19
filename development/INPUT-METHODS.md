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

* **The `com.apple.view-bridge` loop was a missing service, not a ViewBridge protocol gap.**  The shared listener `com.apple.view-bridge` belongs to `com.apple.SafariPlatformSupport.Helper` (SafariPlatformSupport.framework XPC service; named in `SwiftUI/docs/EVIDENCE.md` 81-82
  from an XPC interposer run on the Mac).  Without a job for it every focused text view looked it up thousands of times a second (launchd: NOT FOUND, 10 000 look-ups in a few seconds in launchd's log, 51844 Mach messages in 10 s in `tctx`, "Connection invalid"
  26 000 times in its log); with Apple's service and a job (`d/darwin/inputmethodkit/launchd`, dev: the program from the Mac) the loop is gone (1744 messages in 10 s).  CursorUIViewService runs next to it.

**The text services (TSM) now become active (found and fixed 2026-12-19, verified on the VM).**  The activation event was never missing: AppKit's activation of the application (type 13, subtype 1) arrives on pearOS and HIToolbox turns it into the
Carbon event kEventAppActivated (a Carbon handler in `apps/ainuim/test/tsmact.m` logs it, also with the stock window server of dv23; our `feat/app-activated-event` branch, cfbf4b5, is therefore not needed and is not merged).  What failed is the **handler's condition**.
`TSMAppActivationHandler` (HIToolbox, decompiled with the symbolised disassembly) asks `SLPSGetKeyFocusProcess` (import slot 0x7ff84000d550; returns the PSN of the process that has key focus and the byte "nobody stole it") and `SLPSEqualProcess`
(slot 0x7ff84000d540) against kCurrentProcess `{0, 2}`; only when the key focus process is the current process does it call `TSMSimulateAppActivated` -> `TSMHandleAppActivatedEvent` (context active, `sProcessHasKeyFocus`); `CurrentProcessHasKeyFocus` is the same two calls.
Our WindowServer answered `GetKeyFocusProcess` (30139) with `{0, connection id}`, but the process's PSN is the one it registered with CreateApplication (30283) and that LaunchServices gave it (e.g. 45067, a multiple of 0x1001): never equal, so `IsTSMContextActive` and `ProcessHasKeyFocus` stayed 0.
Measured with `tsmact` before / after: `SLPSGetKeyFocusProcess -> psn 0/72` vs current `0/57358`, `same 0`, `CurrentProcessHasKeyFocus 0`  ->  `psn 0/45067 = current`, `same 1`, `CurrentProcessHasKeyFocus 1`, `IsTSMContextActive 1`, `ProcessHasKeyFocus 1` (the Mac: 1 and 1).
Calling `TSMSimulateAppActivated` by hand gave `IsTSMContextActive 1` too, which located the fault in the condition.  Fix: WindowServer main 2f2c093 (`GetKeyFocusProcess` answers with the registered PSN of the holder's main connection; `test_wire.c` updated, not run here).

**What happens now when a key is typed (Ainu mode selected, AinuIM running):** the key is taken by TSM (`TSMProcessRawKeyEvent` returns 0, no plain letter any more), `tctx` looks up `com.apple.inputmethodkit.launcher`, `.launchagent`, `.getxpcendpoint`, the agent receives ~100 Mach messages
per 4 keys; but AinuIM receives none (dtrace, `darwin_mach_msg2`) and no `setMarkedText` reaches the text view: the key is lost.  Two things were needed to get this far, both dev stage:
(1) the agent's Mach services have to belong to a job of the **stack's** launchd (`d/darwin/inputmethodkit/launchd/com.apple.imklaunchagent.plist`): the per-user launchd (`/usr/libexec/launchd /System/Library/LaunchAgents`) also starts the agent from the Mac's plist file (the file must exist: `isLaunchdOption`) and the copy it starts checks in
fine; the copies the stack launchd starts exit with status 1 when the name is claimed (decompiled `entry`: `bootstrap_check_in` fails -> exit status = the kern_return; launchd: "known already, or not allowed"); without any job in the stack launchd the agent's check-in was refused for every start;
(2) the stack launchd of the image must be the new one (320 byte program path: d 0ad57e8) or the Safari helper of the view-bridge loop is not found (91 look-ups in one run).
**Where it stops (evidence, not yet fixed):** on a `launcher` message (id 8000, `kInputMethodExecutablePathKey`, `kInputMethodBundleIdentifierKey`) the agent (`FUN_100004c34`, decompiled) checks the bundle against the Input Methods folders (`FSFindFolder` 'inpf' in three domains, compared by file resource identifier),
`IMKServer isValidBundleIdentifier:`, the bundle id contains `inputmethod`, `IMKServer connectionNameFor:`; then it asks LaunchServices `__LSCopyApplicationsWithPath` (if LaunchServices knows an application at that path the agent takes the "already there" path) and otherwise launches through LaunchServices
(`FUN_100006400`, "launchViaCSUA") or, when `/etc/rc.cdrom` exists (the live image has it) and the input method is not an extension, `posix_spawn`s the executable after looking in `kern.proc.all`.  During typing `launchservicesd` handles ~750 messages and AinuIM is never connected, so one of these
(the `inpf` folder look-up of CoreServices, LaunchServices' application registry for `/System/Library/Input Methods`, the open request) fails with -50.  Also seen: the agent calls `csops` ops 0 and 16 (status, DER entitlements) for the registering process (darwinator answers 0 and ENOENT: "unsigned program", docs in `syscalls_posix.c`);
the Mac's agent refuses an endpoint registration whose signing id differs from the bundle id, so the signature emulation of darwinator (CS_OPS_STATUS flags, IDENTITY from LC_CODE_SIGNATURE) is the second suspect.  Next: `-[IMKLaunchAgent ...]` logging (`imklaunchagent_logging` etc. in `~/Library/Preferences/imklaunchagent.plist` did not produce `/tmp/IMKLaunchAgentLog.txt`; os_log is not served on pearOS: a logd stand-in or running the
agent under dtrace `pid` probes is needed), or the same chain on the Mac with the Mac's log (`log show --predicate 'process == "imklaunchagent"'`) compared line by line.


**Update (later 2026-12-19, VM dv23 + cache6 + the by-hand installs `~/.pear/im/stage`, `vminst4.sh`).**  Correction of the above: the launchservicesd traffic (~750 messages) is loginwindow polling, not the agent (the agent sends launchservicesd nothing: `/var/run/pearos-lsd-log` + `/var/log/launchservicesd.log`),
and the "100 agent messages" came from the respawn loop of the stack launchd's copies.  Measured cleanly (dtrace `darwin_mach_msg2` by pid of the running agent, 12 s, four keys): **the agent receives 0 messages while tctx sends ~100**, although tctx looks up `.launcher`, `.launchagent`
and `.getxpcendpoint` once and TSM says it took the key.  So the client's requests do not arrive at the agent's ports: suspect the ports (the Mach services are declared by the stack job but the running agent is the per-user launchd's copy: with two launchds and two copies the receive rights may sit with the
wrong instance; `launchd.c` "the port of X is dead, the job runs: no second instance" path) or the CFMessagePort / NSXPCListener check-in being served by another launchd.  Next step (not done): run the agent ONLY from the stack job (the per-user launchd's copy removed: drop `/System/Library/LaunchAgents/com.apple.imklaunchagent.plist`
contents to a stub that still exists, or make the per-user launchd skip labels owned by a stack job) and repeat the count; then the Mac comparison (the Mac VM hung under `sudo log stream` + `launchctl asuser 501` over ssh: use the QMP/GUI route or a launchd job to start `log stream`).
Other findings: `sel2` selects the Ainu mode only when the parent `com.apple.inputmethod.Ainu` is enabled first in the same run (`sel2 com.apple.inputmethod.Ainu com.apple.inputmethod.AinuIM.Ainu`: parent -50, mode 0); the user cfprefsd processes are named `cfprefsd` but `pkill -x` did not stop them;
stale processes of earlier `wsbsd_macstack` restarts stay (two TextInputSwitchers): a clean boot per experiment is needed.  Done for the image: `apps/ainuim/bsd.manifest` (apps main 4dba341; the loop installs `/System/Library/Input Methods/AinuIM.app`) and `SDK/include-macho/InputMethodKit/InputMethodKit.h` (SDK main b7793c1, hand-written declarations the FreeBSD build needs; the first FreeBSD build of AinuIM is untested).

**Next break found (dv24 + cache6, one stack launchd, the IMK agent started on demand by the stack job; the per-user launchd's file is a stub with no RunAtLoad/KeepAlive/MachServices, `~/.pear/im/imkstub.plist`, the real plist is not needed, only a file at that path).**
The chain works up to the input method's registration: tctx's first key makes the stack launchd start `imklaunchagent` (parent = the stack launchd), the agent asks LaunchServices, `runningboardd` starts `/System/Library/Input Methods/AinuIM.app/Contents/MacOS/AinuIM`
(`runningboardd.log`: "started ...AinuIM", job `application.com.apple.inputmethod.Ainu...`).  The agent then calls `csops` **op 11 (CS_OPS_IDENTITY)** on AinuIM (dtrace `darwin_csops`) and darwinator answers ENOENT: `-[IMKLaunchAgentEndpointRegistry setIMKXPCEndpoint:forBundleIdentifier:]` (decompiled,
0x1000024ec) compares `SecTaskCopySigningIdentifier` with the bundle identifier the input method gives and `invalidate`s the connection when they differ, so the endpoint of the IMK server never reaches the client and the key is lost (TSMProcessRawKeyEvent returns 0, no marked text).  This replaces the earlier guess about
op 0 / op 16 (those are status and entitlements).  Fix written, NOT yet booted: darwinator `fix/csops-identity` (a5ab894, CI green: hygiene, SIP): op 11 returns the 8 byte fake blob header (0xfade0cc0, length) and the CodeDirectory identifier from LC_CODE_SIGNATURE, else the CFBundleIdentifier
of the bundle the executable stands in (what an ad-hoc signature made by an install tool would carry; our builds are unsigned).  The 8 byte header is from memory of XNU (`fakeheader`): check it on the Mac with a program that calls csops(CS_OPS_IDENTITY) on an ad-hoc signed program.  Testing needs the kernel module of that
branch in an image (`kldunload darwinator` is refused while Mach programs run, "Device busy"): the next ISO build, or a boot with the module put in place before the loader.  The single-launchd finding: the stock login starts two stack launchds ("/sbin/launchd /usr/sbin/notifyd ..." twice, both parent 1) when the stack is also started by hand;
start nothing by hand after the install, log in once (vminst5.sh without the `faststart` of the stack is the clean way), then the job of d (`com.apple.imklaunchagent`, no KeepAlive) owns the services and the agent is no longer respawned.  Product consequence: the image ships a stub for `/System/Library/LaunchAgents/com.apple.imklaunchagent.plist` (our own text), not Apple's file.

Tools (all in `apps/ainuim/test`, Mach-O built on the Mac VM): `sel2`, `tisls`, `tctx`, `tctx2`, `tsmact` (events, Carbon activation, key focus PSN, TSM state over time), `tsmstate` (private TSM state of a process), `lldb2.py` (lldb script for the Mac: breakpoints inside HIToolbox by distance from `TSMProcessRawKeyEvent`); a typing run on the Mac VM with QMP key events and the unified log (`log show --predicate 'process == "imklaunchagent"'`) is the reference.  The picture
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
