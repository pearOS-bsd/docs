# Pafari (our Safari)

`apps/pafari`, branch `feature/pafari` of [pearOS-bsd/apps](https://github.com/pearOS-bsd/apps).  Objective-C AppKit, page view `WKWebView` (WebKit.framework), bundle id `com.apple.Safari`, version 26.6.2 (build 21624.5.1.11.3), preference domain `com.apple.Safari`.  Trademark rule: Safari is Pafari (every visible string, the executable and the app name); ids, domain, URL schemes and file types stay Apple's.

Measured on the Mac VM (Safari 26.6.2, macOS 26.7.2, vGPU, 2026-12-17/18) with System Events and screenshots; the raw menu dumps are `apps/pafari/test/menus/`.

## What was measured, what we do

| part | original | ours |
|---|---|---|
| Window | 1240 x 697 at (20, 30), unified toolbar 52 pt | same box on the Mac VM; Smart Search capsule centered on the window, Share / New Tab / Tab Overview at the same x |
| Sidebar | floating glass panel, rows: "N Tabs" group with the tabs, "Saved": Bookmarks, Reading List, Shared with You | standard `NSSplitViewController` sidebar item (AppKit draws the glass); Bookmarks and Reading List switch the sidebar to their list (layout not measured) |
| Tabs | separate bar 32 pt at y 82 shown with 2+ tabs; overview grid 467 x 268 cards, "Search Tabs", a + card | same geometry; tab context menu, overview with snapshots |
| Start Page | card "Start Page / Customize Start Page", Favorites (8 per row, 94 pt step, 74 pt tiles), Privacy Report card 728 x 260 with the "no trackers in the last thirty days" text, Edit, Customize popover (Favorites, Suggestions, Privacy Report, Reading List, Recently Closed Tabs, Background Image), preference `StartPageSections` (NSKeyedArchiver array of `WBSStartPageSectionDescriptor`) | same sections, same preference format; no Siri Suggestions / iCloud Tabs / Shared with You (signed-out state); letter tiles (site icons are fetched from the web) |
| Private window | dark card "Private Browsing" and its text, shield button, "has not blocked any connections yet" | same texts (brand renamed), dark appearance |
| Menus | every title, key and modifier (Pafari, File, Edit, View, History, Bookmarks, Window, Help) | generated from the dumps by `tools/menus2h.py`; items AppKit adds itself are left to AppKit |
| Settings | 11 toolbar panes, 836 pt wide, heights 421/377/149/152/302/146/266/512/241/512/450 pt, texts and positions read per control | same, controls write the preference keys listed below |
| Files | `~/Library/Safari`: `History.db` (SQLite), `Bookmarks.plist` (legacy format; Safari 26 keeps a CloudKit `Bookmarks.db`), `LastSession.plist` | same names and formats, folder `~/Library/Safari` (or `PAFARI_LIBRARY`) |

Folder decision (trademark rule): the folder stays `~/Library/Safari`.  It is a compatibility name, like the bundle id and the preference domain: other programs (Migration Assistant, backups, importers) look there; the text a person reads says Pafari.

## Preference keys (checked as strings in the macOS 26.7.2 dyld cache; the values were read, not guessed, only where the table says "measured")

AlwaysRestoreSessionAtLaunch, OpenPrivateWindowWhenNotRestoringSessionAtLaunch, ExcludePrivateWindowWhenRestoringSessionAtLaunch, NewWindowBehavior, NewTabBehavior, HomePage, HistoryAgeInDaysLimit, DownloadsPath, DownloadsClearingPolicy, AutoOpenSafeDownloads, AlwaysShowTabBar, TabCreationPolicy, CommandClickMakesTabs, OpenNewTabsInFront, Command1Through9SwitchesTabs, AutoFillFromAddressBook, AutoFillPasswords, AutoFillCreditCardData, AutoFillMiscellaneousForms, SuppressSearchSuggestions, UniversalSearchEnabled, WebsiteSpecificSearchEnabled, PreloadTopHit, PrivateSearchEngineUsesNormalSearchEngineToggle, SearchProviderIdentifier, WarnAboutFraudulentWebsites, WebKitJavaScriptEnabled, BlockStoragePolicy, PrivateBrowsingRequiresAuthentication, ShowFullURLInSmartSearchField, WebKitMinimumFontSize, WebKitTabToLinksPreferenceKey, WebKitDefaultTextEncodingName, EnableEnhancedPrivacyInRegularBrowsing, IncludeDevelopMenu, ShowStandaloneTabBar, ShowStartPageBackgroundImage, StartPageSections, ShowSidebarInNewWindows, WBSOnboardingStatesDefaultsKeyV0.2.

The numeric values of the General popups (which number is "Start Page", "Homepage" ...) are the part not yet confirmed against the original: the change-and-diff experiment (`work/steps/exp2.sh`) ran out of turn time; see "Not verified".

## Not verified / not done

* Pixel comparison: only by eye, side by side (screenshots in `~/.pear/pics/apps/`).
* The values of popup items (New windows open with ..., Remove history items ...), the key of the Tabs layout checkboxes, Show Color in Tab Bar, Always show website titles: names not found in the cache strings; those controls keep their state but their key is our best guess.
* Sidebar Bookmarks / Reading List lists, empty states; Shared with You.
* Content blockers, Websites and Extensions panes are shown but not functional; Profiles, Passwords, AutoFill "Edit…", Manage Website Data: shown, not functional.
* Downloads list window, Reader, translation, tab groups, find banner, printing, Reading List offline saving, Siri/iCloud features, Apple Pay (not shown), other languages.
* The WebKit side on pearOS: see WEBKIT.md section 13.

## On pearOS (2026-12-18, GPU VM, built on the Mac VM, dev only)

Pafari (apps main 72369f9, `APP_ID=com.pearos.pafari sh pafari/build.sh OUT`, the bundle copied to the VM) starts as the user alex (`Pafari.app/Contents/MacOS/Pafari /path/page.html`), makes its window (unified toolbar, Smart Search capsule, glass sidebar buttons) and **draws a `file:` page** (a blue header, text, a rounded green box, a link): picture `~/.pear/pics/apps/pafari-pearos-file.png`.  A click on the link starts the load of `http://127.0.0.1:8080/` (the capsule shows the host and a progress bar) but the Networking process dies (see WEBKIT.md section 14, open items), so no http page yet; typing into the Smart Search field over VNC did not reach the field in that run (the click and the menus work).  What it needs in the VM today: the WebKit XPC bundles from the Mac (dev only), `sysctl kern.darwinator.entitlements=1`, and the four fixes listed in WEBKIT.md section 14.
