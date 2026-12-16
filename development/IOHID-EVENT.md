# IOHIDEvent: the event object of IOKit's HID system (keyboard and trackpad as Mac programs see them)

Repo: `IOKit` (`src/hid/IOHIDEvent.c`, `tests/hid/`, `tools/hid/`), branch `iohid-event`, CI `.github/workflows/iohid-event.yml`.
Goal (owner, 2026-12-15): ours can take the place of Apple's on the Mac VM and nobody notices.

## Why this slice

Keyboard and trackpad reach a Mac program as `IOHIDEvent` objects (`IOHIDEventCreateKeyboardEvent`, pointer / scroll / digitizer / gesture events).  IOKit.framework exports 574 `IOHID*` functions.  The open source (IOKitUser `hid.subproj`) has IOHIDDevice, IOHIDManager, IOHIDQueue, IOHIDElement, IOHIDValue, IOHIDTransaction, IOHIDUserDevice; it has NOT the event object (`IOHIDEvent.c` is a 22 line stub in every release, the header `IOHIDEvent.h` is empty), nor the event system client / service client / session (empty files).  The generated struct headers of IOHIDFamily (`IOHIDEventStructDefs.h` ...) were removed from the open source in 2023.  So the event object is written from observation, which is what this slice does.

## Inventory (exports of IOKit.framework, macOS 26.7.2 x86_64h, extracted from the dyld cache)

| group | exports | state |
|---|---|---|
| `IOHIDEvent*` object (create, fields, tree, serialisation) | 141 | **105 implemented** (74 %), see below |
| `IOHIDEventSystemClient*`, `IOHIDServiceClient*`, `IOHIDSession*`, `IOHIDEventSystem*`, `IOHIDEventQueue*` | about 170 | not done (needs the `com.apple.iohideventsystem` server, today `IOKit/hid-stub`) |
| IOHIDDevice / Manager / Queue / Element / Value / Transaction / UserDevice | about 190 | not done here (Apple open source in `IOKit/upstream/IOKitUser`; needs the IOKit user client on darwinator) |
| all `IOHID*` | 574 | 105 (18 %) |
| all IOKit.framework | 2185 | 105 (4.8 %) |

