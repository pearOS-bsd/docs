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
