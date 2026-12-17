# Chess (apps/chess, merged to apps main)

Apple's own Chess front end, built from Apple's published source, with our own engine. The earlier flat 2D board of ours is gone.

## Source and licence
* `apps/chess/upstream/Chess-570.1/`: tag Chess-570.1 (2025-12-01) of github.com/apple-oss-distributions/Chess, unchanged, with `PROVENANCE.md`. Licence is the **Apple Sample Code License** (permissive, notice kept), not APSL 2.0 as assumed in the order; files from glChess are covered by it too.
* Apple's engine is **Sjeng, GPL**: its directory `sjeng/` is NOT in the repository, not built, not copied. `Resources/Chess.txt` (the GPL text Apple ships) is in upstream/ but is not put into our bundle.
* `apps/chess/engine/`: our engine written from scratch (`engine.c` rules and search, `pearengine.c` the text protocol Apple's `MBCEngine` speaks: xboard, confirm_moves, new, force, go, setboard, sd, remove, undo, "Legal move:", "move e7e5", "1-0 {...}"). `port/0001-own-engine.patch` (one line) makes `MBCEngine` start `pearengine` instead of `sjeng`. Rules checked with perft (`test/perft.c`). Crazyhouse, Suicide and Losers variants are not supported by our engine.
* `build.sh`: copies upstream, applies `port/`, lex (-R), Swift (SharePlay), Objective-C++ with the project's own ARC flags (parallel), our engine, resources flattened like Xcode's copy phase. With Xcode: ibtool compiles the published xibs and `metal` the shaders. On the Mac VM (Command Line Tools only) the build falls back to Apple's compiled nibs and `default.metallib` from the system Chess.app: a DEVELOPMENT shortcut, not shippable; ibtool/metal on a hosted macOS runner remove it.

## Verified on the Mac VM (macOS 26.7.2, 2026-12-17)
* Builds and runs. The window is Apple's own: 971 x 699, title "Game 1 | <user> - Computer   (White to Move)", same 3D wooden board, pieces, camera, shadows; screenshots of ours and Apple's at the start look the same (`chess-3d-start-full.png`, `chess-apple-full.png`).
* Moves: clicking e2 and e4 played 1.e4, our engine answered 1...Nf6 with the move animation (`chess-3d-e4.png`, `-full`); title shows "Edited". The engine process `pearengine.ChessEngine` is a child of Chess.
* Menus are Apple's nib: Chess, Game, Edit, Moves, Window, Help; Game = New…, Open…, Open Recent, Close, Close All, Save…, Save As…, Duplicate, Rename…, Move To…, Share (same as the real Chess).
* Save: Cmd-S wrote `pearsave.game`, an XML property list with Apple's keys (Position FEN, Moves, White, Black, WhiteType human, BlackType program, Variant normal, MBCPieceStyle Wood, MBCSearchTime, MBCSpeakMoves ...): it is Apple's own `.game` writer (MBCDocument), so the format is Apple's.

## Not verified / differences
* Reopening a saved game and the rest of the Game menu (Duplicate, Rename, Move To, Share) were not exercised; Settings (board/piece styles, speech) were not opened. Opening on the VM showed the Open dialog (`open-dialog-full.png`, not committed).
* The Game Center sign-in sheet that Apple's front end raises appeared in our build at first start (it asks for an Apple Account); dismissing it with Cancel allowed play. The real Chess did not show it in the retake.
* Speech, SharePlay (disabled in the log), Game Center and the help book are Apple's code paths not tested here; no Chess help book. Engine strength is unmeasured (depth up to the Settings time slider, 4 s cap); it is far weaker than Sjeng.
* Not run on pearOS: the front end needs Metal, GameKit, ScreenCaptureKit and Swift concurrency.
* CI: build-only workflow, waits for a hosted macOS runner.
