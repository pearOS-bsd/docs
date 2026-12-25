# System Information

Source: `apps/systeminformation`. Bundle id `com.apple.SystemProfiler`. Read only.

A 910 x 602 window with report sections Hardware, Network, Software. On a Mac the data comes from `system_profiler -json`. On pearOS native code fills Hardware, Memory, Storage, network interfaces and volumes, Software, Applications and Frameworks; other reports show "No information is available." Save As writes a text report.

```sh
System Information --selftest
```

Key names and value order are approximations. Missing: `.spx` files, printing, Help, icon.
