# Passwords

Source: `apps/passwords`. Original `com.apple.Passwords` 2.6.2.

Locked, the original shows a 900 x 530 window with "Passwords Is Locked" and a password field. It handles the `otpauth` URL schemes.

Ours has the lock page, menus and URL schemes. The password store is not decoded, so it never unlocks.
