# System Settings, ExtensionKit and SwiftUI of our own

Goal (owner, 2026-12-15): our own SwiftUI, our own ExtensionKit and ExtensionFoundation, and our own System Settings built on them, compatible enough to replace Apple's application on a Mac and do the same things.  The proof is two-way: our application loads Apple's panes, and Apple's application loads our panes.

Marks used below: **read** = read from a binary or a file of macOS 26.7.2; **inferred** = concluded from names and layout, not traced; **unknown** = not looked at or not available.

Sources: the x86_64h dyld shared cache of macOS 26.7.2 (`ipsw class-dump`, `ipsw swift-dump`, Ghidra), and `Info.plist` of System Settings.app from the test cache disk.  **Not available on the Linux machine: the executable of System Settings and the pane `.appex` bundles** (they are not in the dyld cache).  The owner's Mac VM was not used; a GitHub macOS runner (26.7.3) was, through the CI job of milestone 1 (**read (runner)** below).

## 1. How it works on macOS 26

### The pieces

| piece | what it is | evidence |
|---|---|---|
| `System Settings.app` (`com.apple.systempreferences` 15.0) | the host.  Principal class `PreferencesApp`, main nib `MainMenu`, URL scheme `x-apple.systempreferences`, opens `.prefPane` and `.sysprefex`.  Contains `GeneralSettings.appex`, `systemsettingsagent`, `InstallHelper.xpc` | read: Info.plist; executable paths in the cache |
| panes | `.appex` bundles, extension point `com.apple.Settings.extension.ui`, mostly in `/System/Library/ExtensionKit/Extensions` (242 extensions of all kinds there, 62 of them named `*Intents*`, `*Widget*` or `*Thumbnail*`) | read: extension point string in `Settings.framework`; the cache's executable list |
| `Settings.framework` (private) | the SwiftUI side of **both** the pane and the host: `SettingsViewScene`, `SettingsServiceScene`, `SettingsExtensionHostViewController`, `SidebarItem`, the XPC protocols | read |
| `SettingsHost`, `SettingsHostUI` | search indexing and list models for the host | read |
| `ExtensionFoundation` | discovery (`_EXQuery`, `EXEnumerator`), launch (`_EXExtensionProcess`), XPC service `extensionkitservice` | read |
| `ExtensionKit` | the host view controller and the extension's view side | read |
| `PlugInKit`, `/usr/libexec/pkd`, `/usr/bin/pluginkit` | the older plug-in machinery; ExtensionFoundation still imports `PKHost`, `PKService`, `PKLaunchRequest`, `EXPKService` | read; whether Settings panes go through `pkd` at all is **unknown** |
| `lsd` (Launch Services) | the database of extensions and extension points: discovery is `LSApplicationExtensionRecord` / `LSExtensionPointRecord` | read: imports of ExtensionFoundation |
| RunningBoard + launchd | start the extension process: `RBSLaunchRequest`, `RBSLaunchdJobDescriptor`, `RBSAssertion` | read: imports of ExtensionFoundation |
| `ViewBridge` | shows the pane's view inside the host's window | read: class hierarchy, below |
| `PreferencePanes.framework` | legacy `.prefPane`: XPC services `legacyLoader-x86_64` and `cacheAssistant`; host object `NSProxyLegacyPreferencePane`, protocols `PreferencePaneProtocol` / `PreferencePaneHostProtocol` | read |

### What a pane declares

`EXAppExtensionAttributes.EXExtensionPointIdentifier` = `com.apple.Settings.extension.ui`, and a dictionary `EXAppExtensionAttributes.SettingsExtensionAttributes`.  Keys in `Settings.SettingsExtension.SettingsAttributes` (read): `providesAvailabilityCheck`, `providesSidebarItems`, `hasPersonalities`, `searchTermsFileName`, `managesSearchTerms`, `presentsInSidebar`, `allowsXAppleSystemPreferencesURLScheme`, `urlSchemes`, `iCloudSyncStoreIdentifier`, `cloudSyncConfiguration`.  Real panes also use (read (runner)) `legacyBundleIdentifier`, `legacyPrefPaneBundleName`, `searchTermsFileName`, `IconName`, `CloudSyncConfiguration`, `representations`, `isEmbedded`, `hosted_bundles` (General), `url_alias`, `alt_name`.

