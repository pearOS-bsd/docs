# Disk Utility

Source: `apps/diskutility/src/main.m`. Bundle id `com.apple.DiskUtility`.

The program is read only by design. It never formats, partitions, restores, repairs, mounts, unmounts or ejects. First Aid, Partition, Erase, Restore and Mount are present and disabled.

It shows a sidebar (Internal, External, Disk Images), details of the selected disk, View (volumes or all devices) and Get Info. Data comes from `diskutil list -plist` and `diskutil info -plist` on a Mac, and from `statfs(2)` on pearOS.

```sh
Disk Utility --selftest
```

Missing: everything that writes, the container hierarchy, Apple's artwork, the Images menu, Settings. Shortcuts are guesses.
