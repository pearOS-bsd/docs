# Pafari (Safari)

Source: `apps/pafari`. A Cocoa browser on `WKWebView`, with Safari's bundle id `com.apple.Safari` and preference domain. The name shown to the user is Pafari; ids, URL schemes, file types and the folder `~/Library/Safari` keep Apple's names so other programs find them.

## Compared with Safari

| part | ours |
|---|---|
| window | 1240 x 697, unified 52 point toolbar, same positions |
| tabs | tab bar, context menu, overview grid with snapshots |
| sidebar | Bookmarks and Reading List (layout not compared) |
| Start Page | same sections; `StartPageSections` is an archived array of `WBSStartPageSectionDescriptor` |
| private window | same texts |
| menus | generated from Safari's menu dumps (`test/menus/`, `tools/menus2h.py`) |
| Settings | 11 panes that write Safari's preference keys |
| files | `History.db`, `Bookmarks.plist` (legacy format), `LastSession.plist` |

`PAFARI_LIBRARY` moves the folder. Safari 26 keeps a CloudKit `Bookmarks.db`, which ours does not use.

## Preference keys

`AlwaysRestoreSessionAtLaunch`, `NewWindowBehavior`, `NewTabBehavior`, `HomePage`, `HistoryAgeInDaysLimit`, `DownloadsPath`, `AutoOpenSafeDownloads`, `AlwaysShowTabBar`, `TabCreationPolicy`, `SearchProviderIdentifier`, `WebKitJavaScriptEnabled`, `ShowFullURLInSmartSearchField`, `IncludeDevelopMenu`, `ShowSidebarInNewWindows` and others, found as strings in Apple's cache. The values behind the pop-up items are not confirmed.

## Missing

Content blockers, Websites and Extensions panes, Profiles, Passwords and AutoFill editing, the downloads window, Reader, translation, tab groups, find bar, printing, offline Reading List, sync.

## On pearOS

It starts and draws a `file:` page. It needs the WebKit XPC services from a Mac (development only) (darwinator enables `kern.darwinator.entitlements` by default). See [WebKit](../WEBKIT.md).
