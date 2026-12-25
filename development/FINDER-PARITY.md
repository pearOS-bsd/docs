# Finder functions compared with the real Finder

The functions of `apps/finder-cocoa` against the Finder of macOS 26.7.2. Evidence comes from the Mac VM: screen
captures, `defaults read com.apple.finder` and the accessibility dump of the menus. The tests are s22 to s33,
s37 of `FINDER-E2E.md`.

Status: **done** (works and tested), **built** (implemented and run, no scenario), **partial** (what is missing
is named).

## Behaviour of the real Finder

* **Show View Options** (Cmd-J): a utility panel 236 pt wide titled with the folder name that follows the window.
  * Icon view: Always open in icon view, Browse in icon view, Group By, Sort By (None, Snap to Grid, Name, Kind,
    Date Last Opened, Date Added, Date Modified, Date Created, Size, Tags), Icon size, Grid spacing, Text size
    (10 to 16), Label position Bottom/Right, Show item info, Show icon preview, Background Default/Color/Picture,
    Use as Defaults.
  * List view: Group By, Sort By, two icon sizes, Text size, Show Columns (Date Modified, Date Created, Date Last
    Opened, Date Added, Size, Kind, Version, Comments, Tags; iCloud and sharing columns dimmed), Use relative
    dates, Calculate all sizes, Show icon preview.
  * Column view: Group By, Sort By, Text size, Show icons, Show icon preview, Show preview column, Resize columns
    to fit filenames.
  * Gallery view: Sort By, three thumbnail sizes, Show preview column, Show icon preview, Show filename.
  * Keys: `StandardViewSettings` / `FK_StandardViewSettings` with `IconViewSettings` (arrangeBy,
    backgroundColorRed/Green/Blue, backgroundType, gridOffsetX/Y, gridSpacing 54, iconSize 64, labelOnBottom,
    showIconPreview, showItemInfo, textSize 12, viewOptionsVersion), `ListViewSettings` (calculateAllSizes,
    columns, iconSize 16, showIconPreview, sortColumn, textSize 13, useRelativeDates),
    `ExtendedListViewSettingsV2` (columns as an array), `GalleryViewSettings` (arrangeBy, iconSize 48,
    showIconPreview); `FXPreferredViewStyle` (`icnv`), `FXArrangeGroupViewBy`, `RecentsArrangeGroupViewBy`.
* **Desktop View Options**: titled Desktop; Stack By (None, Kind, Date Last Opened, Date Added, Date Modified,
  Date Created, Tags), Sort By, Icon size, Grid spacing, Text size, Label position, Show item info, Show icon
  preview. Keys `DesktopViewSettings` > `GroupBy` and `IconViewSettings`. Use Stacks (Ctrl-Cmd-0) sets
  `GroupBy` = `Kind` and `arrangeBy` = `dateAdded`. With stacks, View has Group Stacks By (Ctrl-Cmd-2 to 7) and
  Clean Up is dimmed. Without stacks Sort By has Ctrl-Opt-Cmd-0 to 7 and Clean Up By has Opt-Cmd-1, 2, 5, 6, 7.
  A group of one item is not stacked. A click opens a stack into its column; a second click closes it.
* **Group By**: the column view puts a grey title row above each group, the icon view a rule and title. The
  gallery view has no Group By.
* **Tabs**: AppKit's tab strip under the toolbar; a new tab shows Recents.
* **Go to Folder** (Cmd-Shift-G): a 460 x 183 window with one field and matching folders below
  (`NSWindow Frame GoToSheet`).
* **Connect to Server** (Cmd-K): 486 x 234 window (`FXConnectToBounds`): Server Address with a recents popup,
  Favorite Servers, +, -, gear (Clear Recent Servers), ?, Browse, Connect. Lists:
  `~/Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.FavoriteServers.sfl4` and
  `RecentServers.sfl4`, keyed archives of `{items: [{visibility, CustomItemProperties, Name (the URL), Bookmark,
  uuid}], properties}`; recents carry `OverrideIcon.OSType` = `srvr` and `MaxAmount` 10. Last address:
  `FXConnectToLastURL`. Recent Folders: `FXRecentFolders` (array of `{name, file-bookmark}`).
* **Get Info, Sharing & Permissions**: a Name/Privilege table for owner, group and everyone (Read & Write, Read
  only, Write only, No Access), with +, -, a gear (Revert changes) and a padlock that asks for the password. +
  adds an ACL entry (`group:admin allow read,readattr,readextattr,readsecurity`); an entry offers Read & Write
  and Read only. Owner and group cannot be changed.
