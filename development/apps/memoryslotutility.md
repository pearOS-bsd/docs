# Memory Slot Utility (apps/memoryslotutility, branch feature/memoryslotutility)

Our `Memory Slot Utility.app` (`com.apple.MemorySlotUtility` 1.5.3, `LSUIElement`).  The original advises on the DIMM slots of the Mac Pro models it knows (tables named K51S, K52S, K71S, K72S in its code).  On any other machine, the Mac VM and pearOS included, it shows one alert and quits.  Ours is that alert.

Observed on the Mac VM (macOS 26.7.2, vGPU boot): caution icon with the application icon over it, bold `Memory Slot Utility`, `Memory Slot Utility is not intended to run on this system.`, one button `Quit`; the alert window is 260 x 218 at 510,151 on a 1280 x 800 screen.  Ours measured the same: 260 x 218 at 510,151 (CGWindowList).

Not done: the DIMM configuration and recommendation panels, Print, the PCIESlotCheck launch-agent path ("running legacy code" string): no machine here has the hardware.  Icon is ours (a memory module); the alert's caution triangle is the system's.

Build: `sh build.sh OUT`; `--selftest`.  CI: build and selftest on a Mac runner.  Pictures: `~/.pear/pics/apps/memoryslotutility-*` (Apple's is the `-apple-` one, full only).