Implemented (105 of Apple's 141, plus the private 5 argument constructor `_IOHIDEventCreate` = symbol `__IOHIDEventCreate`): `IOHIDEventGetTypeID`, `IOHIDEventCreate`, `_IOHIDEventCreate` (`__IOHIDEventCreate`), `CreateCopy`, `CreateData`, `CreateWithData`, `CreateWithBytes`, `ReadBytes`, `GetDataLength`, `GetType`, `GetTypeString`, `IOHIDEventTypeGetName`, `Get/SetTimeStamp`, `Get/SetSenderID` (propagates to children), `Get/SetEventFlags`, `Get/SetPhase`, `Get/SetScrollMomentum`, `IsAbsolute`, `IsRepeat`, `SetRepeat`, `GetChildren`, `GetParent`, `AppendEvent`, `RemoveEvent`, `GetEvent`, `GetEventWithOptions`, `ConformsTo`, `ConformsToWithOptions`, `Get/Set` `Integer`/`Float`/`Double`/`UInt64` `Value` and `ValueWithOptions` (field table of all 44 types), `GetDataValue(+WithOptions)`, `GetVendorDefinedData`, `Get/Set` `Integer`/`Float`/`Double`/`UInt64` `Multiple(+WithOptions)`, `Get/SetAttributeData`, `GetAttributeDataLength/Ptr`, `CreateArrayOfEventsWithType`, `GetTimeStampType`, `Get/SetTimeStampOfType`, `GetLatency`, `Get/SetPosition(+WithOptions)`, creators: Keyboard, Button, Mouse, RelativePointer, Scroll, Translation, Rotation, Scale, Velocity, Collection, CollectionWithUsage, LED, VendorDefined, Unicode, UnicodeWithQuality, Digitizer, DigitizerFinger, DigitizerFingerWithQuality, Swipe, DockSwipe, NavigationSwipe, FluidTouchGesture, BoundaryScroll, GenericGesture, SymbolicHotKey, Force, Progress.

Not implemented (36): the sensor creators (Accelerometer(+WithType), Gyro(+WithType), Compass(+WithType), AmbientLightSensor, Proximity x3, AtmosphericPressure, Orientation / PolarOrientation / QuaternionOrientation / DeviceOrientationWithUsage, MotionActivity, MotionGesture, Biometric, Brightness, HeartRate, GameController, TouchSensitiveButton(+WithRadius), ForceStage, ZoomToggle), `DigitizerStylus*`, `ButtonEventWithPressure` (the Mac's argument order is not the one of its internal callee: tried, bytes differ), `GetPolicy` (the first branch of the decompile is known, the cold paths are not), `CopyDescription`, the `*Internal` variants, `NeedsUngroupForLegacy`, and the `IOHIDEventServer*` group.  `GetLatency`, `GetTimeStampOfType` and the continuous time stamp conversion are written from the decompile and only checked for their deterministic parts (the clock is not).  A stub is not an implementation: none of these is present, so a program that needs one fails to link or load instead of getting a wrong answer.

## Evidence (what Apple does)

- Field layout: `tests/hid/probe-layout.c` runs against Apple's IOKit on the Mac VM (and on the macOS runner).  For each of 44 types and 48 field indexes it writes -1, 0.5 and 1 and records which bytes of the serialised event change.  `tools/hid/gen-field-table.py` turns the output (`tests/hid/apple-layout.macos26.txt`, kept in the repo) into `src/hid/IOHIDEventFieldTable.inc`: where each field is stored and how (unsigned integer 1/2/4/8 bytes, IOFixed 16.16, double, bit field, flag).  217 fields, per type size (`Translation` 28 bytes + 12 padding, `Digitizer` 104 + 56, `Pointer` 32 + 16: the Mac appends this padding once after the last event of a queue element).  This replaces the generated headers that Apple stopped publishing.
- Serialised form (`IOHIDEventCreateData`): 28 byte header (time stamp 8, sender id 8, creation options 4, attribute length 4, event count 4) then the events in pre-order with their `depth` byte, then the padding.  Verified byte for byte against Apple for every creator.
- In memory the Mac keeps doubles for most IOFixed fields (`SetDouble(0.123456789)` reads back exactly, an out of range value is stored as 0x80000000 on the wire) but a few really are IOFixed (Button pressure wraps: `SetInteger(70000)` reads 4464).  The probe finds which (`SetInteger(70000)` read back); ours keeps a shadow double for the first kind.
- Decompiled (rea / Ghidra, `IOKit` of the cache; function addresses are in the macOS 26.7.2 cache): `_IOHIDEventCreate` (size table, abs flag), `_IOHIDEventAppendEvent` (type mask up the parents, digitizer child event mask), `_IOHIDEventGetEventWithOptions`, `_IOHIDEventRemoveEvent` + `___IOHIDEventFixTypeEventMask`, `_IOHIDEventSetSenderID`, scroll momentum bit groups, `_IOHIDEventCreateRelativePointerEvent` (one Button child per changed button, number 1), all creators' argument order and writes, `_IOHIDEventGetPositionWithOptions` (types 5, 6, 7, 9 as IOFixed axes, 4 and 11 as doubles).
- Facts found by diff only: `IOHIDEventCreateDigitizerEvent` puts `barrelPressure` in field 12 (Twist); finger events get orientationType 2 and quality 1 / density 1 / irregularity 1 / radii 5 by default; digitizer orientation union fields exist only for their orientationType (tilt 0, polar 1, quality 2); 11.31 orientationType is read only; 11.30 is synthesised from the estimated bits of the event mask and its double getter returns 0; Apple's `IOHIDEventCreateSwipeEvent` and `GenericGestureEvent` pass an uninitialised register as options (ours passes 0, the transcript does not compare them).

## Tests

`tests/hid/evdiff.c` prints a deterministic transcript (type names, every creator's serialised bytes and getters, tree operations, scroll momentum, vendor/unicode payloads, position, and a round trip of 6 integers and 5 doubles through every field of every type: 19,236 lines).  `tests/hid/run-diff.sh` builds it twice (against Apple's IOKit, and with our `IOHIDEvent.c` instead) and diffs.

| run | result |
|---|---|
| Mac VM (macOS 26.7.2 x86_64), 2026-12-15 | **IDENTICAL**, 19,236 lines |
| Mac VM, ASan + UBSan, `tests/hid/run-fuzz.sh`: 30,000 mutated serialised events (18,145 accepted) through every accessor | no finding (one undefined double to int conversion found and fixed) |
| Mac VM, ours put in place of Apple's (`tests/hid/run-override.sh`) | `dladdr(IOHIDEventCreate)` = our dylib, Apple-linked `evdiff` run through it gives the same 19,236 lines as Apple's own code |
| CI `macos-latest` (macOS 26 arm64), strict | Apple's code converts doubles by the arm64 rules there; ours reproduces both rule sets (`#if defined(__aarch64__)`). Result: see the CI of branch `iohid-event` (runners were queued for 10+ minutes) |
| CI `macos-15-intel` (macOS 15.8.3) | **not an oracle**: macOS 15's IOHIDEvent differs from 26 (Translation 28 bytes without padding, smaller Digitizer / Pointer / Collection, no HeartRate type, `IOHIDEventCreateArrayOfEventsWithType` and `CollectionEventWithUsage` missing).  So the event layout changed between 15 and 26, which is one more reason the field table is generated from the macOS 26 probe, not copied from old headers |

"In place of Apple's": `run-override.sh` builds ours as a dylib in a private path with every exported function renamed `pear_<name>` and a `__DATA,__interpose` table, then `DYLD_INSERT_LIBRARIES` (SIP and AMFI are off on the Mac VM).  Nothing under /System was touched, no snapshot needed.  Limit: calls made inside Apple's IOKit itself (event system client code calling `IOHIDEventCreate`) are direct branches in the cache and are not interposed; only the program's own calls and calls from other images are.

## Known differences from Apple (measured, not fixed)

- Real in-memory layout of the object is ours (the CF type is `IOHIDEvent`, instance fields differ); nothing outside the API can see it.
- IOHIDEventCopyDescription and the CF equality / hash of events are not Apple's.
- Time stamps are stored as given (Apple converts under Rosetta and keeps a relative flag).
- `IOHIDEventGetPolicy`, `GetLatency` missing (see above).
- Arm64 conversion rules (see table).
