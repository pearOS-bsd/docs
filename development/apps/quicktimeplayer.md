# PickTime Player (QuickTime Player)

Source: `apps/quicktimeplayer`. Bundle id `com.apple.QuickTimePlayerX`, version 10.5. AppKit with AVKit.

With a 1280 x 800 movie the original's window is 1120 x 699 with AVKit's floating controller. Ours uses the same `AVPlayerView` and menus. It opens movies and audio, Open Location, Open Recent, Trim, Float on Top, Actual Size and Export As (4K, 1080p, 720p, 480p, audio only).

Missing: recording, saving, duplicating, sharing, clip editing, playback speed, subtitles, chapters, inspector, the title bar document button.

It does not run on pearOS: there is no AVFoundation or AVKit. When the original is installed too, `open -n "App" file` may reach the original; use `--args`.
