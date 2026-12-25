# System Settings and ExtensionKit

Goal: our own System Settings, ExtensionKit, ExtensionFoundation and SwiftUI, compatible enough to replace
Apple's application on a Mac. The proof is in both directions: our application loads Apple's panes and Apple's
application loads our panes.

Today we have the application with a set of built-in panes ([apps/systemsettings.md](apps/systemsettings.md))
and the pane registry. No Apple pane can be hosted. SwiftUI is covered in [SWIFTUI.md](SWIFTUI.md).

Facts below are from macOS 26.7: the shared cache (`ipsw class-dump`, `swift-dump`), files read on a macOS
runner, and `Info.plist` of System Settings.app. "Not known" marks what was not observed.

## The pieces on macOS

| Piece | What it is |
|---|---|
| `System Settings.app` (`com.apple.systempreferences` 15.0) | the host, a Swift application with a SwiftUI `NavigationSplitView`; principal class `PreferencesApp`, URL scheme `x-apple.systempreferences`, opens `.prefPane` and `.sysprefex`; contains `GeneralSettings.appex`, `systemsettingsagent`, `InstallHelper.xpc` |
| panes | `.appex` bundles for the extension point `com.apple.Settings.extension.ui`, mostly in `/System/Library/ExtensionKit/Extensions` |
| `Settings.framework` (private) | the SwiftUI side of pane and host: `SettingsViewScene`, `SettingsServiceScene`, `SettingsExtensionHostViewController`, `SidebarItem`, the XPC protocols |
| `SettingsHost`, `SettingsHostUI` | search indexing and list models |
| `ExtensionFoundation` | discovery (`_EXQuery`), launch (`_EXExtensionProcess`), XPC service `extensionkitservice` |
| `ExtensionKit` | host view controller and the extension's view side |
| `lsd` | the database of extensions and extension points (`LSApplicationExtensionRecord`, `LSExtensionPointRecord`) |
| RunningBoard and launchd | start the extension process |
| ViewBridge | shows the pane's view in the host window |
| `PreferencePanes.framework` | legacy `.prefPane`: XPC services `legacyLoader-x86_64`, `cacheAssistant` |

ExtensionFoundation also imports `PKHost`, `PKService`, `PKLaunchRequest`, `EXPKService`; whether Settings panes
go through `pkd` is not known.

## What a pane declares

`EXAppExtensionAttributes` with `EXExtensionPointIdentifier` and `SettingsExtensionAttributes`:
`providesAvailabilityCheck`, `providesSidebarItems`, `hasPersonalities`, `searchTermsFileName`,
`managesSearchTerms`, `presentsInSidebar`, `allowsXAppleSystemPreferencesURLScheme`, `urlSchemes`,
`iCloudSyncStoreIdentifier`, `cloudSyncConfiguration`, `legacyBundleIdentifier`, `legacyPrefPaneBundleName`,
`IconName`, `representations`, `isEmbedded`, `hosted_bundles`, `url_alias`, `alt_name`.

* `representations` is an array of `{predicate, sidebar-name, sidebar-iconUTTypeIdentifier, sidebar-uuid,
  hidden, values_from_preferences: [{domain, key}]}`. The first whose predicate holds on
  `{powersource.battery, preference keys}` wins. PowerPreferences is "Energy" without a battery and "Battery"
  with one. ClassKit is hidden unless `showClassKitPrefsPane` is YES.
* `searchTermsFileName` names `Resources/<lproj>/<name>.searchTerms`:
  `{key: {localizableStrings: [{title, index, portableOnly | desktopOnly}]}}`.
* Panes can provide their own sidebar rows. The headphones pane adds one row per connected device, named after
  the device.

A macOS 26.7 runner had 52 panes.

## The sidebar

`Resources/Sidebar.plist` of the application: sections with `content` (pane identifiers;
`com.apple.Passwords` is an application) and a last `catch_all` section titled `SECTION_OTHERS`. Panes that
General lists in `hosted_bundles` are left out. `Sidebar124.plist` is a newer layout with `ordered_content` and
`sortable_content`. The file name is composed at run time; which one 26.7 uses is not known.

## From a click to a pane

1. Discovery: `_EXQuery` for the extension point, answered in process from Launch Services (flag
   `ExtensionKit/prefer_inprocess_discovery`) or by `extensionkitservice`
   (`beginExtensionsQuery:listenerEndpoint:reply:`, `extensionsWith:reply:`).
2. Launch: `_EXLaunchConfiguration` becomes an `RBSLaunchRequest`; RunningBoard has launchd start the job
   (`_EXLaunchServiceProtocol`: `prepareWithLaunchConfiguration:reply:`,
   `invalidateLaunchAssertionsForExtensionAuditToken:reply:`).
3. Extension: `EXExtensionMain`, `EXPKService`, `xpc_main`,
   `_EXViewServiceApplication bootstrapViewBridgeWithDelegate:error:`.
4. Scene: `_EXHostViewController`, `_EXHostSessionDriver`, `_EXHostViewControllerSession`;
   `connectSceneSessionWithRequest:reply:`. Settings sends `Settings.InitializationParameters`
   (`itemIdentifier`, `anchor`, `navigationPath`, `contentWidth`, `role`).
5. Remote view: `_EXRemoteViewController` (NSRemoteViewController) and `_EXExtensionRootViewController`
   (NSServiceViewController). Pixels and events are ViewBridge's.
6. Settings protocol, an NSXPC connection beside the view. The host has a private listener and gives the pane
   its endpoint (inferred from `handshakeWithEndPoint:`).

