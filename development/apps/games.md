# Games / Pames (apps/games, branch feature/games)

Original: `/System/Applications/Games.app`, `com.apple.games` 1.0 (1), SwiftUI + AppKit. Name on pearOS: **Pames** (the bundle id stays). Measured 2026-12-16/17 on the Mac VM.

## Measured
* Dark window 1200 x 699 at (40,30). First run: a sheet of 800 x 600 at (240,82) with the app icon, a welcome heading, three feature rows (icon, bold title, one line), a privacy note with a link and a red Continue button (154 x 40 at 866,622). After Continue, with no account signed in: the same sheet with "Sign In to Game Center", one line of text and a "Continue with Apple Account" button (208 x 40). No games, friends or scores are shown.
* Menus: Games (About, Settings…, Services, Hide, Quit), Edit (all dimmed), View (Enter Full Screen, dimmed), Window, Help. No File menu.
* Defaults domain does not exist before the first run; the app keeps a TipKit store in `~/Library/Application Support/com.apple.games`.

## Ours
Both sheets at the same frames and positions; the wording of the privacy note and of the sign-in sheet is ours (it names no Apple service). Continue sets `WelcomeShown`. The sign-in button is dimmed: there is no account or Game Center service. Menus from the original's tree.

## Not done
Everything behind the sign-in (Home, Friends, Library, Arcade, achievements). Settings window.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); welcome and sign-in sheets compared by screenshot.
