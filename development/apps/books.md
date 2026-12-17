# Books (apps/books, branch feature/books)

`/System/Applications/Books.app`, `com.apple.iBooksX`. Measured 2026-12-16 on the Mac VM (macOS 26.7.2, software graphics, signed out). Our program is in `apps/books` (see its README). Screenshots of the original (reference only) are in ~/.pear/tmp/apps2/res1 on the laptop of the run, not in a repository.

* Window 1024 x 698 at (128,31), title Home; sidebar (Search, Home, Book Store, Library: All, Want to Read, Finished, Books, Audiobooks, PDFs, My Samples; My Collections: New Collection; account row), Home with Reading Goals; first-run sheet "Welcome to Apple Books".
* Menus: Books, File, Edit, View, Controls, Account, Window, Help.
* Needs: Book Store (online), iCloud library. Local part possible: EPUB / PDF library.

## Ours (2026-12-17)
`apps/books/src/main.m`: AppKit window with the original's frame, a floating sidebar panel, the first-run page, the menu titles read from the original, and the behaviour that needs no service (see the README). Pictures `~/.pear/pics/apps/books-firstrun*` and `books-window*` (Mac VM with the vGPU: translucency visible).

## Verified / not verified
Built, started and drawn on the Mac VM; compared by eye with the original's screenshot and frame, not pixel by pixel. Not compared: behaviour after sign-in, anything online, the original's preference keys, icons.

## Update 2026-12-17 (no fakes)
Sidebar rows are the original's (read from its screenshot; its tree was empty behind the sheet). Book Store, Reading Goals, iCloud library: not implemented. The original shows a second sheet ("Discover New Books", Continue / Not Now) after the first: not implemented. Books and PDFs list real files of the original's library folder and open them with the default application.

## Measured past both sheets (2026-12-17 night, Mac VM, vGPU)
First sheet: Get Started; second: Not Now ("Discover New Books"). Then: window 1024 x 699 at (128,30), title Home; sidebar rows of 32 / headers of 19 as listed above plus an account row (round avatar and the signed-in user's name) at the bottom; Home with shelves "New & Trending", "All-Time Bestsellers" and "Reading Goals" (all Book Store content, online) and a reading-goal ring at the top right. Menus: View has View As, Grid, List, a flat group Sort By / Recent / Title / Author / Manually, Enter Full Screen; Window lists Home. Pictures `books-apple-home`, ours `books-home`.
Ours now: Sort By group added to View, rows of 32; the dump of the menu tree differs only by AppKit-added Window items. Our window came out 1024 x 705 instead of 699 on the VM (the sidebar's content makes it taller; not fixed), the second sheet and the shelves are not done (service), account row shows "Account / Sign in" (the VM's original was signed in).
