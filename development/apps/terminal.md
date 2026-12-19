# Terminal (apps/terminal, branch feature/terminal)

Our `Terminal.app` (`com.apple.Terminal`, generic name).  Objective-C, MRC, public AppKit; the VT100/xterm emulator (`vt.c`), the pty (`pty.c`) and the profiles were written earlier in `apps/terminal` (see its README); this pass checked it against Apple's Terminal on the Mac VM (macOS 26.7.2, 2026-12-17) and brought the menus, the default profile and the preferences in line.  Build: `sh terminal/build.sh OUTDIR` (macOS, CI workflow `terminal`) or `make gnustep` (FreeBSD, not re-run in this pass).

## What the original is (measured on the Mac VM)

* Menu bar Terminal, Shell, Edit, View, Window, Help (no Marks menu: Marks, Bookmarks and Navigate are submenus of Edit).  Titles, order, separators, key equivalents and enabled states were read with System Events (`menudump2.js`, kept in `~/.pear/tmp/batch`; full dump of the original in `~/.pear/tmp/batch/out/apple-terminal-menus-full.txt`).
* A new window is 120 x 30 in the profile "Clear Dark" (default on this Mac: `Default Window Settings` and `Startup Window Settings` = `Clear Dark`), window 877 x 499 at (257,154) on a 1280 x 800 screen (content 877 x 467), title "alex -- -zsh -- 120x30", the shell starts in the home folder.
* Preferences domain `com.apple.Terminal`: `Window Settings` holds one dictionary per profile; colours are NSKeyedArchiver data of an NSColor, fonts archived NSFont, plus `columnCount`, `rowCount`, `BackgroundBlur`, ...  Window frames are `NSWindow Frame TTWindow ...`.

## What ours does now

* The menus match the original title for title (checked by diffing both dumps: only enabled states differ, see below): Shell (New Window / New Tab submenus with "with Profile - Clear Dark", Same Command, the twelve profiles; New Command, New Remote Connection, Open, Close Window, Close All, Use Settings as Default, Export Settings, Export Text, Show Inspector, Edit Title, Edit Background Color, Reset, Hard Reset, Print), Edit (Copy Special, Paste Escaped, Marks, Bookmarks, Navigate, Clear to ..., Find submenu, Show Colors, Use Option as Meta Key, Num Lock, AutoFill, Dictation, Emoji), View, Window, Help; US spelling.  The keys of the arrow, Home/End/Page keys and Return items are inferred from the original's key character (blank in the dump) and its modifiers, not read directly.
* Shell in the home folder; default profile Clear Dark; the twelve profiles are the original's.
* Preferences: colours are now read as the original's archived NSColor data (an earlier build of ours crashed at launch on the real `com.apple.Terminal` preferences because it expected arrays of numbers) and written back the same way, merged into the existing profile dictionary so the original's other keys survive; `Default Window Settings` and `Startup Window Settings` are both written.
* Tabs, split panes, find bar, marks, bookmarks, inspector, settings window, Services, secure keyboard entry: as in the earlier version (README).

## Verified (Mac VM, vGPU, snapshot VM, 2026-12-17)

* Builds with clang on macOS 26.7.2 (`build.sh`), launches, shows a login zsh (picture `terminal-window.png`).
* The menu dump of ours against Apple's: identical titles, order and shortcuts in all six menus; ours has the extra "Quit and Keep Windows" duplicate fixed afterwards (not re-run).

## Not the same / not done

* Window size: ours 867 x 452 against 877 x 499 (we use Menlo 12 where the original uses its private SFMonoTerminal face, and our insets and line height differ); title has no folder proxy icon; window frame is not stored under Apple's `NSWindow Frame TTWindow` key; translucency/blur of Clear Dark is only the alpha of the background.
* Menu items disabled because the action does not exist: New Window/Tab with Same Command, New Remote Connection, Close All, Export Settings, Select Between Marks, Mark Line and Send Return, Select to Previous/Next Mark/Bookmark, Insert Bookmark with Name, Clear to Previous Bookmark, Fill Screen, Find > Select All / in Selection / Jump to Selection, Num Lock, Show All Tabs, Show/Hide Alternate Screen, Quit and Keep Windows, Open man Page for Selection, Move & Resize, Full Screen Tile, Window Groups, Fill, Zoom All, Minimize All, Move Tab to New Window, Merge All Windows, Return to Default Size.  Enabled states differ in a few places (Copy and Paste items are enabled without a selection in ours).
* Settings window layout of the original (tabs General, Profiles, Window Groups, Encodings, Advanced, with the Text/Window/Tab/Shell/Keyboard/Advanced panes) is not copied; ours is the earlier two-tab window.
* Not run on FreeBSD in this pass; no CI result of the new workflow yet when this was written.

## Services (NSServices)
Info.plist of the application declares the four services of the original (read from the Mac's own bundle): New Terminal at Folder, New Terminal Tab at Folder (same NSMessage newTerminalAtFolder, NSUserData "New Tab"), Open man Page in Terminal (openManPage), Search man Page Index in Terminal (searchManPages).  The handlers are `-name:userData:error:` of the application object (NSApp servicesProvider): a folder (or the folder of a file) gives a new window or tab whose shell starts there (TERMINAL_CWD, pty.c); the man services write a small script and run it in a new window (man TEXT / man -k TEXT, then the shell).  pbs lists them (ISO 45 e2e s37 lacked them).  Not yet compiled or run (branch feat/nsservices of apps).
