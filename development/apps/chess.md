# Chess

Source: `apps/chess`. Apple's Chess front end built from Apple's published source, with the Sjeng engine.

## Source and licence

- `upstream/Chess-570.1/` is the tag Chess-570.1 of apple-oss-distributions/Chess, unchanged, under the Apple Sample Code License.
- `upstream/Chess-570.1/sjeng/` is Sjeng 11.2 (GPL), unmodified. `build.sh` builds it into `Resources/sjeng.ChessEngine`, which `MBCEngine` runs as a separate process.
- `engine/` holds an older engine of ours that is no longer built.

## Build

`build.sh` on a Mac. Without Xcode it takes the compiled nibs and `default.metallib` from the system `Chess.app`; that build is for development only. `NOSWIFT=1` builds without `swiftc`, using `bsd/MBCSharePlayStub.m`.

## What works

On a Mac the window, board, pieces, menus and `.game` files are the original's. Saved games are XML property lists with Apple's keys.

On pearOS Chess starts and runs the engine with three patches in `port/`:

- no OpenGL pixel format: use Metal, and guard a nil string in `NSOpenGLView update`;
- no Game Center sheet when `/usr/libexec/pearos` exists (it traps without an account);
- no `MPSImageGaussianBlur` (MPSImage.framework's metallib is missing): unblurred reflection.

## Open

- On pearOS the board view is black, although the drawable holds the correct picture. Presents from a scheduled handler are handled in `Metal` (`tests/presentsched.m` passes), Chess still inserts no frame.
- No FreeBSD build. The open headers lack about 190 names from Metal, MetalKit, ModelIO, GameKit, ScreenCaptureKit, OpenGL and simd; the three nibs exist only as `.xib`; the four `.metal` files would have to be compiled at run time.
- Reopening a saved game, Settings, speech and SharePlay are not tested.
