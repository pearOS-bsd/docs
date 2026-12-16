# Chess (apps/chess, branch feature/chess, merged to main)

Bundle id `com.apple.Chess`, version 3.18 (the original's, so LaunchServices accepts the id). Objective-C on the Mac's AppKit; the rules and the search are our own C code (`src/engine.c`, not derived from gnuchess or any GPL program).

## Measured on the original (Mac VM, macOS 26.7.2, 2026-12-16/17)
* Window 971 x 699, saved as `NSWindow Frame MBCMainWindowFrame`; settings window 705 x 307 (`MBCPrefWindowFrame`); title `Game 1 | <user> - Computer   (White to Move)`; 3D board with a grey room, wooden pieces.
* Menus: Chess (About, Settings… Cmd-,, Services, Hide…, Quit), Game (New…, Open…, Open Recent, Close, Close All, Save…, Save As…, Duplicate, Rename…, Move To…, Share, Record Game), Edit (standard), Moves (Take Back Move, Show Hint Cmd-], Show Last Move Cmd-[, Game Log Cmd-L), Window (standard), Help. Document-based (`NSDocument`), file type `com.apple.chess.game`, extension `game`, OS type `cfen`.
* Preferences/defaults seen: `White`, `Black`, `Event`, `Result`, `StartDate`, `StartTime`, `City`, `Country`, window frames; links ScreenCaptureKit, MetalKit, GameKit (Game Center), OpenGL.
* Pictures: `chess-apple-full.png` (Apple's, reference only).

## What ours does (verified on the Mac VM)
Builds and runs. Same window size (971 x 699, as AX reports), same menu titles and key equivalents for the items we have, same title format. Human plays White by dragging or clicking; legal moves only (castling, en passant, promotion to queen automatically), check/checkmate/stalemate/fifty-move/insufficient-material messages; the engine answers (test hook `CHESS_TEST_MOVES=e2e4` showed 1...Nc6 with the last-move highlight); Take Back, Show Hint, Show Last Move, Move Now, five skill levels (search depth 1 to 5) in a Settings window, New as Black, two-player mode. The rules engine passes the published perft counts (start position depth 4, Kiwipete, positions 3 to 5; `test/perft.c`, run on Linux) and finds mate in one.
Pictures: `chess-game.png` (site), `chess-game-full.png`.

## Differences / not done
* Our board is flat 2D with drawn silhouettes; the original is a 3D scene (OpenGL/Metal) with textured wooden pieces and a grey room. Pieces are ours, not Apple's artwork.
* Not document-based: one game per window; the `.game` file is a plist (`Moves`, `HumanSide`, `Level`) of our own, NOT Apple's `.game` format (not decoded; `cfen` = probably a FEN-based format: open item). Open Recent, Duplicate, Rename, Share, Record Game are not functional; Game Log copies the move list; no spoken moves, no Game Center, no voice commands, no Edit-menu actions.
* Engine strength is unmeasured (material + piece-square tables, alpha-beta with a small quiescence search).
* CI: build-only workflow, waits for a hosted macOS runner (the workflow also runs the perft test there).
