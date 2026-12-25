# Activity Monitor

Source: `apps/activitymonitor`. Bundle id `com.apple.ActivityMonitor`.

The original's window is 960 x 640 at (160,60) with the subtitle "My Processes".

Ours has the original's menu tree, a Columns menu with 27 columns (columns without data show 0), the View filters (GPU and hierarchical views are placeholders), update intervals of 1, 2 and 5 seconds and the Quit Process alert. It lists all processes with `sysctl kern.proc.all` and takes CPU figures from `/bin/ps`. On pearOS the process list is empty.

Missing: Inspect, Sample Process, Run Spindump, System Diagnostics, Send Signal, Show Deltas, Dock icon options, network and energy figures, thread counts of processes that libproc refuses.