* **Search**: the field suggests Name Contains, Contains (content) and Kinds, which become tokens. The bar reads
  Search: This Mac, the folder, Save. Save writes `~/Library/Saved Searches/NAME.savedSearch`, an XML plist with
  `RawQuery` (`((kMDItemDisplayName = "txt*"cdw))`), `RawQueryDict` (`SearchScopes`, `FinderFilesOnly`,
  `UserFilesOnly`), `SearchCriteria` (`CurrentFolderPath`, `FXCriteriaSlices`, `FXScope` 1396925814,
  `FXScopeArrayOfPaths`) and `ViewSettings`.
* **Finder Settings**: General has the desktop items, New Finder windows show, Open folders in tabs. Advanced
  has Show all filename extensions, three warnings, Remove items from the Trash after 30 days, Keep folders on
  top, When performing a search. The window is 377 wide; pane heights are General 263, Tags 504, Sidebar 611,
  Advanced 305 under the toolbar. `FavoriteTagNames` holds the favorite tags.
* **Services**: with nothing that applies the submenu reads No Services Apply and Services Settings. AppKit asks
  `pbs` through the XPC service `com.apple.pbs.fetch_services` (`command` = `get_and_update_services_plist`).

## Checklist

| Area | State | Notes |
|---|---|---|
| View Options, all views and desktop | built | `FCViewOptions.m`. Applied at once and saved in the folder's `.DS_Store` (`icvp`, `lsvp`+`lsvP`, `clvp`, `glvp`); Use as Defaults writes `StandardViewSettings`. Stored but not applied: icon view background picture, column view text size / show icons / resize to fit, Always open in / Browse in |
| Sort By, Group By | done | all sort keys; group titles in icon, list and column views |
| Path bar, status bar, tab bar, preview column | done | |
| Tabs | built | AppKit window tabbing |
| Go to Folder | built | own panel with completion |
| Connect to Server | built | real `.sfl4` lists. smb and nfs run `mount_smbfs` / `mount_nfs` to `/Volumes/<share>` (not tested against a server); other schemes go to Launch Services; Browse opens an empty Network window |
| Recents, Applications, Shared, AirDrop, Network | partial | Recents is a scan of the home folders for files used in the last 30 days; Shared, AirDrop and Network are empty; iCloud Drive opens only if its folder exists |
| Recent Folders | built | |
| Get Info | partial | writes name, Hide extension, Comments, tags, Locked, permissions and ACLs (`getfacl`/`setfacl`, needs a file system mounted with ACLs; the VM's `/Users` is tmpfs, which has none). The password is used through `sudo -S` (no security agent). Missing: Stationery pad, changing Open with, multiple selection summary, Apply to enclosed items |
| Quick Look | done | `QUICKLOOK.md` |
| Rename, Tags, colour labels | partial | rename in icon and list views only; colour dots on icons not drawn |
| New Folder with Selection, Make Alias, Compress, Duplicate | done | opening a zip expands it |
| Trash, Put Back, Empty Trash | built | Put Back uses `ptbL`/`ptbN` in the Trash's `.DS_Store` |
| Eject | done | |
| Drag and drop | partial | Option copies; Option-Command alias is missing. Spring-loaded folders work (`com.apple.springing.enabled`, `delay`) |
| Type to select, keyboard navigation | built | |
| Finder Settings | built | `NSTabViewController` with the toolbar tab style, four panes. Stored but not applied: Tint folders, Cloud Storage, CDs, Connected servers |
| Search | built | asks Spotlight through `MDQuery`, answered by `mds` (`MDS.md`); tokens, saved searches. Missing: the criteria row, date and size criteria. Not verified since the switch to Spotlight |
| Services menu | done | registers `NSFilenamesPboardType` and `public.file-url` with `registerServicesMenuSendTypes:returnTypes:` and writes `NSURL`s; the list comes from `pbs` (`PBS.md`); titles come from AppKit's `Services.loctable` taken from the Mac by `macdeps`. Open: Folder Actions Setup (application not in the image), context menu submenu not checked |
| Share menu | built | `NSSharingServicePicker`; the sharing services are missing |
| Desktop stacks, clean up, sort | built | |
| Cmd-` | built | |
| Live update | built | FSEvents stream per folder (`FCWatch.m`) plus a vnode source, because native FreeBSD programs make no FSEvents |

## pearOS differences the Finder works around

* `NSPropertyListSerialization dataWithPropertyList:format:options:error:` returns nil. `FCDSStore.m` uses
  `CFPropertyListCreateData`. Cause not known.
* A view that is hidden when first committed stays blank when shown, and a resized panel keeps its old picture.
  Bars and rows are added when needed and resized panels are made anew.
* `NSAlert runModal` returns at once without a dialog. The Finder uses its own panels.
* With the classic SDK, a checked checkbox, the title of a small + button, popup arrows and enabled state changes
  are not drawn. `FCPanels.m` draws those controls itself.

## What is left

Rename in column and gallery views, search criteria, Option-Command alias drag, Stationery and Open with in Get
Info, colour dots on icons, Tint folders.
