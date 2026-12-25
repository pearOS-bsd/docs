# Terminal

Source: `apps/terminal` (`vt.c` emulator, `pty.c`, profiles). Bundle id `com.apple.Terminal`.

```sh
sh terminal/build.sh OUTDIR   # macOS
make gnustep                  # FreeBSD
```

Ours has the original's menus, shortcuts and twelve profiles, default "Clear Dark", and reads and writes `com.apple.Terminal` `Window Settings` (colours and fonts are NSKeyedArchiver data). The four services of the original are declared (New Terminal at Folder, New Tab at Folder, Open and Search man Page). Tabs, split panes, find bar, marks, inspector and Services work as described in its README.

Differences: Menlo 12 instead of SF Terminal, so the window is 867 x 452 instead of 877 x 499; no title proxy icon; only alpha, no blur; a two-tab Settings window. Some menu items are disabled.
