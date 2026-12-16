# Home (apps/home, branch feature/home)

Original: `/System/Applications/Home.app`, `com.apple.Home`, Mac Catalyst (HomeKit). Measured 2026-12-16 with no iCloud account (the state of the VM).

## Measured
Window 1024 x 698 at (128,31); centred icon (160 x 160), heading "You must be signed into iCloud to use Home" (y 418), text "To sign in, open iCloud Preferences and enter your Apple Account and password." (293 x 33), button "iCloud Preferences…" 193 x 40; a notification prompt appears on first run. Menus: Home, File (Add Scene, Add Automation, Add Room, Add People, Duplicate, Move, Rename…, Export As…), Edit (Edit Home…, Edit Room…, substitutions), View (Home, Automation, Discover, Hide Sidebar), Window, Help (Home Help, About Home…).

## Ours
`apps/home`: the signed-out window and the full menu bar. The button opens System Settings (Apple Account pane).

## Needs a service we do not have
HomeKit (homed, iCloud): accessories, rooms, scenes, automations, the signed-in window with sidebar. Not measured (needs an account).

## Verified
Built and run on the Mac VM, compared with the original by screenshot and accessibility frames; the content block was moved to the original's position after the first comparison.

## Update 2026-12-17
Pictures retaken with the vGPU.
