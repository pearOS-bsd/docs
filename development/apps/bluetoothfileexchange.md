# Bluetooth File Exchange (apps/bluetoothfileexchange)

Original: `com.apple.BluetoothFileExchange` 9.0 (1), measured on the Mac VM, 2026-12-18.

## Measured

The Mac VM has no Bluetooth controller. The app shows one 481 x 165 dialog at (319,417), "Bluetooth Hardware is Off", with Leave Bluetooth Off and Turn Bluetooth On. Menus: Send File..., Browse Device..., Close, Close All, Settings... (disabled).

## Ours

Same dialog and menus. Power state goes through `IOBluetoothPreferenceGetControllerPowerState` and `IOBluetoothPreferenceSetControllerPowerState`. `NSBluetoothAlwaysUsageDescription` must be in the Info.plist or the process crashes at launch.

## Not done

- Send File and Browse Device are not written (no paired device to compare with). Not worked on in the second round (2026-12-18): the Mac VM has no Bluetooth controller, so neither flow can be reached in the original.
- Turn Bluetooth On was not tested.
