# ControlCenter replacement (pearOS ControlCenter in place of Apple's, macOS 26.7.2)

Goal (user, 2026-11-18): our own ControlCenter that can replace the real one on a real macOS, like `apps/dock-cocoa` does for the Dock; **same XPC services and same SkyLight calls** as the real one. Method = the Dock's: trace the real process with dtrace, reproduce, compare (`research/dock-trace/compare.py`), REA for what a trace cannot tell (prototypes, call sites).

## What the real ControlCenter is (Mac VM, 26.7.2)
- `/System/Library/CoreServices/ControlCenter.app`, launchd job `com.apple.controlcenter` (`/System/Library/LaunchAgents/com.apple.controlcenter.plist`): MachServices `com.apple.controlcenter.ccutil`, `com.apple.SystemBannerService`, `com.apple.SystemBanner`, `com.apple.controlcenter.controlcentermodule`, `com.apple.controlcenter.show.toggles` (HideUntilCheckIn), `com.apple.controlcenter.statusitems`, `com.apple.usernotifications.delegate.com.apple.controlcenter.notifications.airplay`; KeepAlive SuccessfulExit=false, ThrottleInterval 1, Aqua only. Unlike the Dock it IS an AppKit/SwiftUI app (links ControlCenter.framework, CoreWLANKit, CoreBrightness, DisplayServices, Focus, DoNotDisturb, SidecarCore, ...).
- It owns the **menu-bar status items** (windows at level 25, owner "Control Center": Spotlight 1063,0 31x30; Control Center icon 1094,0 42x30; clock/date 1136,0 144x30 on a 1280x800 display) and the **panel** (window level 22, 800,0 656x964 incl. margins; visible panel x 967..1273, y 35..561, opens on a click of the icon).
- Panel content (reference screenshot, no network/Bluetooth hardware on the VM): top "System recently" pill; Wi-Fi / Bluetooth / AirDrop tiles (state "Off"); Now Playing tile; Stage Manager and Screen Mirroring round buttons; Appearance (dark/light) button, Screenshot button, Focus pill; Display slider; Sound slider (+ AirPlay button); "Edit Controls" pill. Panel colour ~ (61,61,61), tiles (111,111,111) over a white desktop (material/blur not measured yet).

## Startup trace (research/cc-trace)
`capture.sh` = dtrace of the real process (`launchctl kickstart -k` while `dtrace -W` waits; `killall` does NOT work here: the trace stops after 5 lines); `real-controlcenter-startup-macos26.7.2.txt` (1864 lines: 34 LOOKUP, 84 XPCSVC lines, 1098 PREF, 226 SLS, 16 OBJC, 400 OPEN). `trace-ours.sh` + `cc-switch.sh ours|real|stop` run ours as job `com.pearos.controlcenter` (same MachServices as Apple's plist; Apple's job booted out) and trace it the same way. Always restore with `sh cc-switch.sh real`.

## Status
| kind | real | ours |
|---|---|---|
| LOOKUP | 13 | 13 same, same order |
| XPCSVC | 59 | 59 same, same order (5 of them are our own listeners) |
| PREF | 47 | 47 same |
| SLS | 226 | ~120 (status-bar windows + the startup queries; the rest is called inside SkyLight/AppKit or needs prototypes) |
| OBJC (CAContext) | 16 | 13 (addFence:, setPayload:, dealloc missing) |

