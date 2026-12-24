# The I/O Kit registry (darwinator + ioregd)

Code: `darwinator` `src/ioreg.c` (nodes, planes, matching, OSSerialize), `src/mach_ipc.c` (the `iokit` MIG subsystem, device.defs 2800..2890),
`ioregd/` (the machine's hardware).  The client side is Apple's `IOKit.framework` from the dyld cache.

## What Apple does, and the evidence

* Tree, classes and property names: `ioreg -l`, `-p IOUSB`, `-p IOPower` on macOS 26.7.2 (25G332).
* Paths of a plane start at the first entry below `Root`: `IORegistryEntryFromPath("IOPower:/IOPowerConnection/IOPMrootDomain")` works on the Mac
  although `IORootParent` is the first entry of that plane; `IOService:/` is the platform expert.
* Notifications: xnu `iokit/Kernel/IOUserClient.cpp` (`IOServiceUserNotification`, `IOServiceMessageUserNotification`) and
  `IODispatchCalloutFromCFMessage` of IOKitUser: message id 53, the notification object as the local port, `OSNotificationHeader64`
  (size, type, 8 words of reference); types 100 publish, 101 matched, 102 terminated, 160 message.  A notification fires again only after the
  client emptied its iterator.
* Matching: `IOService::passiveMatch` (IOProviderClass / IOClass, IONameMatch, IOPropertyMatch, IORegistryEntryID, IOParentMatch), other keys
  compared with the properties; `IOUSBDevice` matches `IOUSBHostDevice`.

## The registry of pearOS

* Kernel: platform expert (SMBIOS), IOResources, IOPMrootDomain with IORootParent and IOPowerConnection (IOPower plane), network controllers and
  interfaces, the accelerator, the system volumes disk3 as darwinator's `statfs` presents them.
* `ioregd`: `IOBlockStorageDevice` > `IOBlockStorageDriver` > `IOMedia` (whole) > partition scheme > `IOMedia` from GEOM, names `diskN` as the
  kernel aliases of pearOS (BASE.md), 3 reserved; USB controllers, devices and interfaces (also the IOUSB plane); `AppleSmartBattery` from ACPI
  (nothing on a machine without a battery); `AppleDisplay` with `IODisplayEDID` from DRM connectors.  Rescan on every devd event and every 10 s.

## Verified (private 4 GB VM, dv26.iso + the new module, 2026-12-24)

Apple's `ioreg` (all four planes, `-l`, `-r -c`); `tests/mac/iokit_notify.c`, built on a Mac and run on both, for USB storage hot-plug (arrival,
`kIOMessageServiceIsTerminated`, termination, for IOUSBHostDevice and IOMedia); DiskArbitration (`dacheck`) lists every medium; battery with
QEMU's ACPI table of `d/darwin/powerd/test`; desktop and menu bar come up.

## Not done

User clients of devices (IOUSBLib, IOHIDDevice / HIDManager, SMART), IOHIDEventSystemClient, system sleep and wake messages, PCI / ACPI part of the
tree, USB disks nested below their USB interface (they hang below the platform), mounting of external volumes by DiskArbitration (no filesystem
bundles), the battery item of the menu bar (not checked), displays not verified on hardware (the VM of the test has no DRM EDID), no built ISO.
`BSD Major` / `BSD Minor` are what darwinator's `stat` gives for the device node, not a Mac's major 1.