| Direction | Protocols | Messages |
|---|---|---|
| host to pane | `SettingsProtocol`, `SettingsPrivateProtocol`, `SettingsUndoProtocol` | `handshakeWithEndPoint:`, `willSelect`, `didUnselect`, `willSelectWithNavigationPath:`, `willSelectWithSidebarItemWithUUID:`, `willSelectWithRevealElementKey:`, `revealElementForKey:`, `setNavigationWithPath:`, `popNavigationStack`, `openDocumentWithUrl:`, `handleOpenParameterWithAeDesc:`, `setCloudSyncEnabled:`, `isCloudSyncEnabled:`, `setSettingsHost:`, `undoLast` |
| pane to host | `SettingsHostProtocol`, `SettingsPrivateHostProtocol`, `SettingsUndoHostProtocol`, `SettingsSidebarHostProtocol` | `switchTo:arguments:`, `displayScene:fromExtension:title:completion:`, `signalWithMilestone:`, `updateAccessoryViewForExtensionIdentifier:sceneName:with:`, `updateTitlebarWithConfig:`, `navigationStackDidChange:`, `navigationTitleDidChange:`, `navigationSubtitleDidChange:`, `didBeginHosting`, `didEndHosting:`, `registerUndoActionWithLabel:uuid:urlString:`, `removeAllUndoActions`, `updateSidebarWithItems:`, `filterSearchAnchorsForSidebarItem:` |
| service scene | `SettingsServiceProtocol`, `SettingsHostServiceProvider` | `openURL:`, `isAvailable:`, `getSidebarItems:`, `getSidebarSections:`, `filterSearchAnchorsForSidebarItem:suggestedAnchors:reply:`, `updateSidebarWithItems:`, `updateAvailabilityWithAvailable:`, `openTransactionWithReason:description:`, `closeTransaction` |

The objects are secure coded Swift classes with mangled names (`_TtC8Settings24InitializationParameters`,
`_TtC8Settings11SidebarItem`, `_TtC8Settings22SettingsNavigationPath`). Our framework must be a Swift module
`Settings` with those names, coding keys, selectors and type encodings. The `Settings` coding keys are not known.

## ExtensionFoundation

* `_EXQuery` archives with `extensionPointIdentifier` (absent for all extensions), `platform` (1; 0 for all),
  `resultType` (0), `allowsDuplicates`, `excludeDisabled`, `excludeLockedApps`, `includePostprocessing`,
  `includeUpdatingApps`, and `predicate` when set.
* `_EXQueryResult`: `identities`.
* `_EXExtensionIdentity`: `attributes`, `bundleIdentifier`, `bundleVersion`, `defaultUserElection`,
  `developerName`, `entitlements`, `extensionDictionary`, `extensionPointIdentifier`, `extensionPointType`,
  `isSystemComponent`, `localizedName`, `platform`, `sdkDictionary` (the extension point configuration),
  `targetsSystemExtensionPoint`, `teamIdentifier`, `uniqueIdentifier` (a version 5 NSUUID, stable per appex),
  `url`, `userElection`.
* `_EXLaunchConfiguration`: `extension`, `additionalEnvironmentVariables`, `assertionAttributes` (two
  `_EXDomainAttribute`), `instanceIdentifier`, `launchPersona`, `preferredLanguages`, `sandboxProfileName`.
* `_EXExtensionProcess` makes `makeXPCConnectionWithError:`, `makeLibXPCConnectionWithError:` and
  `makeSessionXPCConnectionWithError:`; the extension answers with `_EXMainConnectionHandler`.
* Names: `com.apple.extensionkitservice`, `com.apple.extensionkit.host.extension-point-identifiers`,
  `com.apple.extensionkit.AppExtensionManagement`, `com.apple.pluginkit.plugin-service`,
  `com.apple.runningboard.{launchprocess,process-state,targetidentities,trustedtarget}`.
* Entitlements checked: `com.apple.private.extensionkit.host.any-extension` and related,
  `com.apple.private.coreservices.definesExtensionPoint` (needed to define an extension point),
  `com.apple.Settings.extension.host` (required by the Settings point).

## What we have

* **Pane registry**: `LaunchServices/settings` (`SPRegistry`, tool `settingspanes`), tests
  `test/settings/check.sh`, CI `settings-panes`. It scans the extension directories (not yet the Launch
  Services database), evaluates `representations` and search terms, and reads both sidebar layouts.

      make -f Makefile.lsd check-settings      # macOS
      build/settingspanes sidebar
      build/settingspanes resolve 'x-apple.systempreferences:com.apple.Displays-Settings.extension'

* **Application**: `apps/settings-cocoa` on the real AppKit, with its own panes.
* Around extensions: Launch Services records for extension points and plug-ins, an empty `pkd` answer in
  `d/darwin/lsd-stub`, PlugInKit stubs in `SDK/src/PlugInKit`, `runningboardd`, `launchd`, Apple's
  ViewBridgeAuxiliary.

## Still to do

1. `ExtensionFoundation`: start our own test extension and get an XPC answer. Running Apple's framework against
   our `extensionkitservice`, `lsd` and RunningBoard first is the lower risk way.
2. Show Apple's Appearance pane in our window: ExtensionKit host side, ViewBridge remote views (not working for
   extensions yet), the `Settings` protocol and classes.
3. Show our pane in Apple's System Settings. Apple's application may refuse it (entitlements,
   `host_requires_entitlements`); this is not known and should be tested early.
4. Parity pane by pane, `systemsettingsagent`, search, legacy `.prefPane`.

Also not known: a map of which daemon and preference file each pane uses, and names such as Home and Background
Security Improvements that our sidebar puts in the wrong section.
