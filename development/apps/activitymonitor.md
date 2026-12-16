# Activity Monitor (apps/activitymonitor, branch feature/activitymonitor)

Our `Activity Monitor.app` (`com.apple.ActivityMonitor`).  The first version (4ff0740, another agent) was compared on the Mac VM.  Added on 2026-12-16, **not yet compiled**: the original's full menu tree (File, Edit, View with Columns / Dock Icon / Update Frequency / the process filters / Filter Processes / Quit Process / Clear CPU History) built from `common/MenuSpec.h`; the Columns menu with 27 columns (those without a measurement show 0); View filters (All, My, System, Other Users', Active, Inactive, Windowed; GPU and hierarchical are placeholders) with the window subtitle; update frequency 1 / 2 / 5 s; the Quit Process alert (Quit / Force Quit / Cancel); processes of other users and root listed from `sysctl kern.proc.all` with CPU numbers from `/bin/ps` (setuid), which closes the gap of the first version (256 processes against the original's 478); own icon.

Measured: original window 960 x 640 at 160,60, subtitle `My Processes`, 478 processes and 1,518 threads on the VM; first build of ours showed 256 and 761.

Not done: Inspect panel, Sample Process, Run Spindump, System Diagnostics, Send Signal, Show Deltas, Dock icon options, real network and energy numbers (private APIs), thread counts of processes libproc refuses.
