# Audio MIDI Setup (apps/audiomidisetup, branch feature/audiomidisetup)

Our `Audio MIDI Setup.app` (`com.apple.audio.AudioMIDISetup`, 3.8).  Objective-C, ARC, AppKit, Core Audio and Core MIDI (public API).  Build: `sh audiomidisetup/build.sh OUTDIR` (macOS, CI workflow `audiomidisetup`).  Compared with Apple's on the Mac VM (macOS 26.7.2, vGPU, no audio device in the VM) on 2026-12-17.

## What the original is (measured)

* Menus Audio MIDI Setup, Edit, View, Window, Help (titles and keys from the MainMenu nib and System Events): Settings... (Cmd-,), View > Hide/Show Toolbar (Opt-Cmd-T), Customize Toolbar, Window > Show/Hide Audio Devices (Cmd-1), MIDI Studio (Cmd-2), Network Device Browser (Cmd-3), Close, Minimize, Zoom, Bring All to Front.  The titles toggle Show/Hide with the window.
* Audio Devices window: 800 x 699 at (240,30), a split view with a glass sidebar (outline "Audio Device List", 257 wide, + - and a gear menu at its foot), title "Audio Devices" beside it and a round Help button in the toolbar.  With no device the list and the right pane are empty.
* Cmd-2 opens MIDI Studio (760 wide, tiles of devices: "IAC Driver", "UMP Network"); Cmd-3 opens "Network Device Browser" (580 x ~337: sort popup, columns Device, Configuration, Manufacturer, Model, footer "No AVB devices detected on your network").

## What ours does

* Same menus, titles, keys, Show/Hide toggling, no automatic tabs; Audio Devices at 800 x 699 at the same place, sidebar split view, help button, same empty state.  Devices come from Core Audio (`kAudioHardwarePropertyDevices`): sidebar rows with name and "N ins / M outs" and the default marks; the right pane shows name, a Format popup of the nominal sample rates (sets the rate), Input/Output switch and a channel table with real volume sliders, dB and mute (Core Audio properties).  Not seen with a real device (the VM has none), so that layout is our own.
* MIDI Studio draws one tile per Core MIDI device (here one "Network" device); Network Device Browser has the columns and the empty text (no AVB discovery exists, so the table is always empty).

## Not done (disabled, not faked)

* Settings; the "+" and "-" buttons and the gear menu (Create Aggregate / Multi-Output device, MIDI network), Configure Speakers, clock source, source, hardware rate converter, bit depth; MIDI Studio toolbar, device configuration, MIDI test, Bluetooth; the Customize Toolbar items; defaults keys of the original were not read.
* The channel layout of the right pane compared with the original with a real device: not possible on this VM.
* Pictures `audiomidisetup-network-browser.png` is from an earlier build of the window (before final rebuild).
