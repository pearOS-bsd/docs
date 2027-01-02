# Open and Save panels: the service

`NSOpenPanel` and `NSSavePanel` of a program do not draw the panel. They start
`com.apple.appkit.xpc.openAndSavePanelService` and show its view through ViewBridge (`REMOTE-VIEWS.md`).
pearOS has its own program for this service in `d` `darwin/appkit-xpc/service`. The image still runs Apple's
(copied from the user's Mac by `macdeps`) until ours is as good.

## What is in the service, and what is not

Measured on macOS 26.7.2 (x86_64 slice, Zword metadata and decompilation, `otool -tV`): 8 classes, 136 methods,
37 KB of code. The browser, the sidebar and the buttons are `NSRemoteSavePanel` / `NSRemoteOpenPanel` of AppKit
and FinderKit, which the service links. So our service is a full replacement of Apple's program, and the panel
still needs AppKit, FinderKit and ViewBridge.

| class | role |
|---|---|
| `NSOpenAndSavePanelService` (`NSServiceViewController`) | view controller; the bridge and the XPC interfaces |
| `NSOpenPanelService`, `NSSavePanelService` | the names the program's AppKit asks ViewBridge for |
| `NSOpenPanelServicePanel` (`NSRemoteOpenPanel`), `NSSavePanelServicePanel` (`NSRemoteSavePanel`) | the panel; sends the delegate's questions to the program |
| `NSSavePanelServiceSidebarTrackingProxy` | sidebar divider position to the program |
| `OpenAndSaveListenerDelegate`, `OpenAndSaveMarshal` | anonymous XPC listener `OpenAndSaveMain` on `NSXPCSharedListener` |

## How it talks to the program

Both directions go through ViewBridge.

* XPC interfaces: the service exports `NSOSPServiceExportedToHostProtocol`
  (`validateVisibleColumns`, `setCurrentContentType:`, `setRemoteAccessoryViewDesiredSize:`,
  `spi_setCustomActions:`, `retryAfterPresentingError`, `cancel`, `getRemoteContentSizeValue:`) and calls the
  program's `NSOSPHostExportedToServiceProtocol` (`_documentWindowFrameForPanelRunningAsASheetInService:`,
  `_serviceDidChangeContentType:`, `requestAppEnabledStateForItems:replyBlock:`,
  `delegateRequestNewDocumentNameWithReply:`, `delegateShouldCreateNewDocumentAtURL:`,
  `delegateCustomActionInvoked:forURLs:`, `delegateValidateURLs:withReply:`).
* Bridge keys (registered in `awakeFromRemoteView`): `most-recent-completion`, `delegateInvocation`,
  `ibActionInvocation`, `remoteMethodInvocation`. The program also sets `_runningAsASheet`.
* A completion is `{result, index, URL, URLs}` under `most-recent-completion`. A cancel asked for by the program
  is not reported back.
* A delegate invocation is a dictionary with `uniqueID` = `<n>_<name>`, the name under its kind and the
  arguments. For `panel:shouldEnableURL:`, `panel:userEnteredFilename:confirmed:` and `orderWindow:` the service
  waits in a run loop semaphore until the program writes the answer back into the bridge.
* A program that rewrites the file name in `panel:userEnteredFilename:confirmed:` may change only the extension,
  and only if it is not sandboxed (`sandbox_check_by_audit_token`).

## Things that broke the program before they were right

* `NSSidebarTrackingAdapterNoSidebar` is an integer (-1), converted to double for the position. Declared as a
  `CGFloat` it sends NaN and the program dies in `_NSTitlebarDecorationView` (`CALayerInvalidGeometry`).
* The program must record Apple's SDK version (`LC_BUILD_VERSION` 26.7.2). With SDK 12 AppKit draws the panel
  with the old control sizes (the Save sheet is 370x198 instead of 370x210).

## Tested (pearOS test image, 2027-01-02, ours against Apple's, `paneltest`)

Open: browse, `shouldEnableURL`, directory and selection changes, `validateURL`, Open, result URL. Save: plain,
as a sheet (same frames as with Apple's), accessory view, `userEnteredFilename` with a new extension, Replace
alert, result, Cancel. Not tested: sandboxed programs, multiple selection, custom actions, content types,
sidebar divider dragging, the expanded Save panel, iCloud, SwiftUI `fileImporter` / `fileExporter`, Apple apps.

On that image Save of a file that does not exist yet fails with "No such file or directory", with Apple's service
too: its kernel makes no sandbox extension token for such a path (`darwinator` `tests/c/sbxext.c`; fixed in
`darwinator` a720163, the image's `PEAROS` kernel with the built-in driver does not have it).

## Differences from Apple's program

* No `main.nib` (Apple's holds only the application object) and no `InfoPlist.loctable` (localized bundle name).
* No `os_log` categories, signposts or the spindump of a slow start that Apple builds run on internal systems.
  Errors go to standard error.
* Not code signed with Apple's entitlements.

## Build and test

`sh darwin/appkit-xpc/service/build.sh OUTDIR` (any clang with `ld64.lld`; no SDK).
`darwin/appkit-xpc/test/paneltest.m` (built on a Mac) opens a panel with a delegate and prints every call, to
compare the two services.

## ViewBridgeAuxiliary

The service through which a program and a view service find each other. Apple's program has 482 bytes of code: it
`dlopen`s ViewBridge and runs its `ViewBridgeAuxiliaryMain`, which is where the service lives. Ours
(`d` `darwin/viewbridge`) does the same and logs to standard error; ViewBridge itself is still the Mac's. Apple's
entitlement `com.apple.private.tcc.allow` (accessibility) is not on ours.

## Quick Look services: measured, not started

| program (macOS 26.7.2, x86_64) | code | classes |
|---|---|---|
| `QuickLookUIHelper` | 78 KB | 16 |
| `quicklookd` | 43 KB | 5 |
| `QuickLookUIService` | 29 KB | 2 |
| `QuickLookSatellite` (not run on pearOS) | 13 KB | 1 |
| `ThumbnailsAgent` | 7 KB | 2 |

The previews and thumbnails themselves are made by frameworks and plug-ins (`QuickLookThumbnailingDaemon`,
`QuickLookSupport`, 19 `.qlgenerator` and 18 `.qldisplay` bundles), which stay Apple's when only the programs are
replaced.
