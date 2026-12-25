# The I/O Kit registry

Code: `darwinator` `src/ioreg.c` (nodes, planes, matching, OSSerialize), `src/mach_ipc.c` (the `iokit` MIG subsystem,
device.defs 2800..2890), `ioregd/` (the machine's hardware). The client side is Apple's `IOKit.framework` from the dyld
cache.

## What Apple does

* Tree, classes and property names: `ioreg -l`, `-p IOUSB`, `-p IOPower` on macOS 26.7.2 (25G332).
* Paths of a plane start at the first entry below `Root`: `IORegistryEntryFromPath("IOPower:/IOPowerConnection/IOPMrootDomain")`
  works on the Mac although `IORootParent` is the first entry of that plane. `IOService:/` is the platform expert.
* Notifications: xnu `iokit/Kernel/IOUserClient.cpp` (`IOServiceUserNotification`, `IOServiceMessageUserNotification`)
  and `IODispatchCalloutFromCFMessage` of IOKitUser. Message id 53, the notification object as the local port,
  `OSNotificationHeader64` (size, type, 8 words of reference). Types: 100 publish, 101 matched, 102 terminated, 160
  message. A notification fires again only after the client has emptied its iterator.
* Matching: `IOService::passiveMatch` (IOProviderClass / IOClass, IONameMatch, IOPropertyMatch, IORegistryEntryID,
  IOParentMatch); other keys are compared with the properties. `IOUSBDevice` matches `IOUSBHostDevice`.

## The registry of pearOS

* Kernel: platform expert (SMBIOS), IOResources, IOPMrootDomain with IORootParent and IOPowerConnection (IOPower
  plane), network controllers and interfaces, the accelerator, and the system volumes disk3 as darwinator's `statfs`
  presents them.
* `ioregd`: `IOBlockStorageDevice` > `IOBlockStorageDriver` > `IOMedia` (whole) > partition scheme > `IOMedia` from
  GEOM, named `diskN` like the kernel aliases ([BASE.md](BASE.md)), 3 reserved; USB controllers, devices and
  interfaces (also the IOUSB plane); `AppleSmartBattery` from ACPI (nothing without a battery); `AppleDisplay` with
  `IODisplayEDID` from DRM connectors. It rescans on every devd event and every 10 s.

The image builds `ioregd` and starts it.

## Tested

In a VM: Apple's `ioreg` (all four planes, `-l`, `-r -c`); `tests/mac/iokit_notify.c`, built on a Mac and run on both,
for USB storage hot-plug (arrival, `kIOMessageServiceIsTerminated`, termination, for IOUSBHostDevice and IOMedia);
DiskArbitration (`dacheck`) lists every medium; battery with QEMU's ACPI table from `d/darwin/powerd/test`.

## Missing

* User clients of devices (IOUSBLib, IOHIDDevice / HIDManager, SMART), IOHIDEventSystemClient.
* System sleep and wake messages.
* The PCI and ACPI part of the tree.
* USB disks are not nested below their USB interface; they hang below the platform.
* DiskArbitration does not mount external volumes (no filesystem bundles).
* The menu bar battery item was not checked. Displays are not verified on hardware.
* `BSD Major` / `BSD Minor` are what darwinator's `stat` gives for the device node, not the Mac's major 1.