52 panes were found on the runner.  `pluginkit -m -p com.apple.Settings.extension.ui` printed nothing there; why is **unknown** (so our list is not yet compared with the system's own answer).

### The sidebar

`System Settings.app/Contents/Resources/Sidebar.plist` (read (runner)): an array of sections; `content` lists pane identifiers (one entry, `com.apple.Passwords`, is an application); the last section is `catch_all` with `title` `SECTION_OTHERS`.  Panes not listed include those General names in `hosted_bundles` (an array of identifiers: About, Software Update, Storage, AirDrop & Continuity, Login Items, AppleCare ...).  Our sidebar built on the runner has the application's groups, with these differences from what a user sees (all **unresolved**): Battery is named `PowerPreferences` and Headphones `HeadphoneSettingsExtension` (probably `representations` / `hasPersonalities`), the catch-all group holds Class Progress, Home and Background Security Improvements (availability checks are not run), and `searchTermsFileName` is not read.  A second file, `Sidebar124.plist`, has `ordered_content` / `sortable_content`; which one is used when is **unknown**.  The test cache disk does not have these files: `macdeps` must fetch them.

### From a click to a pane on screen

1. **Discovery.**  The host runs an `_EXQuery` for the extension point.  Answered in process from the Launch Services database (feature flag `ExtensionKit/prefer_inprocess_discovery`) or by `extensionkitservice`: `beginExtensionsQuery:listenerEndpoint:reply:`, `extensionsWith:reply:`.  Result: `_EXExtensionIdentity` objects (bundle identifier, url, attributes, entitlements, SDK dictionary).
2. **Launch.**  `_EXLaunchConfiguration` builds an `RBSLaunchRequest` / launch context; RunningBoard has launchd start the job.  Protocol `_EXLaunchServiceProtocol`: `prepareWithLaunchConfiguration:reply:`.
3. **Extension side.**  `EXExtensionMain` / `NSExtensionMain` → `EXPKService` → `xpc_main`; `_EXViewServiceApplication bootstrapViewBridgeWithDelegate:error:`.
4. **Scene.**  Host: `_EXHostViewController` with `_EXHostViewControllerConfiguration` (extension identity, scene identifier, initialization parameters) → `_EXHostSessionDriver` → `_EXHostViewControllerSession`.  XPC: `_EXSceneSessionExtensionXPCProtocol connectSceneSessionWithRequest:reply:`.  Settings sends `Settings.InitializationParameters` (`itemIdentifier`, `anchor`, `navigationPath`, `contentWidth`, `role`).
5. **Remote view.**  Host `_EXRemoteViewController : NSRemoteViewController`; extension `_EXExtensionRootViewController : NSServiceViewController`.  The pixels and the events are ViewBridge's.
6. **Settings protocol** (NSXPCConnection beside the view).  The host's `SettingsExtensionProxy` is an `NSXPCListenerDelegate` with a private listener; it gives the pane the endpoint (**inferred** from the field names and `handshakeWithEndPoint:`).

| direction | protocol | messages (read) |
|---|---|---|
| host → pane | `SettingsProtocol`, `SettingsPrivateProtocol`, `SettingsUndoProtocol` | `handshakeWithEndPoint:`, `willSelect` / `willSelect:`, `didUnselect`, `willSelectWithNavigationPath:`, `willSelectWithSidebarItemWithUUID:`, `willSelectWithRevealElementKey:`, `revealElementForKey:`, `setNavigationWithPath:`, `popNavigationStack`, `openDocumentWithUrl:`, `handleOpenParameterWithAeDesc:`, `setCloudSyncEnabled:`, `isCloudSyncEnabled:`, `setSettingsHost:`, `undoLast` |
| pane → host | `SettingsHostProtocol`, `SettingsPrivateHostProtocol`, `SettingsUndoHostProtocol` | `switchTo:arguments:`, `displayScene:fromExtension:title:completion:`, `signalWithMilestone:`, `updateAccessoryViewForExtensionIdentifier:sceneName:with:`, `updateTitlebarWithConfig:`, `navigationStackDidChange:`, `navigationTitleDidChange:`, `navigationSubtitleDidChange:`, `didBeginHosting`, `didEndHosting:`, `registerUndoActionWithLabel:uuid:urlString:`, `removeAllUndoActions` |
| service scene (no UI) | `SettingsServiceProtocol` / `SettingsHostServiceProvider` | `openURL:`, `isAvailable:`, `getSidebarItems:`, `getSidebarSections:`, `filterSearchAnchorsForSidebarItem:suggestedAnchors:reply:` / `updateSidebarWithItems:`, `updateAvailabilityWithAvailable:`, `openTransactionWithReason:description:`, `closeTransaction` |

Consequence for compatibility: the objects on this wire are secure-coded Swift classes with mangled runtime names (`_TtC8Settings24InitializationParameters`, `_TtC8Settings11SidebarItem`, `_TtC8Settings22SettingsNavigationPath`, ...).  Our framework must be a Swift module called `Settings` with those class names and coding keys, and the Objective-C selectors and type encodings above.  The coding keys are **unknown** (decompile `initWithCoder:` before writing them).

### Daemons of the panes

A pane is a user interface over the daemons and preference files of its subject.  Seen in the cache: `systemsettingsagent`, `CloudSettingsSyncAgent`, `com.apple.cloudsettings.{appearance,international,keyboard,sound,gamecontroller}.xpc`.  A pane-by-pane map is **unknown**: it needs the pane executables (`otool -L`, entitlements, mach look-up names).  pearOS has parts of the back ends already (cfprefsd, configd / SystemConfiguration, coreaudiod, CoreWLAN, IOBluetooth, IOPS, usernoted); how complete each one is for its pane was not checked.

## 2. Where we stand

### SwiftUI

* `reef-src/macho/System/Library/Frameworks/SwiftUI.framework`: 1,372 files, 46,935 lines, BSD-3.  **It is a skeleton, not an implementation**: 888 files call `_skeleton()` (3,945 matching lines), which is `fatalError("... is not implemented yet")`.  `App.main()` is one of them, so a SwiftUI application built on this source stops at launch.  `NSHostingView.swift` has 38 such lines in 70.  It gives the public types and ABI shapes, which is valuable, but the view graph, layout and drawing have to be written.
* The **published** Reef binary (`reef-src/upstream/cutefish-reef`, 7.2 MB, no source, x86_64) is the part that works, on Reef's own AppKit with a Linux host.  `reef-src/frameworks/SwiftUI` (about 430 lines) only adds symbols to it.
* Building the source: `build.sh` runs `swiftc` on the Mac VM with the macOS 15 SDK.  Without Apple's SDK it needs a Swift toolchain (FreeBSD ports have `swift6` 6.4.0, not installed; not tried), and our own modules for `Foundation`, `AppKit`, `Combine`, `CoreText`, `CoreGraphics`, `Observation`, `Metal`, `os`, `Symbols`, `CoreTransferable`, `UniformTypeIdentifiers`, `DeveloperToolsSupport`.  **Not built here.**  A macOS CI runner can build it with Apple's SDK (not set up).
* Candidate not yet evaluated: [OpenSwiftUI](https://github.com/OpenSwiftUIProject/OpenSwiftUI) (MIT, active), with OpenAttributeGraph and OpenRenderBox (MIT).  Its own README says AppKit integration is partial, the cross-platform AttributeGraph is incomplete and Linux has no UI back end.  Before writing a view graph, compare it with what a Settings window needs.
* Apple's SwiftUI from the user's Mac runs on pearOS today (SWIFTUI.md): windows, text, buttons, toggles.  Scroll views and text fields have open problems, and a settings window needs both.

### ExtensionKit / ExtensionFoundation

* Ours: Launch Services records for extension points and plug-ins (`LaunchServices/lsd/apps.m`), a `pkd` answer with an empty list (`d/darwin/lsd-stub`), generated PlugInKit stubs (`SDK/src/PlugInKit`), `runningboardd` and `launchd` (`d/darwin`), Apple's `ViewBridgeAuxiliary` as a job.  New with this work: the pane registry (milestone 1).
* Open source: none found (GitHub repository and code search: only SDK bindings and empty shims).  This is ours to write.
* ViewBridge remote views are not working on pearOS yet (QUICKLOOK.md, "the view service").  Pane hosting depends on it.

## 3. Plan

Two rules.  The application is written against the public API shape, so it can run first on Apple's SwiftUI (from the cache) and move to ours later.  The host and Settings wire formats are Apple's from the start.

Sizes are estimates of focused agent time, with wide error bars; anything touching ViewBridge or a SwiftUI engine can be several times larger.

| | what you see | work | size |
|---|---|---|---|
| **M1** (this branch) | `settingspanes list` prints the panes; `resolve` turns a `x-apple.systempreferences:` URL into a pane.  Checked on a real macOS in CI | registry over the extension directories | done |
| **M2** | our System Settings window: sidebar with the installed panes, names and icons, search, URL opening; panes show a placeholder | application (ObjC/AppKit first, or SwiftUI on Apple's from the cache); `macdeps` fetches the pane bundles and `Sidebar.plist` | **window and sidebar done on macOS and compiled for pearOS (round 1); icons, pearOS run, `macdeps` still open: section "Milestone 2"** |
| **M3** | our host starts **our** test extension and gets an answer over XPC (process visible, log) | `ExtensionFoundation`: identity, query through Launch Services records, launch through runningboardd/launchd, XPC connection | 2 to 4 weeks |
| **M4** | **Apple's Appearance pane inside our window** | `ExtensionKit` host side, ViewBridge remote views working on pearOS, the `Settings` host protocol and classes | 4 to 8 weeks, high risk |
| **M5** | our pane inside **Apple's** System Settings on the Mac VM (second half of the proof) | our pane extension with the `Settings` classes; signing and entitlements | 2 to 4 weeks, high risk |
| **M6** | our application replaces Apple's on the Mac VM and does the same things | parity pane by pane, `systemsettingsagent`, search, legacy `.prefPane` | months |
| **S** (parallel) | a settings-like window drawn by **our** SwiftUI | decide reef skeleton vs OpenSwiftUI; view graph, then `VStack`/`HStack`, `Text`, `Toggle`, `Button`, grouped `Form`, `List`, `NavigationSplitView`, `Picker`, `Slider` | first window: 1 to 2 months; enough for M2's UI: 4 to 8 months |

### Risks and open questions

* **Apple's application may refuse our pane.**  ExtensionFoundation checks entitlements and code requirements (`com.apple.private.extensionkit.*`, flag `host_requires_entitlements`); whether a non-Apple extension may join `com.apple.Settings.extension.ui` is **unknown**.  The Mac VM has AMFI relaxed, which may hide what a normal Mac does.  Test this early, before M4, with a minimal pane.
* M5 needs ExtensionKit metadata that Apple's tools generate; how a pane is linked (`Settings.framework` is private) must be tried on a Mac.
* "Our own ExtensionKit on a Mac" means our application links our framework; Apple's panes link Apple's.  Both sides only have to agree on the wire.
* To read on a Mac when the VM is free: the entitlements of a few panes, `Sidebar124.plist` against what the application shows, `nm`/classes of its executable, a trace of the XPC traffic while one pane opens, the coding keys.

## Milestone 1: the pane registry

`LaunchServices/settings/` (`SPRegistry.h/.m`, tool `settingspanes`), tests `test/settings/check.sh` (made-up bundles, no Apple file), CI job `settings-panes` (macOS).  It reads `/System/Library/ExtensionKit/Extensions` and the `Contents/Extensions` and `Contents/PlugIns` of the applications.  `settingspanes sidebar` follows `Sidebar.plist`; leaving hosted panes out of the catch-all section is **inferred**.  It scans directories, like ExtensionFoundation's `EXEnumerator`; on the way to M3 the source becomes the Launch Services database, which `lsd` already fills (there is no reader of it in our code yet).  It builds on FreeBSD (`build-bsd.sh` flags) as a Mach-O; **it was not run on pearOS** (no pane bundles are fetched there yet).

```sh
make -f Makefile.lsd check-settings      # macOS
build/settingspanes sidebar
build/settingspanes resolve 'x-apple.systempreferences:com.apple.Displays-Settings.extension'
```

## Milestone 2: our application (apps/settings-cocoa, branch feature/settings-app)

One Objective-C source on the real AppKit, in the layer of the other Cocoa applications (`apps/finder-cocoa` is the model).  `main.m` (about 280 lines) builds an `NSWindow` with an `NSSplitView`: left an `NSVisualEffectView` (sidebar material) with an `NSSearchField` and a source-list `NSTableView` (one row per pane, a gap between sections, the gap rows are not selectable); right the title and what the registry knows about the pane.  The window title is the name of the selected pane, as in the real application.  `x-apple.systempreferences:` URLs select a pane (command line and `application:openURLs:`; `Info.plist` declares the scheme and the bundle identifier `com.apple.systempreferences`, version 15.0 as in the real `Info.plist`).  The model is the registry of milestone 1 (`LaunchServices/settings`, `SPRegistry`), not a second copy.  Without `Sidebar.plist` (an Apple file) every pane is listed once, by name.

Modes for tests: `--dump` prints the sidebar like `settingspanes sidebar`; `--dump URL` prints identifier and anchor like `settingspanes resolve`; `-r ROOT` reads a made-up tree; `SETTINGS_SHOT=file.png` writes a picture of the window (`screencapture -l`, the window server's composition) and quits.

**Evidence.**
* `test/check.sh` (made-up bundles, no Apple file): 6 checks, app against `settingspanes`.  Passed on macOS 26.7.3 (CI job `settings-cocoa`, apps repository) **and on the pearOS build VM** (Mach-O built by `build-bsd.sh`, run under darwinator: the same six `ok`).
* Real macOS 26.7.3 runner: the application's sidebar equals `settingspanes sidebar` (`diff`, CI) and shows 39 rows (of the 52 panes found, the others are hosted by General or not listed) in the sections of the real `Sidebar.plist`; it opens `x-apple.systempreferences:com.apple.Displays-Settings.extension` on "Displays" with the pane scrolled into view.  Picture: artifact `settings-window` of the CI run.
* Our `Info.plist` has the same bundle identifier and version as Apple's (CI prints Apple's next to it).

**What is real and what is not (fraction of the real application, honest count; updated in round 2).**  Real: list of panes, sections and order (both `Sidebar.plist` and the `Sidebar124.plist` layout are read), names, pane icons, URL opening, search by name **and by the panes' own search terms**, title, the Passwords row (an application row that opens the application on a click), the Battery / Energy name from the pane's `representations`, hidden panes (Class Progress). **Not there**: the profile header of the real sidebar (Apple Account is listed as a pane), back and forward, `hosted_bundles` panes inside General, the pane contents (milestone 4), the toolbar, the exact sizes and colours.  **Still wrong against the real application (all measured on the runner, 26.7.3)**: Headphones is named `HeadphoneSettingsExtension` (its `CFBundleDisplayName` is literally that in every language; the real name comes from somewhere I have not found), Home (`HomePrivacySettingsExtension`) and Background Security Improvements (`SecurityImprovementsExtension`) land in the catch-all although they declare no availability check; which of `Sidebar.plist` / `Sidebar124.plist` the real application uses on 26.7 is **unknown** (needs the Mac VM and the application's executable).  Roughly: the frame of the application, about a tenth to an eighth of what System Settings does; none of the panes.

**Round 2 facts read on the runner (real macOS 26.7.3, probe workflow on the apps branch `wf/settings-probe`).**
* `representations` is an array of `{predicate, sidebar-name, sidebar-iconUTTypeIdentifier, sidebar-uuid, hidden, values_from_preferences:[{domain,key}]}`; the first whose `NSPredicate` holds on `{powersource.battery, <preference keys>}` decides.  `PowerPreferences`: `powersource.battery != YES` gives `ENERGY_SAVER_PREF_TITLE` (key of its `Localizable.loctable`, "Energy"), `== YES` gives `BATTERY_PREF_TITLE` ("Battery").  `ClassKitSettings`: hidden while the preference `showClassKitPrefsPane` of domain `com.apple.ClassKit-Settings.extension` is not YES.  Our `SPRegistry` evaluates this (`SPHasBattery`, `CFPreferences`); on the runner the sidebar now says "Energy" and has no Class Progress.
* `searchTermsFileName` names `<name>.searchTerms` in the pane's `Resources/<lproj>/` (for example `PowerPreferences.searchTerms`, `DisplaysSearchGroups.searchTerms`): a property list `{key: {localizableStrings: [{title, index (comma list of words), portableOnly | desktopOnly}]}}`.  The search field of ours matches the title and the index words (portable-only entries only when `SPHasBattery`).
* `Sidebar124.plist` has `ordered_content` and `sortable_content` per section (the user can reorder the second), a different grouping from `Sidebar.plist` (Battery after Network, ClassKit/Classroom together, Lock Screen / Privacy / Touch ID / Users together, Passwords row after Wallet).  `com.apple.Passwords` is the application's bundle identifier.
* Checks: `test/check.sh` is now 12 checks (6 added: representation name, hidden pane, Sidebar124 layout, application row, term search for desktop-only and portable-only entries, and the app against `settingspanes search` / `sidebar`); all pass on macOS 26.7.3 (apps run 49518950762, green, with the real-runner `diff` of app and tool).  Not yet run on the pearOS build in this round.

**pearOS.**  Compiled and linked for pearOS (`build-bsd.sh`, the Finder's compat headers plus `compat/SSAppKit.h` for the extra API; the Finder's recipe), the headless modes run there.  The window itself was **not** shown on pearOS in this round (the lab stack runs on machines that were not mine to touch).  Needed next: `sh build-bsd.sh` output into the lab VM, `macdeps` entries for the pane bundles and `Sidebar.plist` (not yet in the manifest), then a picture with `WindowServer/tools`.

**Seen on the CI pictures and fixed:** the cells were clipped (the table column has a default width of 100 and the row labels were built with auto layout off); icons: `NSWorkspace iconForFile:` gave generic icons for most appex bundles, so the icon is now the `ISBundleIcon` of the bundle through IconServices (what `_EXExtensionIdentity.icon` is, via the Dock's `DockIcons`); the panes declare it as `CFBundleIcons` / `ISGraphicIconConfiguration`.  Last CI picture (run 49514371356, artifact `settings-window`, not kept in the repository: it holds Apple's icons): 39 rows with names and icons, search field, "Displays" selected and scrolled into view, window title = pane.  Still open: the selected row has no icon yet in that picture (IconServices answers later than the 5 s of the picture), the Desktop-and-Dock-style rows that IconServices could not draw.

## Evaluation: OpenSwiftUI (2026-12-15)

Looked at `OpenSwiftUIProject/OpenSwiftUI` (MIT; HEAD 28e7d63 of 2026-12-15).  **read**: 1,285 Swift files, 279,283 lines (OpenSwiftUICore 171k, OpenSwiftUI 107k).  Our skeleton in reef is 46,935 lines of which 888 of 1,372 files are `_skeleton()`: OpenSwiftUI has far more real code (view graph, layout system for stacks, animation, gestures, text layout and rendering on Darwin, `Toggle`, `Picker`, `Slider`, `Stepper`, `TextField`, `Button`, `Label`, `Section`, `ForEach`).

What a Settings window needs and whether it is there (searched for the type declarations, **read**):

| need | in OpenSwiftUI |
|---|---|
| `NavigationSplitView`, `List`, `Form`, `ScrollView`, `NavigationStack`, `NavigationLink`, `Grid`, `TabView`, `LazyVStack`, `DisclosureGroup`, `Table` | **no declaration found**: only styles, traits and bridges around them (`List/` has 669 lines of styles, `Form/` 61, `Navigation/` 155, `Scroll/` 262: hosting-scroll-view focus only) |
| `VStack`, `HStack`, `ZStack`, `Text`, `Image`, `Button`, `Toggle`, `Picker`, `Slider`, `TextField`, `Label`, `Section`, `ForEach` | yes (how complete each is: not tested) |
| view graph engine | OpenAttributeGraph (MIT, "not fully implemented"); on Darwin Apple's private `AttributeGraph`, `RenderBox`, `CoreUI`, `CoreMaterial`, `CoreSVG` are linked through `DarwinPrivateFrameworks`; the Linux example uses a "Compute" backend and a stdout renderer |
| renderer | Darwin: QuartzCore; Linux: stdout only ("Linux UI framework integration is not available yet", README); Android and WASI previews on other branches |
| toolchain | Swift 6.3.3 / Xcode 26.6; our FreeBSD ports have `swift6` 6.4.0, not tried |
| AppKit hosting | "partially implemented" (README) |
| gaps list of the project itself (`Docs/SwiftUICompatibilityGaps.md`) | text outside Darwin, mesh gradients, shader fills, shadow compositing, QuartzCore-less shapes |

**Verdict.**  Not usable as the Settings UI now and not on pearOS without a Swift toolchain and a renderer; it is the best starting point for our own SwiftUI ("S" track) and should be taken **by file, not as a package**: `OpenSwiftUICore` (layout, view graph protocol, animation, gestures, text) into `upstream/` with `PROVENANCE.md` (MIT headers kept), adapted into our SwiftUI where the reef skeleton has only `_skeleton()`.  Keep Apple's SwiftUI from the cache as the running one for any SwiftUI variant of the window, and keep the AppKit application above as the Settings host until our SwiftUI draws `NavigationSplitView` + `List`: those two do not exist in any open implementation, so they are ours to write on either base.  Not done: building OpenSwiftUI (needs Swift 6.3 and macOS or Ubuntu; a CI job on its own fork would show whether `OpenSwiftUICore` builds on Linux, a first step towards FreeBSD).  Also unchecked: licence of `DarwinPrivateFrameworks` (headers and text stubs of Apple frameworks, so possibly Apple content: do not take them).

## Milestone 3: what is known so far

Goal: our host starts **our** test extension and gets an answer over XPC.

**ExtensionFoundation of macOS 26.7.2, read (`ipsw class-dump` of the image in the dyld cache; the dump itself is Apple's and is not kept in any repository).**  Only the names and the order of calls are recorded here.
* Identity: `_EXExtensionIdentity` (secure-coded) carries `bundleIdentifier`, `extensionPointIdentifier`, `url`, `executableURL`, `serviceName`, `extensionDictionary`, `sdkDictionary`, `requiredHostEntitlements`, `sandboxProfileName`, `userElection`, `platform`, `applicationExtensionRecord` (an `LSApplicationExtensionRecord`), the flags `launchesViaExtensionKitService`, `requiresLibXPCConnection`, `requiresSceneHosting`, `presentsUserInterface`, `systemComponent`, `disableLaunchdCheckinTimeout`, and the classes `principalClass`, `extensionContextClass`, `hostContextClass`, `connectionHandlerClass`.
* Discovery: `_EXQuery` (extension point identifier, predicate, platform, `excludeDisabled`, `excludeLockedApps`, `includeUpdatingApps`, `allowsDuplicates`) executed by `+executeQuery:` / `+executeQueries:` (blocking and with completion), results `_EXQueryResult` / `_EXQueryResultUpdate`, live updates through `_EXQueryController` and `_EXQueryObserver`.  Remote form: Swift protocol `_EXDiscoveryServiceProtocol` with `beginExtensionsQuery:listenerEndpoint:reply:` and `extensionsWith:reply:`; the Launch Services side is `LSApplicationExtensionRecord` / `LSExtensionPointRecord` and `LSObserverDelegate`.
* Launch: `_EXHostConfiguration` (extension or identity, instance identifier, `preferredLanguages`, `additionalEnvironmentVariables`, `sandboxProfileName`, `launchPersona`, `assertionAttributes`, `interruptionHandler`) becomes `_EXLaunchConfiguration` (secure-coded, sent to the service) and then `_EXExtensionProcess +extensionProcessWithConfiguration:error:` (and the completion-handler form).  The launch service speaks `_EXLaunchServiceProtocol`: `prepareWithLaunchConfiguration:reply:` and `invalidateLaunchAssertionsForExtensionAuditToken:reply:`; the process side is `RBSProcessIdentity` and `RBSAssertion` (RunningBoard).
* Connection: `_EXExtensionProcess` makes `makeXPCConnectionWithError:` (NSXPCConnection), `makeLibXPCConnectionWithError:` (a plain `xpc_connection_t`) and `makeSessionXPCConnectionWithError:` (scene sessions); `_EXExtensionProcessHandle` keeps four endpoints: main, libXPC, session and internal.  The extension answers with `_EXMainConnectionHandler` (`initWithPrincipalObject:`).
* Mach / XPC names found in the image: `com.apple.extensionkitservice`, `com.apple.extensionkit.host.extension-point-identifiers`, `com.apple.extensionkit.AppExtensionManagement`, `com.apple.pluginkit.plugin-service`; RunningBoard `com.apple.runningboard.launchprocess`, `.process-state`, `.targetidentities`, `.trustedtarget`.
* Entitlements it checks (strings): `com.apple.private.extensionkit.host.any-extension`, `.allowed-unscoped-extension-point-host`, `.allowed-group-scoped-extension-point-host`, `.host-requirement-exemption`, `.extension-management`, `.default-user-election`, `.sandbox-profile-name`, `com.apple.private.extension-sandbox-profile`, `com.apple.private.coreservices.definesExtensionPoint` (an extension point is **defined** by an entitled bundle: our test extension point needs it in our own Launch Services).

**Consequence for the plan.**  The least risky first step is not to reimplement ExtensionFoundation but to run Apple's own from the cache on pearOS and provide what it asks for (`extensionkitservice`, an LS record store that `lsd` answers, RunningBoard); the alternative (our own framework with the same classes and wire) is the "ours instead of Apple's" goal and comes after a working reference.  Both need the message formats of `_EXDiscoveryServiceProtocol` / `_EXLaunchServiceProtocol` objects (`_EXQuery`, `_EXLaunchConfiguration`, `_EXExtensionIdentity` are Swift classes, secure-coded: coding keys **unknown**, to read from `initWithCoder:`).

**Coding keys of the queries (round 2, measured, no decompiler needed).**  Ghidra/REA cannot decompile these Swift methods in the 26.7.2 image (`_EXQuery.encode(with:)` and `ValuesQuery.init(coder:)` come out as one "no return" thunk; the symbols are there: `$s19ExtensionFoundation8_EXQueryC6encode4withy...`, `...C5coderACSgSo7NSCoderC_tcfc`, `...C11ValuesQueryV...`, `...C11RecordQueryV...`).  So Apple's own class was archived on the runner instead (`settings-cocoa/probe/exprobe.m` on branch `wf/settings-probe`, `NSKeyedArchiver` with secure coding, plist printed): `_EXQuery` archives as class `_EXQuery` with the keys `extensionPointIdentifier` (string; absent for `+allExtensionsQuery`), `platform` (integer; 1 for `+extensionPointIdentifierQuery:`, 0 for all-extensions), `resultType` (integer 0), `allowsDuplicates` (true), `excludeDisabled`, `excludeLockedApps`, `includePostprocessing`, `includeUpdatingApps` (all false), and `predicate` only when set.  `+executeQuery:` returned an empty Swift array on the runner (its Launch Services has no extension records for the query to find), so `_EXQueryResult` and `_EXLaunchConfiguration` (which needs an `_EXExtensionIdentity`) were not archived; **still open**: their keys, and `-[_EXExtensionProcess makeXPCConnectionWithError:]`.  Next try: run the probe on the Mac VM (an extension record exists there) or build an identity from an installed appex with `-[_EXExtensionIdentity initWith...]`.

## Evaluation, round 2: OpenSwiftUI on Linux and DarwinPrivateFrameworks (2026-12-15)

* **OpenSwiftUICore builds on Linux.**  CI (probe workflow, apps branch `wf/settings-probe`, `swift:6.3-noble`, Swift 6.3.3): clone of OpenSwiftUI at 28e7d63, `swift build --target OpenSwiftUICore`: "Build of target: 'OpenSwiftUICore' complete! (168.97s)", only warnings (swift:6.2 refuses: its Package.swift needs tools 6.3).  So the core (layout, Text, graphics types) is a usable base on a non-Apple platform; the attribute graph comes from `OpenAttributeGraph` (their own, not Apple's).  NOT checked: the full `OpenSwiftUI` target, any rendering, running on pearOS (Swift for FreeBSD is another matter).
* **DarwinPrivateFrameworks: do not take anything from it.**  The repository says MIT, but what it holds are Apple's private frameworks as xcframeworks and interface files (its README: "private frameworks ... ONLY for research and educational purposes ... DO NOT ship"; AttributeGraph, RenderBox, CoreUI, CoreMaterial, CoreSVG, SFSymbols ...).  The MIT label cannot give rights over Apple's code, and our rule is that Apple files never go into repositories or the image.  OpenSwiftUICore by file into `upstream/` with PROVENANCE.md stays possible (the project itself is MIT); anything that links DarwinPrivateFrameworks is not.
