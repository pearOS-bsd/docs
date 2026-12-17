# Passwords (apps/passwords, branch feature/passwords)

Original: `/System/Applications/Passwords.app`, `com.apple.Passwords` 2.6.2 (21624.5.1.11.3), SwiftUI + AppKit (PasswordManagerUI, SafariCore). Measured 2026-12-16/17 on the Mac VM (accessibility tree, menu tree, screenshot).

## Measured
* Window 900 x 530 at (190,115). With no login proof it shows only the lock page: app icon, "Passwords Is Locked", "Enter the password for the user "<full name>" to unlock." and a password field (placeholder "Enter password"). No toolbar items are listed while locked.
* Menus: Passwords (About, Lock Passwords, Get Browser Extension…, Settings…, Services, Hide, Quit), File (New Password…, New Window, Export/Import items), Edit (Copy User Name/Password/Code/Website, Edit Current Item, Hide Recommendation, Find, AutoFill), View (All, Passkeys, Codes, Wi-Fi, Security, Deleted, Generated Passwords, sidebar), Window, Help. While locked almost everything is dimmed.
* URL schemes: `otpauth`, `apple-otpauth`, `otpauth-migration`, `apple-otpauth-migration` (default handler flags). Defaults key seen: `ShowServiceNamesInPasswords`.
* Daemon side: `PasswordsMenuBarExtra` login item (not written), `PasswordManagerUI` / `SafariCore` private frameworks.

## Ours
The lock page at the same frame and positions, the menus with the original's titles and keys (`src/MenuSpecData.h`), the URL scheme declarations in `Info.plist`, our own icon (`common/appicon.py keys`).

## Not done / needs a service
The password list, passkeys, codes, Wi-Fi and security pages live behind the lock in the original's store (iCloud Keychain, the Passwords daemons): the store is not decoded, so the lock never opens (Return only beeps) and the menu items that need it stay dimmed, as they are in the original while locked. The check of the login password and the unlocked empty state were not measured (the VM user's password is not known). Settings window, menu-bar extra.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); frame, text positions and menus compared with the original. Difference: the page background and the icon (ours is plain, not the original's artwork).
