# Keychain Access (apps/keychainaccess, branch feature/keychainaccess)

Our `/System/Library/CoreServices/Applications/Keychain Access.app` (`com.apple.keychainaccess`).  Objective-C, AppKit and Security.framework, one file (`apps/keychainaccess/src/main.m`).  UI only: the secd side is a separate stream.

## What it does (state 2026-12-17)

* Window with a sidebar (Default Keychains: login, Local Items; System Keychains: System, System Roots; Category: All Items, Passwords, Secure Notes, My Certificates, Keys, Certificates), a preview box and a table (Name, Kind, Date Modified, Expires, Keychain), a search field in the toolbar.
* Items come from `SecItemCopyMatching` (attributes and references only, for generic passwords, Internet passwords, certificates, keys and identities); certificate expiry from `SecCertificateCopyValues`.
* Get Info (double click, Cmd-I): attributes; "Show password" reads the secret with `SecItemCopyMatching`, so Security asks the user for permission as for the original.
* Lock Keychain / Lock All use `SecKeychainLock` / `SecKeychainLockAll`.  Creating, importing, exporting and deleting items and keychains are present as disabled menu items.
* `Keychain Access --selftest` runs the queries (no secret is read) and exits (used by CI).

## Verified

* Built and ran on the Mac VM (macOS 26.7.2, reims vGPU boot) on 2026-12-17: `build.sh` rc 0, `--selftest` rc 0, window 880 x 644, sidebar of keychains and categories, item table (Name, Kind, Date Modified, Expires, Keychain) listing the login keychain's items from `SecItemCopyMatching`.
* Menus and shortcuts were read from the original with the accessibility API and copied (File, Edit, View, Window, the Keychain Access menu with Certificate Assistant and Ticket Viewer).
* Apple's own window was first seen on 2026-12-17 night (section "Measured" below); the earlier layout of ours (sidebar with a Category group, 880 x 644) was written from memory and has been replaced.  Pictures: `~/.pear/pics/apps/keychainaccess-*` (see INDEX.md).
* CI: `.github/workflows/keychainaccess.yml` builds on `macos-latest` and runs `--selftest`; merged to apps main on 2026-12-17 after the build on the Mac VM.

## Not done

* Comparison with the original: done for window, sidebar, toolbar, category row, summary box, table and menus (below); not compared pixel by pixel; sort arrow, lock icons on the keychains, the item icon in the summary box and the dynamic menu titles (Lock Keychain "name", Delete Keychain "name"...) are not done.
* New Password Item, Secure Note editing, Certificate Assistant, Keychain First Aid, Settings, Ticket Viewer link, Import/Export, access control lists.
* Behaviour on pearOS (depends on the Security framework of our layer 2 offering `SecKeychain*`).

## Measured on the original (2026-12-17 night, Mac VM, vGPU, macOS 26.7.2)
Retry with a 40 s wait and activation: the app does start, but its window stays behind two system dialogs. First "Manage Your Passwords in the New Passwords App" (Do not show this message again, Open Passwords, Open Keychain Access), then a password prompt for the login keychain ("Keychain Access is trying to access information saved in your keychains", Password field, Cancel, OK). Pressing Open Keychain Access and then Cancel (no password typed) shows the window: picture `keychainaccess-apple-window` (reference only).
* Window 877 x 533 at (0,140), title "Keychain Access". Floating sidebar 140 points wide: Default Keychains (login, Local Items), System Keychains (System, System Roots), each with a lock icon (login locked after Cancel; Local Items chosen). No Category group.
* Toolbar (52 points): the title at the left, Add Item (compose icon), Info and a search field 327 wide; no Lock button.
* Content: a row of six check-box buttons (All Items chosen with a grey pill, Passwords, Secure Notes, My Certificates, Keys, Certificates) from y 192; a summary box of 106 points (item icon, name in bold, Kind, Account, Where, Modified) for the chosen item; the table from y 334 with Name (sorted, arrow), Kind, Date Modified, Expires, Keychain (widths 226, 123, 151, 151, 89), rows of 18 points with stripes, first item chosen, dates as "20 Nov 2026 at 04:48:01".
* Menus read in full (File, Edit with one Find item and AutoFill, View, Window, Help, the Keychain Access menu with Certificate Assistant: Open…, Create a Certificate…, Create a Certificate Authority…, Create a Certificate For Someone Else as a Certificate Authority..., Request a Certificate From a Certificate Authority…, Set the default Certificate Authority..., Evaluate a Certificate…).  Some titles carry Apple's own literal "(null)" when nothing is chosen (Delete Keychain “(null)”…, Lock Keychain “(null)”).

Ours after the change (built and run on the VM): window 877 x 533 at (0,140); sidebar of four keychains 148 wide; toolbar title, Add Item, Info, search 327; category row below the toolbar (grey pill on the chosen one); summary box 106 points; table columns and widths, rows of 18, dates with seconds, first item chosen; Certificate Assistant, Find, AutoFill and Sort By titles as the original. The remaining differences of the menu tree after the last run: Quit and Keep Windows (AppKit adds it for the original), the "(null)" titles, the Window menu list (Keychain Viewer); the two last Certificate Assistant titles (Create a Certificate Authority..., Evaluate Certificates... with three ASCII dots as the original) were fixed after the last VM run and are not re-run. Picture `keychainaccess-window`. Item icons and lock icons: not done.
