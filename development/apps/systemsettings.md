# System Settings (apps/settings-cocoa, branch feature/systemsettings)

Original: `/System/Applications/System Settings.app` (`com.apple.systempreferences`, 15.0, macOS 26.7.2).  Measured on the Mac VM with the vGPU on 2026-12-17: accessibility tree of the window, of the sidebar and of 38 panes (`axdump`, a small AXUIElement program), screenshots, the menu bar, `Info.plist`, `Sidebar.plist`, the pane bundles (51 `.appex` of extension point `com.apple.Settings.extension.ui`, their `Info.plist` and linked libraries) and the defaults domains.  The raw captures stay in `~/.pear/tmp/ss1`, `ss2` (Apple files, not in any repository).

## Measured (the window)
* Window 723 x 625, toolbar 52 high with Back / Forward (one group, Forward disabled at first), the pane title in the toolbar after them.
* Sidebar: split divider at 223, search field 195 x 28 at 18 pt from the left, 61 pt below the window top; rows 32 high, a gap of about 13 between sections.  Order (this VM, no battery, no trackpad): [account] / Wi-Fi, Bluetooth, Network, Energy / General, Accessibility, Appearance, Desktop & Dock, Displays, Menu Bar, Siri, Spotlight, Wallpaper / Notifications, Sound, Focus, Screen Time / Lock Screen, Privacy & Security, Login Password, Users & Groups / Internet Accounts, Game Center, iCloud, Wallet & Apple Pay / Keyboard, Mouse, Printers & Scanners.  General is selected at the first start.
* Detail: a scroll area 500 wide below the toolbar, groups 460 wide with 20 pt side margins, rows 37 pt (44 pt for rows that open a pane, with a chevron), section headings 16 pt high.
* Menus of the application: Apple menu, System Settings, Edit, View, Window, Help.

## Ours
`settings-cocoa/main.m` (window, sidebar, search, history, URL `x-apple.systempreferences:ID`), `SSUI.m` (rows, groups, page, CFPreferences helpers), `SSPanes.m` (the panes).  One source for pearOS and macOS (real AppKit).  The sidebar list is a table of the measured entries, not read from Apple files; the real pane icons are used when the extension bundles are installed (IconServices, as the Dock), else our own drawn tiles (own colours and SF Symbol names).  The pane texts are our own words; the labels are the names of the settings.

| Pane | State |
|---|---|
| General | list of the measured groups; About and Date & Time open our panes, the other rows open an empty pane with the right title |
| About | real name (host), model, processor, memory, macOS version from the system; the name field is read-only (the computer-name service is not wired) |
| Appearance | real: Auto / Light / Dark (`AppleInterfaceStyle`, `AppleInterfaceStyleSwitchesAutomatically`, SkyLight theme + `AppleInterfaceThemeChangedNotification`, as the Control Center code), accent colour (`AppleAccentColor`), highlight colour (`AppleHighlightColor`, from memory), sidebar icon size (`NSTableViewDefaultSizeMode`), wallpaper tint (`AppleReduceDesktopTinting`), scroll bars (`AppleShowScrollBars`, `AppleScrollerPagingBehavior`).  Not written: Liquid Glass Clear/Tinted, Icon & widget style, Folder color (keys not traced) |
| Sound | real: alert sound and volume (`com.apple.sound.beep.sound`, `.volume`), UI sound effects (`com.apple.sound.uiaudio.enabled`), volume feedback (`com.apple.sound.beep.feedback`), output devices, volume and mute through CoreAudio (coreaudiod).  Disabled as Apple shows it: the start-up chime (firmware) and, with no output device, the output volume and Mute; the list says "No audio output devices found".  Input tab is the same list for inputs |
| Desktop & Dock | real: Dock size, magnification, position, minimize effect, minimize into application, auto-hide, launch animation, indicators, recents (`com.apple.dock`: `tilesize`, `largesize`, `magnification`, `orientation`, `mineffect`, `minimize-to-application`, `autohide`, `launchanim`, `show-process-indicators`, `show-recents`), title bar double-click (`AppleActionOnDoubleClick`), tabs, close confirmation, window restore, window tiling (`com.apple.WindowManager`), Mission Control switches.  Not written: Desktop & Stage Manager, Widgets, default web browser, Shortcuts / Hot Corners buttons |
| Displays | real: resolution list of the main display from CoreGraphics; applies through `CGConfigureDisplayWithDisplayMode`.  Not written: arrangement, colour profile, Night Shift, Advanced |
| Date & Time | real: 24-hour time (`AppleICUForce24HourTime`), current date, time zone name.  Disabled: automatic time (time service not wired) |
| the other sidebar entries | in the sidebar in Apple's order; the detail side stays empty (not written) |

The account row is the signed-out one (text from memory, not measured: the VM is signed in).  Apple's row holds the account picture (40 pt, left) and the name; ours shows the owner's `pearid.png` there, and the row opens the **Pear Account** pane (the Apple Account pane of Apple, signed out): the same picture at 120 pt, "Sign in with your Pear Account" and one line saying the service is not available.  There is no sign-in control: the account service does not exist yet.

## The owner's own pictures (2026-12-17)
`settings-cocoa/assets/*.png` (drawn by the owner, `PROVENANCE.md`), copied into `Contents/Resources` by `build-mac.sh` and `build-bsd.sh`, loaded with `SSAsset(name)` (`SSUI.m`):

| Picture | Where | As Apple |
|---|---|---|
| `pearid.png` | sidebar account row (40 pt) and the Pear Account pane (120 pt) | Apple Account picture in the same row; pane header |
| `auto.png`, `light.png`, `dark.png` (134 x 88) | the three Appearance buttons, shown at 67 x 44 pt, Auto / Light / Dark in Apple's order | Apple's thumbnails are about 68 x 46 pt, same order, selection ring |
| `accessib.png` | sidebar icon of Accessibility (24 pt) | the pane's icon |
| `pear_intelligence.png` | sidebar icon of the entry that Apple calls "Apple Intelligence & Siri" on a Mac that supports it; ours reads "Pear Intelligence & Siri" (ident `com.apple.Siri-Settings.extension`) | the same position as Siri |

The pictures win over the pane bundle's real icon (IconServices) so the sidebar looks the same on the Mac and on pearOS.  The measured VM sidebar says plain "Siri" (that VM cannot run Apple Intelligence); the Intelligence wording is from memory of a supported Mac, not measured here.  Not ours, so not drawn here: the GPL / LGPL icon themes (separate repo `pearOS-bsd/icons-gpl`, never copied into `apps`).  Open: the long entry name is cut with an ellipsis in the 215 pt sidebar; when the account row is selected the Energy tile redraws faint (seen in the picture, cause not looked into).

## Not verified
Preference keys marked "from memory" were not traced; whether the Dock re-reads a changed key without a restart; the pearOS (FreeBSD) build of the new files (SSUI/SSPanes use the full AppKit API; the compat headers of `build-bsd.sh` do not declare it yet: the Mac VM build is the check); pictures of the panes not listed in the table.
