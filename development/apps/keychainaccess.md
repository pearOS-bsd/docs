# Keychain Access (apps/keychainaccess, branch feature/keychainaccess)

Our `/System/Library/CoreServices/Applications/Keychain Access.app` (`com.apple.keychainaccess`).  Objective-C, AppKit and Security.framework, one file (`apps/keychainaccess/src/main.m`).  UI only: the secd side is a separate stream.

## What it does (state 2026-12-16)

* Window with a sidebar (Default Keychains: login, Local Items; System Keychains: System, System Roots; Category: All Items, Passwords, Secure Notes, My Certificates, Keys, Certificates), a preview box and a table (Name, Kind, Date Modified, Expires, Keychain), a search field in the toolbar.
* Items come from `SecItemCopyMatching` (attributes and references only, for generic passwords, Internet passwords, certificates, keys and identities); certificate expiry from `SecCertificateCopyValues`.
* Get Info (double click, Cmd-I): attributes; "Show password" reads the secret with `SecItemCopyMatching`, so Security asks the user for permission as for the original.
* Lock Keychain / Lock All use `SecKeychainLock` / `SecKeychainLockAll`.  Creating, importing, exporting and deleting items and keychains are present as disabled menu items.
* `Keychain Access --selftest` runs the queries (no secret is read) and exits (used by CI).

## Verified

* Nothing is verified yet.  Written without a compiler for AppKit and without the Mac VM (its lock was held by other agents for the whole session).  Not built, not run, not compared with the original.
* CI: `.github/workflows/keychainaccess.yml` builds on `macos-latest` and runs `--selftest`.

## Not done

* Comparison with the original (window, toolbar, preview box, menus, shortcuts).
* New Password Item, Secure Note editing, Certificate Assistant, Keychain First Aid, Settings, Ticket Viewer link, Import/Export, access control lists.
* Behaviour on pearOS (depends on the Security framework of our layer 2 offering `SecKeychain*`).