## SkyLight: the status-bar path (dtrace args, `sbargs*.d`, results `sbargs*-real.txt`)
Each status item = `SLSNewWindowWithOpaqueShape[AndContext](cid, type 5, region, opaque, options 0x10000, tags, ...)` then `SLSSetWindowClientPerceivedType(cid, wid, 5, ...)`, `SLSCreateLayerContext` + `SLSSetWindowLayerContext`, `SLSSetWindowEventMask`, `SLSSetWindowTitle`/`SLSSetWindowProperty`, `SLSAddTrackingRegion`, then in ONE transaction: `SLSTransactionSetWindowTags` (x2), `SLSTransactionSetWindowShadowProperties`, `SLSTransactionSetWindowLevel(tx, wid, 0x19=25)`, **`SLSTransactionSystemStatusBarRegisterSortedWindow(tx, wid, sortKey, identifier, 0x590|0x490, 0|2)`** (sort keys 0x7ffffff5 and 0x7fffffe1: positions counted from the right edge), `SLSTransactionSystemStatusBarSetItemPrivacyIndicator`; afterwards `SLSSystemStatusBarGetWindowPreferredPosition(cid, wid, &out)`, `SLSCopySystemStatusBarMetrics`, `SLSPackagesSetWindowConstraints`. The 4th argument of RegisterSortedWindow is an object (the dump shows a string/UUID-like value): **REA (SkyLight pseudo-code, 2026-11-18): the prototype is `(tx, wid, int key, CFString ident, uint a, int b, float f, uint last)`** (opcode 0x3a in the transaction stream; the real ControlCenter does NOT call it itself: REA found no reference in the binary, AppKit's NSStatusBar does, `systemStatusBar` is imported); the other prototypes still to be taken with REA (thin x86_64 slice of the ControlCenter binary + SkyLight from the cache).
In the real process these are called by AppKit (NSStatusItem / NSStatusBarWindow); ours calls SkyLight directly (the Dock's method) so that it runs on pearOS's SkyLight too.

## Done 2026-11-18
Three status windows (Spotlight, Control Center, clock) at level 25 with drawn content, registered with the status-bar call; `CCSkyLightStartup.m` (table of the real startup queries), `CCPrefs.m` (47 keys), `CCServices.m` (59+13).

## Panel (2026-11-18)
`CCPanel.m`: window 800,0 656x964 at level 22 (the real one), panel x 966..1274, y 34..533 (r 37), tiles measured on the real panel (Wi-Fi/Bluetooth/AirDrop 140x63, Now Playing 140x140, round buttons 63, Display/Sound 292x63, Edit Controls pill), colours panel 61 / tile 111 / icon disc 147 / white button, labels and sliders drawn with Core Graphics + Core Text (glyphs are vector approximations, not SF Symbols). Opens on a click of the Control Center item, closes on a click outside (`CCInput.m`: CGEvent tap scaffolding; TCC rows for com.apple.controlcenter are set by `research/cc-trace/deploy-ours.sh`). Pixel comparison of the panel area against a screenshot of the real one (Wi-Fi and Bluetooth off, nothing playing): mean difference 4.5 / 255 (first draw 21.5: a colour-space conversion made the greys lighter; fixed by using the bitmap's own RGB space). Not done: the real material (blur/vibrancy: the real tiles are translucent over the wallpaper), shadow, states and actions (all tiles are static), the top "System recently" pill, SF Symbols glyphs, animations.

## Controls, edit mode, gallery (2026-11-18)
Model (`CCControls.m`): a catalog of 25 controls (the default 11 plus the gallery's: Alarm, Stopwatch, Timer, Scene, Tile Windows, Run Shortcut, Voice Memo, Quick Note, Recognize Music, Start Screen Saver, Keyboard Brightness, Lock Screen, Fast User Switching, Battery, Clock), a 4-column grid (pitch 76.33 x 76, cell 63, measured on the real panel), layout saved in the preference key `pearos.CCLayout` of `com.apple.controlcenter` (the real layout store was not found: only `ControlCenterDisplayableChronoControlsProviderConfiguration` and `NSStatusItem` keys are visible). Panel (`CCPanel.m`) draws from the model; **Edit Controls** = edit mode like the real one: minus badges on every control (click removes), empty slots (2 extra rows, panel grows to y 644), the "+" button in the menu bar (window 1046,0 48x30), drag a control to another free cell, **gallery window** (`CCGallery.m`, level 23, 736x670 at 226,45): search field (typing filters, Escape or Done closes), 17 categories, What's New banner, Suggestions, one section per category, click on a control adds it to the first free place. Input: CGEvent tap (mouse down/drag/up, scroll, keys).
Actions (`CCPerform`): Dark Mode toggles the system appearance (SLSSetAppearanceThemeLegacy, verified: the whole system switches); Wi-Fi (CoreWLAN setPower), Bluetooth (IOBluetoothPreferenceSetControllerPowerState), AirDrop (com.apple.sharingd DiscoverableMode), Stage Manager (com.apple.WindowManager GloballyEnabled), Focus (our key: the real toggle goes through the DoNotDisturb framework, not done), Screenshot / Clock / Voice Memos / Notes / Shortcuts / Screen Saver launch the app, Screen Mirroring opens the Displays settings, Now Playing play/pause through MediaRemote, Display and Sound sliders (drag; DisplayServices brightness; volume is stored only: no audio device on the VM). The VM has no Wi-Fi, Bluetooth, audio or display hardware, so those calls are written but **not verified**; only the appearance toggle and the layout editing are.
Detail pages (`CCPageRows`): a click on the label area of Wi-Fi, Bluetooth, AirDrop, Focus or on the title of Display / Sound opens the small page that replaces the panel (measured on the real Wi-Fi page: 308 x 82 at 964,36, radius ~20, switch on the title row with a 57 x 24 track and a 32 x 20 knob, divider, "Wi-Fi Settings…" link; pixel difference 3.1 / 255). The pages of the other controls follow the same shape but were NOT compared with the real ones. Now Playing polls MediaRemote once a second (title, artist, artwork, play state; checked only for the "nothing plays" case).
Menu-bar extras (`CCExtras.m`): Battery, Wi-Fi, Bluetooth, Sound, Focus, Now Playing, Screen Mirroring, Display, AirDrop, Stage Manager, Keyboard Brightness, user switcher, right to left from the left edge of the Spotlight item (32 wide each), shown when `NSStatusItem VisibleCC <name>` of com.apple.controlcenter is true AND the hardware exists (battery via IOPS, Wi-Fi via CoreWLAN, Bluetooth controller, Focus active). On the Mac VM the REAL ControlCenter shows none of them even with the keys set (checked: no Wi-Fi/Bluetooth/battery hardware), so the look of the extras is NOT compared with the real one; our test switch is the key `NSStatusItem VisibleCC pearos.forceExtras`. A click on an extra opens the page of its control under it.
**Focus (real, 2026-11-18):** through the DoNotDisturb framework (`DNDModeAssertionService` client `com.apple.controlcenter.dnd`: take / read / invalidate an assertion; mode ids `com.apple.donotdisturb.mode.default`, `com.apple.sleep.sleep-mode`, `com.apple.focus.personal-time`, `com.apple.focus.work`). Verified on the Mac VM: the tile turns purple and reads "Do Not Disturb", a separate probe sees the active assertion, a second click ends it. It only works because our binary is signed ad hoc WITH the real ControlCenter's entitlements (`codesign -d --entitlements :- .../ControlCenter`; the ones that matter: `com.apple.private.donotdisturb.*.client-identifiers` containing `com.apple.controlcenter.dnd`, `com.apple.security.temporary-exception.mach-lookup.global-name` with `com.apple.donotdisturb.service`); a process without them gets `BSServiceConnectionErrorDomain 3`.
**FreeBSD bindings (temporary, user's request 2026-11-18), `CCPlatform.c`** (plain C): volume = `mixer(8)`, brightness = `backlight(8)` or `hw.acpi.video.lcd0.brightness`, battery = `hw.acpi.battery.*`, keyboard backlight = `dev.clevo_dchu.0.kb_brightness`, Wi-Fi = `ifconfig wlanN up/down` (UP flag; used when CoreWLAN is absent), Bluetooth = `ngctl list` (ubt node + hci) and `service bluetooth onestart/onestop` (used when IOBluetooth is absent), Focus = usernoted over NSXPC (`setFocus:` / `focusWithReply:`, protocol of d/bsd/usernoted; used when the DoNotDisturb framework is absent), appearance = `AppleInterfaceStyle` of `~/Library/Preferences/.GlobalPreferences.plist` (when SkyLight has no `SLSSetAppearanceThemeLegacy`). The macOS framework is tried first, the FreeBSD binding is the fallback, so the same source runs on both. Tested on the FreeBSD VM (14.5): `make check-platform` in `apps/controlcenter-cocoa` (no devices there: every getter returns "none", every setter refuses; with fake `mixer`, `backlight`, `ifconfig`, `ngctl`, `service` scripts in `test/fake.sh` the values read and change correctly). Not run on a machine with the real hardware, and the usernoted / appearance fallbacks have not run on pearOS yet (only compiled on the Mac).
**Symbols (2026-11-18, after the owner asked whether the repo's Assets.car were used: at first they were NOT, glyphs were vector drawings):** `CCSymbols.m` now draws the real SF Symbols from the Mac's own catalogs at run time with CoreUI (`CUICatalog namedVectorGlyphWithName:...`, `rasterizeImageWithTintColor:usingScaleFactor:forTargetSize:`): `CoreGlyphs.bundle` (public) and `CoreGlyphsPrivate.bundle` (bluetooth, airdrop ...); nothing of Apple's is stored in a repository. The catalogs in `CoreUI/catalogs/` were checked: `ControlCenter/Assets.car` and `ControlCenterHelper/Assets.car` hold only legacy/auxiliary art (knob, slider-fill, MenuExtra-*.pdf, ExtendDisplay, MirrorDisplay), not the Tahoe toggle glyphs; those are SF Symbols (public ones are in `CoreGlyphs`, which is NOT in the repo yet: 105 MB, see CoreUI/README.md; the private ones are in `CoreUI/catalogs/CoreGlyphsPrivate`, 1655 names). Finding: with both CUICatalog objects alive the public one stops finding names, so only one is open at a time. Mapped so far: wifi, wifi.slash, bluetooth, moon.fill, circle.lefthalf.filled, play/pause/forward/backward, speaker, speaker.wave.3, airplay.audio, rectangle.on.rectangle, sun.min/max, alarm, stopwatch, timer, lock ... (`symbolFor` in CCDraw.m); AirDrop, camera.viewfinder and Stage Manager still use the vector fallback (the private airdrop symbols are layered and rendered as a dot by this call; camera.viewfinder did not render). Panel difference against the real screenshot stays at 4.4 / 255.
**Lists in the pages (2026-11-18):** Focus = the modes of `DNDModeConfigurationService` (a dictionary mode id -> configuration; this VM has only Do Not Disturb), a click takes / ends the assertion (verified: check mark, the probe sees the assertion); Sound = CoreAudio output devices (dlsym; default output set with AudioObjectSetPropertyData) or `/dev/sndstat` + `hw.snd.default_unit` on FreeBSD; Wi-Fi = CoreWLAN scan (ssid, current) or `ifconfig wlanN list scan`; Bluetooth = IOBluetoothDevice pairedDevices with connect / disconnect. The CoreAudio, CoreWLAN, IOBluetooth and sndstat / scan paths could not be exercised (no such hardware on the VMs); the sndstat and scan parsers are tested with fake files (`make check-platform`).
**Backends in their own repositories (owner decision 2026-11-18):** the temporary bindings in `CCPlatform.c` and the direct framework calls in `CCControls.m` are to be replaced by the frameworks, one repository each, documented before implementation: `CoreAudio` (volume, outputs), `DisplayServices` (brightness), `IOPS` (battery), `CoreWLAN` (Wi-Fi), `IOBluetooth` (Bluetooth), `DoNotDisturb` (Focus; the verified API is written in its README).
Not done: dragging from the gallery (click instead), resize of a control (the real panel lets 1x1 controls become 2x1 etc.), lists inside the pages (networks, Bluetooth devices, sound outputs, Focus modes), the other menu-bar extras (Wi-Fi, Bluetooth, battery, Focus, volume...), real SF Symbols, the sidebar's coloured icons, material/blur.

## Dark Mode: where the real one writes (open requirement, owner 2026-11-18)
Requirement: our Dark Mode must change the appearance exactly where and how the real Control Center does, through SkyLight; the other backends become frameworks in their own repositories (`CoreAudio`, `DisplayServices`, `IOPS`, `CoreWLAN`, `IOBluetooth`, `DoNotDisturb`).
**Measured on the Mac VM 26.7.2 (corrects an earlier wrong note of this file, which said the preference was not written):** `SLSSetAppearanceThemeLegacy(x)` is `SLSSetAppearanceThemeOptions(x, 1)` (REA: it only forwards with options 1); calling it from a plain program with 0 and then 1 gives `defaults read -g AppleInterfaceStyle` = key absent (light) and then `Dark`. So **the window server writes the global preference `AppleInterfaceStyle` itself**: dark = the string "Dark", light = the key removed (the real panel's own button did not refresh in my test, which looked like a desync). Our `CCSetDarkTheme` therefore already does what the real one does on a Mac. What is still not traced: whether the real Control Center calls exactly this function (a dtrace of the real process during a click showed no appearance call, but the click may have missed the button) and which notifications the server posts.
On pearOS the server is WindowServer: **SkyLight/server/sls_session.c now keeps the theme** (`SetAppearanceTheme` 30175: theme int@0x20; `GetAppearanceTheme` 30176 returns it; default dark, `WSD_APPEARANCE=light` for the other) so that `SLSGetAppearanceThemeLegacy` gives the Mac apps a theme (it was a constant 0 = light, which made ControlCenter draw black glyphs on the dark bar). To do: write / remove `AppleInterfaceStyle` in the global preferences like the Mac's window server (through the cfprefsd of the image), post the theme-changed notification; the message layout of 30175 is a guess (size 0x28) until a real message is captured.

## Next
1. REA: prototypes of the remaining `SLSTransactionSystemStatusBar*`, `SLSCopySystemStatusBarMetrics`, `SLSSystemStatusBarGetWindowPreferredPosition`, `SLSPackagesSetWindowConstraints` (record in `apps/controlcenter-cocoa/SkyLightAPI`).
2. Three status windows (reuse `../dock-cocoa/DockWindow`), then the panel window; pixel diff against the real one (`research/dock-trace/pixdiff.py`).
3. PREF keys and the remaining SLS/CAContext calls until `compare.py` says same.
4. Behaviour: Wi-Fi/Bluetooth/AirDrop/Focus/Display/Sound through the same private frameworks on macOS, and through pearOS services on pearOS.

## Correction (2026-11-18): the Spotlight magnifier is not ControlCenter's
The real ControlCenter registers **two** status windows (dtrace of `SLSTransactionSystemStatusBarRegisterSortedWindow`: the clock and the Control Center icon); the magnifier at 1063,0 is Spotlight's own menu-bar item (the window list showed it for a while, and the real ControlCenter alone does not create it). Our ControlCenter no longer draws it (`CCStatusBar.m`); the extras now line up to the left of the Control Center icon.

## Status 2026-11-19 (on pearOS, FreeBSD VM)
* **Runs on pearOS** with the full Mach stack (launchd, notifyd, wsbridge, carender-stub, lsd/svc stubs) and the Mac's frameworks from the owner's cache; glass panel (own Liquid Glass compositor in WindowServer, calibrated on captures of a real Mac: dark and light), per-control layers with the hover and press springs, all the controls drawn like the real ones (Solarium `captures/27.0-arm64-cc-real`).
* **Preferences are the real ones.**  Layout: `~/Library/Preferences/ByHost/com.apple.controlcenter.bentoboxes.<host>.plist` (`boxes`: grid elements, instances, modules; read and written back in the same format, a new account gets the file at its first change); controls that are extensions: `ControlCenterDisplayableChronoControlsProviderConfiguration` in `com.apple.controlcenter.plist` (identity archives written like the real ones).  The list of Edit Controls comes from chronod's database (`chrono.sql`, table `Descriptors`).  Details: `apps/controlcenter-cocoa/pearos/README.md`.
* **Edit Controls works**: the gallery window is Liquid Glass like the real one, resize handle with the sizes of the real controls, rearrange, drag from the gallery to a cell.
* **Mouse on pearOS**: WindowServer delivers the event-tap data as the real `CGYEventTap` message (`wsbridge` forwards it to the port of the tap; a move with a button down is a drag).
* **Image**: `iso/build.sh` builds the Mach stack and this program into `/usr/libexec/pearos`; `rc.d/wsbsd_macstack` starts them when the Mac's frameworks are mounted (`CC_NO_STATUSBAR=1`: the Mac's SystemUIServer already draws the items of the bar).
* **Open**: vibrancy and the halo shadow, the private SF symbols (Dark Mode, AirDrop glyphs), the controls of the database that need an identity we cannot create without chronod, the hover and press springs seen on pearOS, GPU compositing of the glass.

## Status 2026-11-28 (reims GPU Mac VM, macOS 26.7.2, SIP off, `amfi_get_out_of_my_way=1`)
* The GNUstep Control Center of the top bar is removed (owner): `apps/controlcenter-cocoa` is the only Control Center.
* On the Mac our build crashed at start (`-[__NSCFType objectForKeyedSubscript:]` in `CCChrono loadAll`): Apple's `NSPropertyListSerialization` gives the references of a keyed archive as `CFKeyedArchiverUID` objects, not `{CF$UID}` dictionaries; `uidDeref` takes both now.  It runs in place of Apple's (`cc-switch.sh ours`): status items (Control Center icon, clock), the panel opens on a click.
* Seen against Apple's on the same screen (`mouse 1115 15 click`): ours has no glass under the panel and no platters / titles on the module tiles (Wi-Fi, Bluetooth, AirDrop show only an icon and "Off"), Focus has no pill, the Display / Sound modules have no platter, Edit Controls has no pill; Apple's also highlights the menu-bar icon with a pill and dims the screen behind the panel.  Spotlight, Siri and the location arrow disappear from the bar when Apple's ControlCenter is not running: they are status items hosted by ControlCenter (`com.apple.controlcenter.statusitems`), not by their own processes.  Next: the glass / platters on macOS (the real material), the hosted status items, then the pixel comparison.
* **Glass from the system (2026-11-28, owner: the material lives where macOS keeps it, reusable by every program):** the panel and the Edit Controls gallery are `NSWindow`s like the real `ControlCenterApp.ModuleWindow` (`CCModuleWindow.m`; the program became an AppKit agent: `NSApplication`, accessory, `[NSApp run]`); each glass shape is an `NSGlassEffectView` with the private `_variant` 9, which is the system's Control Center glass (`Material._GlassVariant.controlCenter`; evidence and the variant table in `Solarium/docs/CONTROLCENTER-GLASS.md`).  The hand-written `glassBackground` values (`CCGlass.m`) are gone.  Seen on the Mac: the panel looks like the real one (frosted modules, titles, Focus, the pill), Edit Controls opens with the glass gallery.  Still different: the face matrix of the real glass (black 0.125, saturation 1.3, outer refraction: from SwiftUI's container), the empty cells in edit mode (grey discs), the AirDrop and Screenshot glyphs, the highlight of the menu-bar icon, the status items Apple's ControlCenter hosts (Spotlight, Siri, location).  `CC_SLS_PANEL=1` keeps the old SkyLight window (no glass).  Not yet tried on pearOS (it runs the Mac's AppKit from the cache: NSWindow + NSGlassEffectView should reach WindowServer as the same commit stream).
* **On pearOS (lab VM 2222, 2026-11-28):** the AppKit path does not run yet.  Found in order: (1) `+[NSAppearance _darkAquaAppearance]` throws without `/System/Library/CoreServices/SystemAppearance.bundle` (its `.car` catalogs are not in the dyld cache: a data file `macdeps` has to bring, never committed); with it (2) `NSApplication init` of a bare binary asserts in `_currentAppIsViewService` (needs a bundle; ControlCenter.app is one); then (3) **`NSApplication init` hangs**: the main thread waits on an `os_unfair_lock` (darwinator: "ulock stuck") whose owner thread sits in `mach_msg`, also with the current darwinator and every service of `d` (tccd, distnoted, analyticsd, opendirectoryd ...); still missing at that point: `com.apple.pasteboard.1`, `coreservicesd`, `diskarbitrationd` (and logd, never stubbed).  Same hang in a bundle probe without our code, so it is AppKit's start on pearOS, not the panel.  The image therefore starts Control Center with `CC_SLS_PANEL=1` (iso c7e35c5): the SkyLight panel, drawn by WindowServer, no glass.  Next: find the message the owner thread waits for (which service), then the glass through `NSGlassEffectView` on pearOS.
* **On pearOS, solved (2026-11-28, lab VM 2222):** the AppKit path runs; the panel is an `NSWindow` at 800,0 656x964, level 22, with the system's glass.  What it took, in order:
  1. **darwinator**: the workqueue table had 16 entries: the 17th Mach process of a session (with all the services of `d` running) got no workqueue, so no thread, and its listeners never answered (cfprefsd, opendirectoryd: every client hung in `getpwuid` / CFPreferences).  Now one entry per process, allocated and reused; the pthread registrations went from 64 to 512; `thread_get_state` reads the other threads of the process (`dyld/tools/stackdump.c` uses it to print every thread's stack).
  2. Data files the image already has, the lab VM did not: `SystemAppearance.bundle` (AppKit throws in `+[NSAppearance _darkAquaAppearance]` without it), `/usr/lib/libobjc-trampolines.dylib`.
  3. **Framework aliases** (`Foo.framework/Foo`, `Versions/Current`): AppKit soft-links ViewBridge by the alias path and asserts in `_currentAppIsViewService` when that fails; `dyld/tools/fwskel.py --tree ROOT` makes them, the ISO runs it.
  4. **LaunchServices**: our `lsd` (`com.apple.lsd.mapdb`) instead of `lsd-stub`, which does not answer NSXPC: a worker held the CoreServicesInternal file-cache lock while waiting for `_LSCopyServerStore`, and `-[NSApplication _initializeSafeAperture]` waited for that lock.
  5. Stand-ins without which `NSApplication init` does not finish: `coreservicesd`, `configd` (svc-stub), `DiskArbitration` / `containermanagerd` (xpc stub); `hid-stub`, fonts, ViewBridgeAuxiliary, windowmanager were not needed (tested one by one).
  6. **Placement**: the window server learns the frame, level and order of the panel from SkyLight transactions that `CCModuleWindow` sends (move, shape, level, order; the same values AppKit has).  How the Mac's AppKit hands the frame of a window it orders in is still not decoded (no 30429 on the Mac either: `mach_msg2_trap` trace of an AppKit probe shows only `CopySpacesForWindows`, `CopyBestManagedDisplayForRect`, `ManagedDisplayCurrentSpaceAllowsWindow`, then the CA commit and its fence).
  7. **The material**: without a Metal device AppKit builds `NSGlassEffectView` as its non-SDF form: a `CAPortalLayer` and a layer with the `vibrantColorMatrix` filter (inputColorMatrix: R = G = B = 0.15 bias, alpha row 0, backdropAware), i.e. 15 % lighter than what is behind (premultiplied with an alpha of 0: it adds).  WindowServer now decodes `PortalLayer` (0x2a) and the inputs of `Filter` (0x12) (type table of `CA::Render::Decoder::decode_object` read from QuartzCore 26.7.2; atoms from `CAInternAtom`: vibrantColorMatrix 741, inputColorMatrix 364) and paints the filter that way.  The SDF Liquid Glass (glassBackground) needs Metal on pearOS (repository `Metal`): then AppKit sends the same tree as on the Mac and WindowServer applies the glassBackground values it receives.
  The image (iso 7c97fae) starts it this way; `CC_SLS_PANEL=1` keeps the SkyLight panel.

## The menu-bar items, pixel by pixel (2026-11-29)
**Measured in the real process.** `Solarium/tools/layer-dump` and a status-item dump (`sbdump.dylib`: each NSStatusBarWindow's item, `_priority`, autosave name, length, behavior) were injected into the real ControlCenter on the Mac VM. It has three NSStatusItems, right to left:

| item (window title = autosave name) | priority (sort key) | behavior | window |
|---|---|---|---|
| Clock | 0x7ffffff5 | 240 | 1143,0 137x30 |
| BentoBox-0 (the Control Center icon) | 0x7fffffe1 | 112 | 1101,0 42x30 |
| WiFi | 1000 | 34 | 1063,0 38x30 |

* **Layout:** each window's content view is at (8, 4), 22 high. The content is SwiftUI (a CGDrawingLayer, no filters).
* **Owner:** CGWindowList shows the windows owned by "Control Center", the localized name from `InfoPlist.loctable`.
* **Spotlight:** the magnifier is not there; it belongs to Spotlight.

**Drawn content, fitted against the real screenshot** (`symfit` / `textfit` on the Mac VM: candidates drawn over a capture without the items, rms against the real one):
* **Clock:** "EEE MMM d  HH:mm" (two spaces), monospaced-digit system font 13 pt regular, white alpha 0.9.
  * The text sits where AppKit's `drawAtPoint (8, 8)` puts it.
  * Width = text + 26.
  * Fit: rms 0.34.
* **BentoBox-0:** `switch.2`, 14 pt medium, medium scale (18 x 16), at (12, 7), alpha 0.9. Fit: rms 0.39, max 1.
* **WiFi:** `wifi.exclamationmark` (the VM has no network), 14.5 pt semibold, bars at 0.25, at (9, 7). Best fit rms 6.5, max 73: the real glyph differs a little; **open**.
* **Light mode:** colours not measured yet (black 0.85 is a stand-in).

**Ours** (`apps/controlcenter-cocoa/CCStatusBar.m`):
* The same three windows, titles, priorities, geometry and drawing. Measured on the Mac VM in place of Apple's: clock and icon equal, Wi-Fi as above.
* The symbols come from AppKit's NSImage, loaded at run time.
* On pearOS it needs the SF Symbols catalogs (`macdeps/framework-resources.sh` now brings `CoreGlyphs*.bundle`; iso's `wsbsd_macdeps` makes the `CoreServices` links the Mac has).
* WindowServer now decodes `SystemStatusBarRegisterSortedWindow` (transaction op 58 of 26.7.2: wid, priority, name, flags, a number, width, a number; from the decompiled `PKGTransactionSystemStatusBarRegisterSortedWindow`). Without it the item's transaction stopped there and the windows were never ordered in.
* On pearOS SystemUIServer (`apps/topbar`) hides its own strip while this ControlCenter runs.

**Found on the way: macOS 26 hosts every app's status items in ControlCenter.**
* A test program's NSStatusItems (`_statusItemWithLength:withPriority:`) did not appear while ControlCenter was stopped.
* With it running, they appeared as windows owned by "Control Center".
* A full replacement must therefore serve the other apps' items too: the `com.apple.controlcenter.statusitems` service, the "replicants" of AppKit's NSStatusItem. Not done yet.

**Not replaceable:** the left part of the menu bar (the Apple menu and the app's menus) is the `Menubar` window of Apple's WindowServer.

## The clock follows the clock settings (2026-11-29)

The real ControlCenter reads the domain `com.apple.menuextra.clock` and redraws at once when a key changes:

| key | values |
|---|---|
| `ShowSeconds` | on / off |
| `ShowAMPM` | on / off |
| `ShowDayOfWeek` | on / off |
| `ShowDate` | 0 when space allows, 1 always, 2 never |
| `IsAnalog` | on / off |
| `FlashDateSeparators` | on / off |

The 12- and 24-hour choice comes from the global keys `AppleICUForce12HourTime` and `AppleICUForce24HourTime`. ControlCenter applies them when `AppleTimePreferencesChangedNotification` arrives.

It formats the date and the time separately, then joins them with two spaces (one space for the day alone). Formats read on the Mac VM with `research/cc-trace/fmtlog.m` injected into the real process:

| setting | format | width (px) |
|---|---|---|
| default | `EEE MMM d` + `HH:mm` | 140 |
| seconds | `HH:mm:ss` | 160 |
| no day of the week | `MMM d` | 114 |
| date never | `ccc` + time | 90 |
| 12-hour | `h:mm a` | 162 at 12:53 |
| 12-hour without AM/PM | `h:mm` | — |
| analog | a clock face | 44 |

Ours (`CCStatusBar.m`) does the same.
- **Text variants:** compared with the real one in the same minute (`clockab.sh`), every text variant matches pixel for pixel (max 1 of 255).
- **Analog face:** fitted with CoreGraphics (`anafit.m`), rms 5.7. The remaining difference is the shape of the hands.
- **On pearOS:** the variants behave the same and follow the settings at once, tested with `defaults` and `postnote` on the lab VM. ICU's data is missing there, so the fields are filled one by one.
- **Windows:** when the clock's width changes, the item windows are reshaped with `SLSSetWindowShape`, as `NSStatusBarWindow` reshapes, instead of being made again.

## Hosting the status items of other applications (2026-11-29)

**How macOS 26 does it (Mac VM, decompiled AppKit / FrontBoard / BoardServices, `log stream` of the real flow):**
* An application's `NSStatusItem` is an `NSSceneStatusItem`. AppKit asks for a FrontBoard scene from the workspace service of the BoardServices domain `com.apple.controlcenter` (Mach name `com.apple.controlcenter.statusitems`).
* The host is AppKit's `NSStatusItemHostListener` inside ControlCenter. Its delegate gets `statusItemListener:addedStatusItemHost:`. The host activates and calls `createStatusItem`, which gives an `NSSceneHostingStatusItem`. The scene's content is a `CALayerHost` in a status bar window of ControlCenter.
* ControlCenter's own items are NSStatusItems too, made with `_statusItemWithLength:withPriority:`. AppKit lays them out together with the hosted ones.
* The window server places every status item window. `SystemStatusBarRegisterSortedWindow` (op 58) registers the window. The windows sit side by side from the right edge, highest priority rightmost.
* FrontBoard in ControlCenter treats each client as a RunningBoard process. Its calls are the launch request, `lookupHandleForPredicate:error:` (pid predicate), death monitoring and workspace assertions.

**On pearOS:**
* ControlCenter runs as the launchd job `com.apple.controlcenter` with its MachServices (`apps/controlcenter-cocoa/launchd`). The image installs it in `/usr/libexec/pearos/jobs`.
* `CCAppStatusItems.m` is the host. `Info.plist` has `BSServiceDomains`, as Apple's.
* runningboardd (`d/darwin/runningboardd`) answers the handshake: `RBSOSServiceProcessIdentity` for launchd jobs (FrontBoard then allows scene reconnection), `RBSOpaqueProcessIdentity` otherwise. It also answers `lookupHandleForPredicate:error:`. Wire format: `research/docs/RUNNINGBOARD-WIRE.md`.
* The window server lays out the status bar (`SkyLight/server/sls_statusbar.c`), orders the items in, and decodes ops 59 to 62.
* `ca_scene.c` paints `CALayerHost` content: the root layer of the hosted context, at the host layer's origin. A hosted context gets no screen window of its own.
* `ca_scene.c` now reads the anchor point of a layer with an extension block (ext + 0xc0). Layers with `anchorPoint = 0` were drawn centred on their position before.
* **Result:** the clock, the Control Center icon and Wi-Fi are hosted scenes, drawn at the Mac's places from the right edge.
* **Other processes' items.**
  * A test application started as a launchd job (`org.pearos.sitest`) gets its item hosted. ControlCenter logs `status item of (null) (pid ...)`, and the window server places it left of the Control Center icon.
  * runningboardd needed `executeLaunchRequest:error:` (FrontBoard's "FBProcess" request for an existing process) and `saveEndowment:withError:`. An unserved request ended the connection.
  * The same program started from an ssh shell never connects. The BoardServices activation message from a process outside the session of ControlCenter is not handled. Applications started by launchd, the Dock or the Finder are in that session.
  * **Open:** the hosted item's content does not show yet. The host layer has the right context (`LayerHost context 4`, the application's scene), but nothing is painted. Probably NSSceneHostingStatusItem keeps the host hidden until the scene fence completes (NSSceneFenceAction).
* **Debug aids:**
  * `/tmp/cc_os_log` makes ControlCenter print its os_log messages: FrontBoard, BoardServices, RunningBoardServices, AppKit. It uses libsystem_trace's `os_log_set_hook`, because pearOS has no logd.
  * `/tmp/cc_si_log` prints the hosting trace.
  * `WSD_TRACE` prints the status bar registrations and moves.
  * `CA_HOST_DEBUG` prints the hosted root layers.

## Clicks on the status items (2026-11-29)

* **Symptom.** On the ISO a click on the Control Center icon did nothing. ControlCenter's `NSStatusBarWindow`s kept the frame AppKit gave them at creation (x 0, y -30), so `controlItemFrame` never contained the click.
* **How the Mac does it** (decompiled AppKit and SkyLight, macOS 26.7.2):
  * The window server places the status item windows itself. It then sends the owner an AppKit-defined event with subtype 4 (`NSEventSubtypeWindowMoved`).
  * `-[NSWindow _internalHandleAppKitDefinedEvent:]` passes it to `-_windowMoved:`. That asks `NSCGSWindow -frame`, which calls `CGSGetWindowBounds`.
  * For a window of the calling process, `GetWindowBounds` reads the origin from the window's state memory (`window_update_origin`): a seed at 0x8, and the origin as floats at 0xc and 0x10.
  * `-_windowMoved:` drops the move while `+[NSCGSDisplayConfiguration displaysWillChange]` is YES. That value is `!SLSIsDisplayChangedSeedValid` (MIG 30473).
* **What pearOS does now:**
  * `wsd.c` keeps one state memory per Mac window. When the server moves a window, it writes the origin and bumps the seed (`wsd_window_state_moved`). It then posts the event (`wsd_tell_window_moved`, record from `ws_evrec_make_appkit`). The status bar layout calls it.
  * `sls_display.c` answers 30473 with valid. The recorded reply said 0, so every move was dropped.
* **Debug aid:** `CC_TRACE` logs the AppKit-defined events, `CGSGetWindowBounds`, the screens and `displaysWillChange` to `~/cc-ev.txt`.
* **Open:**
  * Spotlight's `makeKeyAndOrderFront:` blocks its main thread (lab VM, `SPOTLIGHT_TOGGLE_TEST`). The last os_log line is `_LSCopyApplicationInformationItem(... "ApplicationType")`.
  * The window server orders in a window whose frame it does not know as soon as it has content (`sls_carender.c`, `ca_pend_order`). That shows Spotlight's window at start.
  * Spotlight's own `NSStatusItem` (`SPOTLIGHT_ITEM=1`) blocks at start: hosting another process's item is not stable yet.

## Dock, Control Center and Spotlight on the ISO (2026-11-30)

* **Everything froze: launchd.** The session launchd ran at 100% CPU from the boot. A 9608-byte XPC message did not fit its 8 KB receive buffer. With `MACH_RCV_LARGE` the message stays queued (as on XNU), so launchd got `MACH_RCV_TOO_LARGE` forever. The ports behind it in its port set were never served. The Dock waited on IconServices and Launch Services, and Control Center and Spotlight waited too. Fixes: d ce739c6 (a 64 KB buffer; larger messages are dropped), darwinator 416c231 (without `MACH_RCV_LARGE` the message is destroyed, as on XNU).
* **White Dock icons.** The test VM's cache disk had no application resources. Run `macdeps/app-resources.sh DIR cache.img` with the VM stopped. Also, our Finder's `Info.plist` (kept over the Mac's because it names our executable) had no `CFBundleIconFile` / `CFBundleIconName`. apps: both added, `Finder`, as on the Mac.
* **Spotlight on the screen at the start, its text twice.** The server ordered in every window without a known frame once it had content (SkyLight 1717e50, from before the order operations were decoded). Spotlight never orders its window in until Command-Space. SkyLight c74e3c6 drops that rule (`WSD_AUTO_ORDER=1` brings it back). On the lab VM a plain AppKit window (mbapp) still comes up through its own order message.
* **Command-Space needed a focused window.** Listen-only taps saw keys only as copies of events posted to the key window. WindowServer 96d923e hands a key to the taps when no window has the keyboard, as a Mac session tap sees every key. On the lab VM Command-Space opens and closes Spotlight on an empty desktop.
* **No GPU on the ISO test VM.** The VM was started with plain `virtio-vga` and in CI mode (`-smbios type=1,product=wsbsd-ci`). CI mode skips the GPU detection. Use `iso/tools/run-vm.sh` with `GL=1` (`virtio-vga-gl`, `gtk,gl=on`): the GPU report says "GPU (OpenGL ES compositor)" (virgl). The log line "GL compositor unavailable" printed after a working GL compositor was a misplaced `else` (WindowServer e0bd536).
* **Open.** Spotlight's content is drawn at the wrong place: the text twice, 128 px apart, and the glass capsule offset by the window's origin. This is the hosted-content offset issue.
* **Update (later on 2026-11-30).** Spotlight's text twice was not a second window. An NSTextField's text arrives as a format-18 image (grey + alpha, two bytes a pixel), and `ca_scene` read it as BGRA (WindowServer e83ca6e). Still open: the glass capsule. `WSD_GLASS_RECTS=1` shows it first at 0,0 and then at -639,56 after an update of the layer tree.

## Clicks and sound of the menu bar and the panel (apps fix/controlcenter-clicks)

* **Clock.**  On macOS 26 the clock of the menu bar belongs to ControlCenter.  From the real binary (x86_64, `llvm-objdump -d`, the handler that logs "Sending mouse down event to Notification Center"): it makes an `NSXPCConnection` to the Mach service `com.apple.notificationcenterui.menu` with the protocol `NCNotificationCenterMenu` and sends `ncMenuMouseDown` on the press and `ncMenuMouseUp` on the release; with Option held the press toggles Do Not Disturb instead (not implemented).  Ours does the same; `notificationcenter-cocoa` serves the name (its job declares it) and shows the panel (only "Edit Widgets" so far: the list of delivered notifications is served to SystemUIServer's side only, the Mach `usernoted` is the Dock's part).  Not known: whether the real Notification Center acts on the press or on the release (ours: release); not checked: our client against Apple's Notification Center and Apple's ControlCenter against our server.
* **Sound.**  The output list and the slider use CoreAudio on pearOS too, where `coreaudiod` is installed, although the job keeps `CC_NO_SYSTEM_SERVICES=1` for CoreWLAN, IOBluetooth and MediaRemote.
* **Also.**  The Wi-Fi item opens the Wi-Fi page; the AirPlay button of the Sound tile opens the output list (it set the volume to 100 %); previous / next of Now Playing send MediaRemote 5 / 4 (they sent play / pause); Escape closes the panel.
* **Open.**  The clock item drawn at the bottom left on some boots (FINDER-E2E.md): the window server moves status item windows into place (see "Clicks on the status items" above), so an item seen there is one it never placed; why the placing is missed on some boots is not found.
* **Tried on the GPU VM** (ISO 29, image binaries replaced by nullfs, clicks over VNC): the clock opens and closes the panel; the Wi-Fi item opens its page; the AirPlay button opens the output list and the volume stays; a click in the middle of the Sound slider sets 0.49 with `coreaudiod` started by the lookup; Escape closes the panel, the Wi-Fi page and Notification Center.  Not tried: Now Playing previous / next (MediaRemote is not loaded on pearOS, so the buttons still do nothing there; only the hit test is tested).
* **Seen, not changed.**  The tiles of the main panel are filled very slowly (empty glass 8 to 14 s after the click, complete after 40 s), also with the image's own ControlCenter; clicks sent meanwhile are handled late.

## Remaining items, round 1 (2026-12-15, apps `feature/cc-remaining`, d `feature/bezel-brightness`)

What each item was, what was done, what proof exists, what is still open.  "Real" = checked against Apple's code or behaviour; "tested" = ran on the FreeBSD build VM.

| item | state |
|---|---|
| Brightness keys and their banner | **done, tested** (below) |
| Wi-Fi join | **done, partly tested** (below) |
| Bluetooth device list | **done for FreeBSD, tested with fakes**; macOS path (IOBluetooth) was there before and is untouched |
| Focus modes | already there (`focusRows`: DNDModeConfigurationService on a Mac, usernoted's Focus on pearOS); nothing added |
| Notification list | **built, compiled, not run** (below) |
| AirPlay / Now Playing | **not done**: MediaRemote has no implementation on pearOS (below) |
| Privacy indicators | **not done**: needs the Mac VM for evidence (below) |
| Hosted status items | **not touched**: the open fault is in WindowServer's painter and needs the GPU VM (`ca_scene.c`; see "Hosting the status items" above) |

### Brightness keys (d `darwin/bezelservices`)

* **Apple, read from the binary** (`BezelServices` 26.7, x86_64, `-[... changeBrightnessBy:type:]` at 0x1cb89 and `displayOSD` at 0x1d00d): the same arithmetic as `changeVolumeBy:type:`: the level is rounded to 1/64, then moved to the next mark of a grid of sixteenths (type 0) or 64ths (type 1, Shift-Option).  It reads and writes the brightness through DisplayServices (`DisplayServicesGetBrightness` / `...SetBrightness`, 0 = done), does nothing when the display id is 0, then calls `ShowTransparentGraphic` with graphic 1 (`continuousBrightness`; 2 when a flag of the display is set), priority 0x1f4, chiclets = the level.
* **pearOS:** `keys.h` decodes the two keys (`NX_KEYTYPE_BRIGHTNESS_UP` 2, `..._DOWN` 3; no sound, no mute, Option alone ignored), `apply.c` steps the level with the volume's function and shows graphic 1 with the volume's times (4000 ms press, 1000 ms release) and chiclets.  Backend: the ACPI video sysctl `hw.acpi.video.lcd0.brightness` (a percent), none under darwinator without it (the key then does nothing, as on a Mac without a controllable display), Apple's DisplayServices on a Mac.  `BS_BRIGHTNESS_FILE` (a file holding a percent) stands in for the sysctl in tests.
* **Tested (build VM, darwinator, Apple's `CGEventCreateFromData` decoding WindowServer-format records, `bsreplay`):** 50 -> 56 -> 63 -> 69 -> (down) 63; the release leaves the level; 100 stays 100; 3 goes to 0; 0 stays 0; with no backlight and no file the level is unchanged.  `test/keys_test.c` (CI) has the decisions.
* **Not verified:** the OSD request itself (graphic 1, 4000 / 1000 ms) was not observed on the Mac VM (it was in use by another job); it follows from the decompiled call and from the same code path as the volume.  The banner (`CCBanner.m`) already draws graphic 1 as "Display" with the sun glyphs (VOLUME-HUD.md).  Option + brightness (a settings pane on the Mac) and the brightness animation steps of the 0x1ce46 branch are not done.

### Wi-Fi join (apps `controlcenter-cocoa`)

* **Mac / CoreWLAN present:** the page now lists scan results strongest first under "Known Network" (the SSIDs of `CWConfiguration.networkProfiles`) and "Other Networks"; a click calls `-[CWInterface associateToNetwork:password:error:]` with no password.  A remembered network joins; a secured, unknown one fails and the Wi-Fi settings open (the real page asks for the password in a sheet: not drawn here).
* **FreeBSD (CC runs with `CC_NO_SYSTEM_SERVICES=1`, so no CoreWLAN):** `ccp_wifi_scan_ex` reads the security flag of `ifconfig wlanN list scan` (CAPS has `P`), `ccp_wifi_join` drives `wpa_cli`: a network wpa_supplicant already knows is selected, an open one is added with `key_mgmt NONE`, a secured unknown one returns -2 (the page opens the settings), a given passphrase is checked (8 to 63 characters) and set as `psk`.  The SSID is passed as hex.
* **Tested:** `test/platform_test.c fake` with a fake `wpa_cli` (build VM): known network selected, secured unknown = -2, bad passphrase refused, passphrase and open join issue the right commands (the command log is the proof).  CI runs it on the Mac runner (`make check-platform`).  **Not tested:** a real Wi-Fi card or a real `wpa_supplicant`, and the CoreWLAN path (no Wi-Fi on the VMs).  No password sheet.

### Bluetooth device list

FreeBSD without IOBluetooth: the paired devices are the `device { name "..."; }` blocks of `/etc/bluetooth/hcsecd.conf` (`ccp_bluetooth_devices`), listed under "My Devices".  Connecting and the connected state need `hccontrol` / hcsecd and are not done (a click opens the settings).  Tested with a fake file.

### Notification list (apps `notificationcenter-cocoa`)

The panel of the menu-bar clock now asks `com.apple.usernoted` (NSXPC, `WSUserNotificationRequests allDeliveredWithReply:`, the same service CC already uses for Focus) when it opens and shows up to six cards (app, title, text) under a "Notifications" header with "Clear All"; a click on a card activates it.  The protocol is pearOS's own (`SDK/include/wsbsd/WSUserNotifications.h`), not Apple's: **this does not satisfy the rule of Apple's wire format**.  Apple's list is in `~/Library/Group Containers/group.com.apple.usernoted/db2/db` (SQLite `record` / `app`); reading it, and the real NC protocol, need a look at the real database on the Mac VM first.  Compiled on the build VM and by CI on the real AppKit (workflow `notificationcenter`, green); **never run** on a desktop.

### Not done, and why

* **AirPlay and Now Playing:** CC loads Apple's `MediaRemote` and asks `MRMediaRemoteGetNowPlayingInfo`; Apple's framework talks to `com.apple.mediaremoted.xpc` (CCServices.m lists it).  pearOS has no `mediaremoted` (`reef-src/frameworks/MediaRemote` is an 8-line skeleton).  The wire (protobuf messages over XPC) has to be captured on the Mac VM before a daemon can be written; until then the Now Playing tile stays empty on pearOS and the buttons do nothing.
* **Privacy indicators** (orange / green dot, app name in the Control Center page): what the real one reads (TCC / `ControlCenter` attribution, `kAudioDevicePropertyDeviceIsRunningSomewhere`, CMIO) and where it draws (its own status window or the item) was not observed; guessing would repeat the mistake of a lookalike.  Needs the Mac VM.
* **Hosted status items:** unchanged, see above.

## Remaining items, round 2 (2026-12-15, apps `feature/cc-remaining`)

Round 2 had no Mac VM (10 GB available, below the rule's margin for a safe start), so only the items that need no Apple observation were done.

* **Wi-Fi password panel (done, compiled, not run on a desktop).**  `CCPassword.m`: a panel of our own (NSPanel, NSSecureTextField, Cancel / Join), not NSAlert, because `runModal` gives no answer on pearOS (same finding as Finder's FCConfirmPanel).  On CoreWLAN a failed join of a secured, unknown network opens the panel; a wrong password comes back from `associateToNetwork:password:error:` and the panel returns with the error text.  On FreeBSD `ccp_wifi_join` returning -2 opens it and the answer is passed to `wpa_cli` (wpa_supplicant accepts a configuration without checking the password, so a wrong password is not detected there; a non-WPA length is).  Compiles with `build-bsd.sh` on the build VM (`CCPassword.o`, `CCControls.o`).  Apple's real sheet (look, "Show password") was not observed.
* **Bluetooth connect / disconnect on FreeBSD (done, tested with fakes).**  `ccp_bluetooth_devices_ex` returns the bdaddr of each hcsecd.conf device, `ccp_bluetooth_connected` reads `hccontrol -n <hci node> read_connection_list`, `ccp_bluetooth_connect` runs `create_connection` / `disconnect <handle>`.  The rows show the link state and a click toggles it.  `make check-platform` (build VM) checks the exact flow against a fake `hccontrol`.  Only the ACL link is made; profiles (bthidd for keyboards, audio) are not started, and no real controller was tried.
* **Still open (all need the Mac VM or a real desktop):** Apple's OSD request for the brightness keys; usernoted db2 `record` format and Apple's notification protocol; privacy indicator evidence; `com.apple.mediaremoted.xpc` wire (then `mediaremoted` in d); notification panel and banner on a real pearOS desktop; hosted status item painter (GPU VM, WindowServer stream).


## Remaining items, round 3 (2026-12-15, no Mac VM: 10 GB available, so only static work and CI)

* **Banner CI failure explained and fixed.**  `controlcenter-banner` failed on the arm64 runner with one line: Apple's `OSDUIHelperProtocol` has `v48@0:8q16I24I28I32I36I40B44` for `showImage:...locked:` and the test expected `c44`.  `BOOL` is `c` on x86_64 and `B` on arm64; the selector and the argument sizes are the same, so nothing on the wire changes.  The test now builds the expected string with `@encode(BOOL)` (apps `feature/cc-remaining`).  All the other five methods of the protocol matched on the real OSD.framework, which is the first Apple-side confirmation of the banner protocol.  The run is queued on the hosted runner; not yet seen green.
* **MediaRemote on pearOS: state.**  `reef-src/frameworks/MediaRemote` is a stub of 2 symbols (`MRMediaRemoteGetLocalOrigin`, `MRMediaRemoteSetNowPlayingTintColor`); nothing else of the framework exists, so Now Playing and AirPlay in Control Center do nothing on pearOS.  Fraction implemented: 0 of the client API, 0 of the daemon.
* **Static evidence for the wire (dyld cache of macOS 26.7.2, `ipsw dyld extract ... MediaRemote`, REA/Ghidra; no Apple file stored).**  The client reaches `mediaremoted` over the Mach service `com.apple.mediaremoted.xpc` (also `com.apple.tvremotecore.xpc` for the TV remote core).  `MRXPCConnection` wraps an `xpc_connection_t` (`sendMessage:queue:reply:`, `sendSyncMessage:error:`, `addCustomXPCHandler:forKey:`); every message is an XPC dictionary whose keys are the 126 `MRXPC_*_KEY` names listed below (the names are the key strings in `__cstring`; `MRXPC_MESSAGE_ID_KEY` carries the message type and the `*_DATA_KEY` entries carry encoded objects).  `MRMediaRemoteGetNowPlayingInfo` is `GetNowPlayingInfoForOrigin(0, ...)`; `MRMediaRemoteSendCommand` is `SendCommandToApp(cmd, opts, 0, ...)` and always returns 1.
* **Not known yet (needs the Mac VM or deeper REA work):** the numeric values of the message ids, the encoding of the `*_DATA_KEY` payloads (protobuf or keyed archive), and the order of the registration handshake.  Without them a `mediaremoted` cannot be wire compatible, so none was written (a daemon with a private protocol would break the owner's rule).
* **Next, in order:** (1) run the REA pass on `_MRMediaRemoteGetNowPlayingInfoForOrigin` and `MRXPCConnection sendMessage` callers to read the message ids; (2) on the Mac VM trace `xpc` traffic of `/System/Library/CoreServices/ControlCenter.app` with `dtrace`/`fs_usage` or an `XPC_` interposer for one Now Playing round trip; (3) write `d/mediaremoted` and the real client in `reef-src/frameworks/MediaRemote`.

Message keys found in `MediaRemote` (`MRXPC_*`):

```
MRXPC_AGENT_CALL_ID_KEY
MRXPC_AGENT_ENDPOINT_AVAILABLE_KEY
MRXPC_AGENT_NUMBER_ACTIVE_CALLS_KEY
MRXPC_AIRPLAY_SEC_SETTINGS_DATA_KEY
MRXPC_APPLICATION_ACTIVITY_DATA_KEY
MRXPC_APP_INSTALLED_KEY
MRXPC_APP_IS_PLAYING_KEY
MRXPC_ARTWORK_DATA_KEY
MRXPC_ARTWORK_DIMENSION_HEIGHT_KEY
MRXPC_ARTWORK_DIMENSION_WIDTH_KEY
MRXPC_AUDIO_AMPLITUDE_ARRAY_DATA_KEY
MRXPC_AUDIO_AMPLITUDE_SAMPLES_COUNT_KEY
MRXPC_AUDIO_FORMAT_CONTENT_INFO
MRXPC_AVAILABLE_ORIGINS_DATA_KEY
MRXPC_BOOL_RESULT_KEY
MRXPC_BUNDLE_ID_ARRAY_DATA_KEY
MRXPC_BUNDLE_ID_KEY
MRXPC_CLIENT_ERROR_DATA_KEY
MRXPC_COLOR_DATA_KEY
MRXPC_COMMAND_INFO_ARRAY_DATA_KEY
MRXPC_COMMAND_KEY
MRXPC_COMMAND_OPTIONS_KEY
MRXPC_COMMAND_RESULT_DATA_KEY
MRXPC_COMMAND_SEND_ERROR_KEY
MRXPC_COMMAND_STATUSES_DATA_KEY
MRXPC_CONTENT_API_MASK_KEY
MRXPC_CONTENT_CHILD_ITEMS_COUNT_KEY
MRXPC_CONTENT_CHILD_ITEMS_DATA_KEY
MRXPC_CONTENT_IDENTIFIERS
MRXPC_CONTENT_NOW_PLAYING_IDENTIFIERS_KEY
MRXPC_CONTENT_SUPPORTS_PLAYBACK_PROGRESS_KEY
MRXPC_CONTEXT_MODIFICATION_DATA_KEY
MRXPC_CRITICAL_SECTION_IDENTIFIER_KEY
MRXPC_CRITICAL_SECTION_TRANSITION_KEY
MRXPC_CUSTOM_DATA_KEY
MRXPC_CUSTOM_DATA_NAME_KEY
MRXPC_CUSTOM_XPC_ENDPOINT_KEY
MRXPC_DESTINATION_ENDPOINT_UID_KEY
MRXPC_DIAGNOSTIC_DATA_KEY
MRXPC_DISCOVERY_FEATURES_KEY
MRXPC_DISTANT_ENDPOINT_METADATA_KEY
MRXPC_DSID_KEY
MRXPC_ENDPOINT_UID_KEY
MRXPC_ERROR_CODE_KEY
MRXPC_EXTERNAL_DEVICE_LISTENER_KEY
MRXPC_EXTERNAL_DEVICE_LOGGING_KEY
MRXPC_GAMECONTROLLER_INPUT_MODE_KEY
MRXPC_GROUP_SESSION_EQUIVALENT_MEDIA_ID_KEY
MRXPC_GROUP_SESSION_EVENT_KEY
MRXPC_GROUP_SESSION_IDENTIFIER_KEY
MRXPC_GROUP_SESSION_INVITATION_DATA_KEY
MRXPC_GROUP_SESSION_TOKEN_KEY
MRXPC_GROUP_SESSION_VERSION_KEY
MRXPC_HARDWARE_REMOTE_BEHAVIOR_KEY
MRXPC_HOMEKIT_IDENTIFIER_KEY
MRXPC_INDEXPATH_DATA_KEY
MRXPC_JSON_DATA_BLOCK
MRXPC_LYRICS_EVENT_DATA
MRXPC_MEDIA_CONTROLS_CONFIGURATION_KEY
MRXPC_MEDIA_CONTROLS_STYLE_KEY
MRXPC_MEDIA_CONTROLS_XPC_ENDPOINT_KEY
MRXPC_MESSAGE_CUSTOM_ID_KEY
MRXPC_MESSAGE_ID_KEY
MRXPC_MIGRATE_REQUEST_DATA_KEY
MRXPC_MUSIC_HANDOFF_EVENT_KEY
MRXPC_MUSIC_HANDOFF_SESSION_KEY
MRXPC_NOTIFICATION_DELAY
MRXPC_NOTIFICATION_NAME_KEY
MRXPC_NOTIFICATION_USERINFO_DATA_KEY
MRXPC_NOWPLAYING_APP_ENABLED_KEY
MRXPC_NOWPLAYING_APP_OVERRIDE_ENABLED_KEY
MRXPC_NOWPLAYING_CLIENT_ARRAY_DATA_KEY
MRXPC_NOWPLAYING_CLIENT_DATA_KEY
MRXPC_NOWPLAYING_DISPLAYID_KEY
MRXPC_NOWPLAYING_PLAYBACK_QUEUE_CAPABILITIES_KEY
MRXPC_NOWPLAYING_PLAYBACK_QUEUE_KEY
MRXPC_NOWPLAYING_PLAYBACK_QUEUE_REQUEST_KEY
MRXPC_NOWPLAYING_PLAYER_ARRAY_DATA_KEY
MRXPC_NOWPLAYING_PLAYER_DATA_KEY
MRXPC_NOWPLAYING_PLAYER_PATH_ARRAY_DATA_KEY
MRXPC_NOWPLAYING_PLAYER_PATH_DATA_KEY
MRXPC_NOWPLAYING_STATE_DATA_KEY
MRXPC_ORIGIN_DATA_KEY
MRXPC_OUTPUT_DEVICE_UID_ARRAY_DATA_KEY
MRXPC_PAIRED_EXTERNAL_DEVICE
MRXPC_PAIRED_EXTERNAL_DEVICES_DATA
MRXPC_PICTURE_IN_PICTURE_ENABLED_KEY
MRXPC_PLAYBACKQUEUE_PARTICIPANTS
MRXPC_PLAYBACK_QUEUE_REQUESTS_DATA
MRXPC_PLAYBACK_SESSION
MRXPC_PLAYBACK_STATE_KEY
MRXPC_PROTOBUF_DATA_KEY
MRXPC_RANGE_BEGIN_KEY
MRXPC_RANGE_LENGTH_KEY
MRXPC_REQUEST_DETAILS
MRXPC_RESTRICT_COMMANDS_ARRAY_DATA_KEY
MRXPC_ROUTES_DATA_KEY
MRXPC_ROUTE_CATEGORY_KEY
MRXPC_ROUTE_DESCRIPTION_DATA_KEY
MRXPC_ROUTE_DISCOVERY_MODE_KEY
MRXPC_ROUTE_EXTERNAL_SCREEN_TYPE_KEY
MRXPC_ROUTE_NAME_KEY
MRXPC_ROUTE_OPTIONS_KEY
MRXPC_ROUTE_PASSWORD_KEY
MRXPC_ROUTE_UID_KEY
MRXPC_ROUTE_VOLUME_CONTROL_CAPABILITIES_KEY
MRXPC_ROUTING_CONTEXT_UID_KEY
MRXPC_SOURCE_ENDPOINT_UID_KEY
MRXPC_SOURCE_ID_KEY
MRXPC_TELEVISION_ENDPOINT_AVAILABLE_KEY
MRXPC_TIMESTAMP
MRXPC_TRANSACTION_DATA
MRXPC_TRANSACTION_DATA_REQUESTED_SIZE
MRXPC_TRANSACTION_ENDED
MRXPC_TRANSACTION_NAME
MRXPC_USER_IDENTITY_KEY
MRXPC_VIDEO_THUMBNAILS_ARRAY_DATA_KEY
MRXPC_VIDEO_THUMBNAILS_REQ_DATA_KEY
MRXPC_VOICE_DATA_PROTOBUF_DATA_KEY
MRXPC_VOICE_INPUT_DESCRIPTOR_DATA_KEY
MRXPC_VOICE_INPUT_DEVICES_DATA_KEY
MRXPC_VOICE_INPUT_DEVICE_ID_KEY
MRXPC_VOICE_RECORDING_ENDPOINT_AVAILABLE_KEY
MRXPC_VOICE_RECORDING_STATE
MRXPC_VOLUME_OPTIONS_KEY
MRXPC_VOLUME_VALUE_KEY
```

## Remaining items, round 4 (2026-12-15, no Mac VM: GPU VM and others running, 10 GB available)

* **MediaRemote message ids read from code** (new file `MEDIAREMOTE-WIRE.md`): 133 rows.  A request is an XPC dictionary created by `MRCreateXPCMessage(uint64 id)`; the id sits under `MRXPC_MESSAGE_ID_KEY` and is `(category << 56) | index` (SendCommand = 0x0400000000000001, Ping = 0x010000000000000c, GetNowPlayingClient = 0x0200000000000021, RequestNowPlayingPlaybackQueue = 0x0200000000000007, ...).  Payloads: objects as protobuf `NSData`, plain dictionaries as binary plist (format 200), the command number as a number under `MRXPC_COMMAND_KEY`.  Why the first rounds missed it: the cache image has unnamed stubs, so Ghidra cuts every function at its first stub call; raw `objdump` over `__text` does not.
* **Implemented fraction of MediaRemote on pearOS: still 0 %.**  Known now: the transport, the id space, two payload encodings.  Missing for a daemon: protobuf field numbers, argument keys per id, handshake.  No `mediaremoted` written (no guessing on the wire).
* **Next:** read protobuf `writeTo:` code for the player path, content item and playback queue; then one Mac VM trace of ControlCenter's Now Playing round trip to confirm; then `d/mediaremoted`.


## Remaining items, round 5 (2026-12-16, Mac VM available: 14 GB free, reims `mac` with `snapshot=on` overlays under the lock, 6 GB)

* **Now Playing / AirPlay path: `mediaremoted` written and run in place of Apple's.**  The wire was observed (not guessed) with an XPC interposer on a player and a reader: `MEDIAREMOTE-OBSERVED.md` (ids, payloads, notification names and order, the entitlement gate that makes `MRMediaRemoteGetNowPlayingInfo` return nil).  `d` `feature/mediaremoted`, `darwin/mediaremoted`: 500 lines of C, no Apple header.  On the Mac VM Apple's job was booted out and ours started under `com.apple.mediaremoted.xpc`: Apple's **unchanged** `MediaRemote.framework` published, read, and sent a command through it; the reader's traces are identical to Apple's and the player's 11 notifications are the same names in the same order (`mediaremote-traces/`).  A protocol test (`test/mrd_test.c`) is in CI (macOS runner, launchd agent) and passes against ours (21 checks); against Apple's daemon the same test passes except the queue relay (Apple answers an empty queue to a synthetic request) which is listed in the README.  **Fraction:** 10 of the 133 ids (the ones a player and a Now Playing reader use) are served; no entitlement checks; AirPlay endpoints/routes (the `Cayenne`, `RemoteDisplay`, `TVRemoteCore` ids) are not.  The Mac-side MediaRemote client is Apple's (development cache); the pearOS-owned client (`reef-src/frameworks/MediaRemote`) is still a stub.
* **Notification list: Apple's protocol and store read.**  `USERNOTED-OBSERVED.md`: the NSXPC service `com.apple.usernotifications.listener` with its five selectors and type encodings, the `db2` SQLite schema (`app`, `record`, `delivered`, ...) and the `record.data` plist.  Nothing of `d/bsd/usernoted` or the panel was changed yet (still the wsbsd protocol, rule 8a open); the plan is in that file.
* **Privacy indicator: where it is drawn (static).**  In Apple's ControlCenter: `SensorIndicatorCoordinator`, `SensorIndicatorsController`, `SensorIndicatorsView` (compact / expanded / popover), `MenuExtraPrivacyIndicatorView`; attributions (`SensorActivityAttributions`, `camerasInUseMatchingAttribution:`, `microphoneRecordingAttributions`, `screenCaptureAttributions`) come from CoreMediaIO / CoreMedia (cameras, microphone) and TCC (`kTCCServiceScreenCapture`); the entitlement `com.apple.private.skylight.privacy-indicator` means the dot itself is a SkyLight system window.  Not implemented; the feed (who tells ControlCenter that a camera is in use) was not traced.
* **Brightness banner request:** not observed.  A spy listener was put on `com.apple.OSDUIHelper` (Apple's agent booted out; it logs every XPC dictionary) and brightness / volume keys were posted as `NSEventTypeSystemDefined` through `CGEventPost` and as HID keyboard events (consumer page 0x0C, usages 0x6F, 0x70, 0xE9) through `IOHIDEventSystemClientDispatchEvent`, as user and as root over ssh: BezelServices did not call the helper (no HID path from a headless ssh session into the session's event system).  Needs a real key from the VM's display (QEMU monitor `sendkey`) in a later round.
* **Not done:** Wi-Fi/Bluetooth on a desktop, hosted status items (WindowServer stream), the pearOS-owned MediaRemote client.

## Round 6 (controlcenter): observations on the Mac VM

Reims Mac VM, snapshot=on overlay, under flock /tmp/macvm.lock; powered off and lock released afterwards.

### Brightness / volume OSD (still not observed)
- Spy listener on com.apple.OSDUIHelper (gui/501, Apple's job booted out) works: a kickstart shows "== listening".
- QEMU monitor `sendkey` reaches the guest (meta_l-spc opened Spotlight), but `f14`, `f15`, `f1`, `f2`, `volumeup`, `volumedown` never produced an OSDUIHelper request and BezelServices never started.
- Reason (hypothesis): macOS only maps brightness/volume usages for Apple keyboards, and the QEMU usb-kbd is generic. Next try: a QEMU `usb-host`/custom HID consumer-control device (usage page 0x0C, 0xE9/0xEA/0x6F/0x70) or an Apple vendor/product id on the emulated keyboard.

### Privacy indicator feed (screen recording, observed)
`screencapture -V 4` on the VM, `log stream` filtered on ControlCenter, replayd, tccd:
- Apple's ControlCenter (pid 409, com.apple.controlcenter) does not log any sensor line. Its only ReplayKit/ScreenCaptureKit lines are `-[RPDaemonProxy purgePickersForApplicationBundleID:]` and `-[SCControlCenterManager updatePickersWithType:config:bundleID:]`.
- replayd decides the indicator: `+[SCScreenCaptureSession windowRecordingIndicatorWithClientOutputType:fullDisplayShare:]` and `shouldDisableWindowSharingIndicatorWithClientOutputType:`.
- The TCC check is kTCCServiceScreenCapture, requestor com.apple.replayd, accessor com.apple.screencapture.
- Conclusion: for screen capture, ControlCenter talks to replayd (RPDaemonProxy / SCControlCenterManager). Camera and microphone feeds (CoreMediaIO, CoreAudio attributions via tccd) are not observed: the VM has no camera or mic.
- Not implemented: a pearOS privacy indicator. The pearOS ControlCenter (com.pearos.controlcenter) runs as a hosted process under Apple's ControlCenter status-item scenes on this VM (FrontBoard scene `...-Aux[1]-NSStatusItemView`).

### CI
d `mediaremoted`: cross-build job green; the macOS protocol job (macos-15) stayed queued (no runner capacity). Protocol test remains verified on the Mac VM only.

## Round 7 (controlcenter)

* **mediaremoted CI:** d run 49788770952 (macos-15 protocol job) finished green (5m13s), as did the Linux cross-build.  The protocol test now passes on the Mac VM and on a runner.
* **Notification list, store step done:** `d/bsd/usernoted` keeps the delivered list in Apple's store, `<dir>/db2/db` (SQLite: `dbinfo`, `app`, `record`, `requests`, `delivered`, `displayed`, `categories`, trigger `app_deleted`; `record.data` binary plist `styl/app/uuid/date/srce/orig/req{iden,titl,subt,body,dest}`; `delivered.list` = 16-byte uuids), module `WSUNStore`.  Default directory is now `~/Library/Group Containers/group.com.apple.usernoted`; `db.plist` (authorisations, Focus, app name/path, which Apple's schema has no place for) stays beside it.  Tests: `bsd/usernoted/test/store_test.m` (schema, plist keys, uuid list, replace, persistence, removal) passes on the FreeBSD VM (GNUstep); the real daemon + `wsnotify` wrote app/record/delivered rows (record.data 206 bytes, list = the record's uuid).  Not yet checked: that Apple's own usernoted accepts our file (needs the Mac VM: copy our db2 over the snapshot's and call `getDeliveredNotifications`), and the `build` field of dbinfo is not written.
* **Still the wsbsd protocol:** the client side (panel to usernoted, `com.apple.usernoted` service) is unchanged; the five `com.apple.usernotifications.listener` selectors are not served yet (rule 8a open).  Fraction: store format about 70 percent (requests/displayed/categories lists not written), listener 0.
* **Not done this round:** brightness OSD keys, privacy indicator server, MediaRemote client, hosted status item, Wi-Fi/Bluetooth on a real desktop.

## Round 8 (controlcenter)

* **Notification list reads Apple's store directly.**  `apps/notificationcenter-cocoa/NCStore.m` reads `db2/db` (read-only SQLite, Apple's schema) and the panel uses it instead of the wsbsd `allDeliveredWithReply:` call; so the same panel binary shows a Mac's own list and pearOS's.  `tests/store-test.sh` on the FreeBSD build VM: 6 of 6 pass (empty, order, uid, fields, missing subtitle, removal).  `build-bsd.sh` cross-builds NotificationCenter with the new file (`_NCStoredDelivered` present, `_sqlite3_open_v2` bound through a text stub).  appName is the last bundle-id part (Apple's display name is not in the store).
* **Still open (rule 8a):** Clear All / click still use the wsbsd protocol; the five `com.apple.usernotifications.listener` selectors are not served; Apple's usernoted accepting our db2 is not checked.  Not run on a desktop.  No Mac VM used this round.
* **Not done:** privacy indicator server, brightness OSD observation, hosted status items, mediaremoted AirPlay ids (10 of 133 served).

## Round 9 (controlcenter)

* **The five `com.apple.usernotifications.listener` selectors are served** by the new `d/darwin/usernotificationsd` (branch `feature/mediaremoted`): NSXPC, Objective-C with no SDK, Apple's selectors and type encodings, `UNNotificationRequest`/`UNNotificationContent`/`UNNotification` with Apple's names and every coder key read from the archives in `mediaremote-traces/apple-usernotifications-listener.log` (bool, integer, float and object keys as observed; a nil object is encoded as nil).  The delivered list is written with `WSUNStore` (Apple's db2 store), so the Notification Center panel (round 8) reads what the daemon wrote.  After `addNotificationRequest` the daemon replies first, then calls `willPresentNotification:forBundleIdentifier:withCompletionHandler:` on the observing client (order as observed), then stores the record.
* **Proof, same program against Apple's and ours:** CI job `protocol` (macos-15) runs a client built on Apple's `UserNotifications.framework` (`test/un_client.m`, embedded Info.plist) twice, once against the runner's own usernoted (reference) and once against our daemon (an interposer redirects the Mach name, `test/rd.c`).  Ours: authorisation granted, add accepted, `willPresent` callback arrives in Apple's client, `getDeliveredNotifications` returns the notification with title, subtitle, body, identifier and date, `removeAllDeliveredNotifications` empties it, and `sqlite3` + `plistlib` read the same record in Apple's schema.  Apple's usernoted on the runner refuses the same client (`UNErrorDomain 1`, an unknown bundle id is not allowed), so the diff against it is shown but only the expected-output diff gates.  Result of the last green run: see d `feature/mediaremoted`.
* **Not done:** triggers (delivered at once; trigger classes not observed), `sound`/`icon`/`attachments`/`communicationContext`/`attributedBody`/`filterCriteria` not decoded, caller identity is the argument (Apple uses the audit token), the other client callbacks, pending/categories/badges, the banner path; thread, category and userInfo are kept in `extras.plist` next to the store (what Apple stores for them is unobserved).  The daemon is not yet what the image starts: `bsd/usernoted` (wsbsd protocol, banner and Dock badge path) still runs, and the panel's Clear All and click still use it, so rule 8a stays open until the panel moves to the daemon.  The SDK-less x86_64 build is only cross-built and checked for symbols on Linux; the functional test runs the SDK build on arm64.  Fraction: 5 of 5 observed selectors, 3 of the 4 argument classes needed (triggers missing), usernoted as a whole about 20 percent.
* **Mac VM:** not used this round (lock held by another stream; the macOS runner replaced it).
* **Next:** run the x86_64 SDK-less build on the Mac VM against Apple's client; move the panel's Clear All and click to Apple's removal/response calls and retire the wsbsd path; observe a request with a trigger and the other client callbacks with `xi.c` on the runner or the VM.

## Round 10 (controlcenter)

* **Panel moved to Apple's protocol** (apps `feature/cc-remaining`, f4f007a): `NCPanel.m` no longer speaks the wsbsd `com.apple.usernoted` protocol (`dismissNotification`, `clearAllNotifications`, `activateNotification`). Clear All sends `removeAllDeliveredNotificationsForBundleIdentifier:completionHandler:` to `com.apple.usernotifications.listener` for each bundle in the list (Apple's selector, observed in round 9). Apple has no selector for a click; the panel opens the application by bundle id (`NSWorkspace openApplicationAtURL:`). Single-item dismiss has no observed Apple selector and is not offered. Not yet compiled in CI at the time of writing (runner queue); the list itself is unchanged (NCStore).
* **Image wiring (branches, not merged):** `d/darwin/build.sh` builds `usernotificationsd` with the other Mach launchd jobs; `iso/build.sh` installs it to `/usr/libexec/pearos/usernotificationsd` with its job plist (on demand, `RunAtLoad` false). The old `bsd/usernoted` rc.d service is still started (not removed: other callers such as `wsnotify` still use it), so rule 8a stays open until wsnotify moves.
* **Still unverified:** the `usernotificationsd` macos-15 protocol job (run 49883505079, queued more than 40 minutes) and the apps `notificationcenter` job (run 49874373809, queued). Clean diff and store checks are not yet shown.
* **Not done this round:** privacy indicator, more MediaRemote ids, AirPlay route list, ISO desktop run, hosted status items (GPU VM stream).
