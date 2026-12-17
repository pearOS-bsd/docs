# App Store / Pear Store (apps/appstore, branch feature/appstore)

Original: `/System/Applications/App Store.app`, `com.apple.AppStore` 3.0 (1011.6.3.1.1), SwiftUI + AppKit. Name on pearOS: **Pear Store**. Measured 2026-12-17 on the Mac VM (the VM was online and signed in).

## Measured
* Window 1138 x 699 at (70,30): sidebar panel 220 wide (search field, Discover, Arcade, Create, Work, Play, Develop, Categories, Updates, the account row with avatar and name) and the page on the right (Discover: editorial stories and award cards from Apple's service). Menus: App Store, Edit, Store, Window, Help.
* The offline state could not be measured: removing the default route did not change the already loaded pages, and the probe's click landed on another app's sign-in dialog.

## Ours
Window, sidebar and its rows at the measured frames, page title on the right with a line saying there is no store service, the account row dimmed ("Sign In"). Menus from the original's tree. Nothing is invented: no apps, stories, ratings.

## Not done
All store content, downloads, purchases, Updates (the one page that could be real, from the packages of this system), the account.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); layout compared by screenshot.
