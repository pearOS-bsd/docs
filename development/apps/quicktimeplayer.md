# PickTime Player (apps/quicktimeplayer, branch feature/quicktimeplayer, merged to main)

Our QuickTime Player: bundle id `com.apple.QuickTimePlayerX`, executable `QuickTime Player`, version 10.5 (1252.3). SwiftUI+AppKit in the original (1.6 MB, 8 private frameworks, 6 mach names); ours is plain AppKit with AVKit.

## Measured on the original (Mac VM)
Menus: QuickTime Player (About, Services, Hide…, Quit), File (New Movie/Audio/Screen Recording, Open File…, Open Location…, Open Image Sequence…, Open Recent, Close, Close All, Save…, Save As…, Duplicate, Rename…, Move To…, Export As, Share), Edit (Undo…, Rotate Left/Right, Flip, Clip Alignment, Split Clip, Add Clip to End/Beginning, Remove Audio/Video, Trim…), View (Enter Full Screen, Float on Top, Actual Size, Zoom to Fit/In/Out, Playback Speed, Audio, Languages, Subtitles, Time Display, chapters, Show Clips, Show Audio Track, Loop, Spatial Video), Window (standard plus Natural Size, Fit to Screen, Fill Screen, Panoramic, Increase/Decrease Size, Show Movie Inspector, Show Export Progress), Help. Full dump: `~/.pear/research/apps-media/measure-sw-1/QuickTimePlayer.ax.txt`. It started with the Open panel. Picture: `quicktimeplayer-apple-full.png` (reference only).

## What ours does (verified on the Mac VM)
Builds and runs on macOS 26.7.2. `open -a` with a movie opens a window sized to the movie (scaled to fit the screen) that plays at once with AVKit's floating controller (a 3 s screen recording `.mov` made with `screencapture -V` played); audio files get a short window. File: Open File…, Open Location…, Open Recent (NSDocumentController list), Close, Close All, Export As… (passthrough to `.mov`); Edit: Trim… (AVPlayerView trimming UI); View: Float on Top, Actual Size, Full Screen. Document types `public.movie`, `public.audio`.
Pictures: `quicktimeplayer-movie.png` (site), `-full`.

## Differences / not done
* Recordings (movie, audio, screen) are stubs with an alert: there is no camera, microphone or screen-capture daemon on pearOS. Image sequences, Save/Save As/Duplicate/Rename/Move To, Share, Split Clip, rotate/flip, clip editing, chapters, spatial video, inspector are not done (menu items absent or disabled).
* Our window shows the title bar hidden and relies on AVKit's controller; not pixel-compared against the original's playback window (the original was only seen at its start).
* Playback was verified only on macOS: pearOS has no AVFoundation/AVKit yet, so this program does not run on pearOS (the Mach-O is built on the Mac and the ISO does not include apps).
* CI: build-only, waits for a hosted macOS runner.
