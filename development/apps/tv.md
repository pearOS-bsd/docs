# TV (apps/tv, branch feature/tv)

`/System/Applications/TV.app`, `com.apple.TV` 1.6.6. Measured 2026-12-16 on the Mac VM (macOS 26.7.2, software graphics, signed out). Our program is in `apps/tv` (see its README). Screenshots of the original (reference only) are in ~/.pear/tmp/apps2/res1 on the laptop of the run, not in a repository.

* Window 1151 x 628 at (64,55), title TV; sidebar (Search, Home, Apple TV, MLS, Store; Library: Recently Added, Movies, TV Shows, Family Sharing; account row); first-run sheet "Welcome to TV" (Continue).
* Menus: TV, File, Edit, Actions, View, Controls, Account, Window, Help.
* Needs: Apple TV service (online, FairPlay). Local library of movies possible.

## Ours (2026-12-17)
`apps/tv/src/main.m`: AppKit window with the original's frame, a floating sidebar panel, the first-run page, the menu titles read from the original, and the behaviour that needs no service (see the README). Pictures `~/.pear/pics/apps/tv-firstrun*` and `tv-window*` (Mac VM with the vGPU: translucency visible).

## Verified / not verified
Built, started and drawn on the Mac VM; compared by eye with the original's screenshot and frame, not pixel by pixel. Not compared: behaviour after sign-in, anything online, the original's preference keys, icons.

## Update 2026-12-17 (no fakes)
Sidebar rows are the original's except Apple TV and MLS (Apple's channel services, left out on purpose). Home content, store and playback: not implemented. Movies lists real files of ~/Movies and opens them with the default application.

## Measured past the first-run page (2026-12-17 night, Mac VM, vGPU)
The first-run sheet did not appear this time (the original opened straight on Apple TV). Window 1151 x 629 at (64,54), title "TV" (static); sidebar: Search, Home, Apple TV (blue pill, round logo), MLS (round logo), Store; Library: Recently Added, Movies, TV Shows, Family Sharing; footer "Apple Account / Sign in". Content: a hero with title art, "Accept Free Trial" and a plus button, page dots, shelves ("Watch with Romanian Subtitles"...), all service content. Menus: Window has TV and Activity; strings "Create iPod or iPhone Version", "Create iPad or Apple TV Version". Pictures `tv-apple-home`, ours `tv-home`.
Ours now: footer "Apple Account / Sign in", window title TV, rows of 32, the menu strings and Window items. Apple TV and MLS rows are still left out on purpose (Apple services: they would lead nowhere); content and playback are not done.
