# Bluetooth File Exchange

Source: `apps/bluetoothfileexchange`. Original `com.apple.BluetoothFileExchange` 9.0.

With no Bluetooth controller the original shows a 481 x 165 dialog "Bluetooth Hardware is Off" with Leave Bluetooth Off and Turn Bluetooth On. Ours has the same dialog and menus. Power state uses `IOBluetoothPreferenceGetControllerPowerState` and `...SetControllerPowerState`. `NSBluetoothAlwaysUsageDescription` must be in the `Info.plist` or the program crashes at launch.

Missing: Send File and Browse Device. Turn Bluetooth On is not tested.
