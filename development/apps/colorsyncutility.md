# ColorPink Utility (ColorSync Utility)

Source: `apps/colorsyncutility`. Original `com.apple.ColorSyncUtility` 12.2.0.

The original's window "Profile First Aid" is 590 x 488 with a toolbar Profile First Aid, Profiles, Devices, Filters, Calculator, and Repair and Verify buttons.

Ours has the window and first page. Verify runs `ColorSyncProfileVerify` on every installed profile. Profiles and Devices list what `ColorSyncIterateInstalledProfiles` and `ColorSyncIterateDeviceProfiles` return; Filters lists the `.qfilter` files. Repair is dimmed.

macOS refuses to open a third-party bundle with the id `com.apple.ColorSyncUtility` (error -10664). To run it on a Mac, build with `APP_ID=com.pearos.colorpinkutility`.

Missing: the real layout of the other pages, profile editing, the Calculator.
