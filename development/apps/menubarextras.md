# Menu bar extras (2026-12-18)

Measured on the Mac VM (macOS 26.7.2).

## KerberosMenuExtra (apps/kerberosmenuextra)

A status item 38 x 30 with a grey key. The menu: "Not signed in" and "Network not available" (both greyed), a separator, "Sign In" (nothing visible happens). Ours is the same; pictures and texts are read from the original's bundle. Not measured: the signed-in state, what Sign In does with a realm, "Network available".

## PasswordsMenuBarExtra (apps/passwords, menu)

The locked popover, 320 x 380 at (930,32): the app icon, "Passwords Is Locked", the user name, a password field. Ours is the same; its three-key picture for the menu bar is not in Apple's asset catalog, so it is drawn. Not measured or written: the unlocked window. The keychain store is not decoded, as in `apps/passwords`.

## WeatherMenu (apps/weather, menu)

With data: a "cloud 4°C" item and a populated popover (main location, five hours, Other Locations, Open Weather). Offline (HTTPS blocked on the VM): "--°" and a 300 x 107 popover with grey placeholder rows and "Open Weather". Ours is the offline state only and is always offline, because WeatherKit credentials are missing; no data is made up. Not written: the state with data.
