# Tips (apps/tips, branch feature/tips)

Original: `/System/Applications/Tips.app`, bundle id `com.apple.helpviewer`, 26.7 (527.5.1), SwiftUI + AppKit (links TipsCore, TipsUI, HelpData, WebKit); content is downloaded from Apple. Measured on the Mac VM (macOS 26.7.2, 2026-12-16, accessibility API + screenshot).

## Measured
* Window 908 x 698 at (210,31), toolbar 52 high: Show Sidebar, Previous / Next (one group), Home; the sidebar is collapsed at first.
* Home page: heading "Need help? Find answers here." (485 x 43), search field 535 x 36 ("Take a screenshot" or "Text size"), user guide card 275 x 260, three featured topics (522 x 258 area), "Tips" collection cards 216 x 178 (three), "See All" link, category buttons row, user guide grids.
* Menus: Tips (About, Services, Hide, Quit and Keep Windows), File (Print…, Close, Close All), Edit (Find > Help Search, Find…, AutoFill ...), View (Show Sidebar, Enter Full Screen), Window (AppKit's standard set), Help (Mac User Guide, What's New in macOS).

## Ours
`apps/tips/src/main.m` (Objective-C, AppKit). Same window frame, toolbar, home page geometry, menu titles; pages for collections and tips with history. Our own texts and SF Symbols instead of Apple's tips and artwork; "Mac User Guide" is "pearOS User Guide".

## Does not work / needs a service
Apple's tip and user guide catalog (online, Apple artwork), Help Search over the real guides, categories row, user guide grids, other languages. No preference keys decoded.

## Verified
Built and run on the Mac VM; compared by screenshot and accessibility frames (pictures `~/.pear/pics/apps/tips-*`). The VM ran with software graphics: translucency not compared.

## Update 2026-12-17
Added the "See All" link and the user guide categories row (Productivity ... Utilities, buttons only: the guides are an online service). Pictures retaken with the vGPU.

## Update 2026-12-17 (no fakes)
The invented collections, guide card, featured rows and tip pages are removed. What is shown is the original's real frame, toolbar, heading, and a search field plus category buttons that are DISABLED (not implemented): Apple's tips and user guides are an online service. Apple's own offline state was not measured (no root in the VM to cut the network: `sudo` needs a password), so the "Not implemented" line is our wording.
