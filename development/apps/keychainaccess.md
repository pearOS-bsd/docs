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
* Apple's own window was NOT seen: in the runs Apple's Keychain Access showed first a "Manage Your Passwords in the New Passwords App" notice and then a password prompt for the login keychain, and no window; so window size, toolbar and layout are NOT compared (written from memory).  Pictures: `~/.pear/pics/apps/keychainaccess-*` (see INDEX.md).
* CI: `.github/workflows/keychainaccess.yml` builds on `macos-latest` and runs `--selftest`; merged to apps main on 2026-12-17 after the build on the Mac VM.

## Not done

* Comparison with the original (window, toolbar, preview box, menus, shortcuts).
* New Password Item, Secure Note editing, Certificate Assistant, Keychain First Aid, Settings, Ticket Viewer link, Import/Export, access control lists.
* Behaviour on pearOS (depends on the Security framework of our layer 2 offering `SecKeychain*`).
