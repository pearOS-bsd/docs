# Audio MIDI Setup

Source: `apps/audiomidisetup`. Bundle id `com.apple.audio.AudioMIDISetup`. Public AppKit, Core Audio and Core MIDI.

## The original

- Menus Audio MIDI Setup, Edit, View, Window, Help. Window has Audio Devices (Cmd-1), MIDI Studio (Cmd-2), Network Device Browser (Cmd-3).
- Audio Devices: 800 x 699, a 257 point sidebar with + , - and a gear menu, a Help button.
- MIDI Studio: tiles of devices ("IAC Driver", "UMP Network").
- Network Device Browser: 580 x 337 with columns Device, Configuration, Manufacturer, Model.

## Ours

Same menus and windows. Devices come from `kAudioHardwarePropertyDevices`; the right pane has a sample rate pop-up, an Input/Output switch and channel volume and mute. MIDI Studio draws one tile per Core MIDI device. The device browser is always empty because there is no AVB discovery. The device pane layout is our own: the Mac VM has no audio device to compare with.

Missing: Settings, aggregate and multi-output devices, speaker configuration, clock source, bit depth, MIDI configuration and test, Bluetooth.
