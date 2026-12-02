# Event handling bugs in titled Finder windows (worker report, 2026-12-02)

Task: the Cocoa Finder (apps/finder-cocoa) passes 15 of 15 scenarios on a real Mac, so the four failures of run 2 in
`FINDER-E2E.md` are platform bugs: (1) the toolbar view buttons do not switch the view, (2) the icon size slider does
nothing, (3) typing into the toolbar search field does not filter, (4) Cmd-W and Cmd-A do nothing.

Method: `tests/events/EvtTest.m` (an AppKit program, Mach-O, built on the build VM by `tests/events/build-bsd.sh`):
a titled window with an NSToolbar (segmented control + search field), an NSSlider, an NSSegmentedControl, an NSButton,
an NSTextField, a custom view, a main menu with Cmd-W / Cmd-A / Cmd-D / Cmd-Shift-N / Cmd-Delete. Every action, every
NSEvent seen by a local monitor and the key / main / active state go to `$ET_LOG`. `kill -USR1 <pid>` writes the stack
of the main thread into the log (where a hang sits).

## Findings so far (GPU test VM, ISO of 2026-12-02)

* The toolbar segmented control, the content segmented control, the button and the slider DO work in EvtTest when the
  window is at level 30 (`ET_LEVEL=30`). With the window at level 0 (the Finder's level) the program did not survive in
  two of two launches: `Assertion failed: MACH_PORT_VALID(txn->completionPort), SLSTransactionPostCommit` (SkyLight client).
* A click into any text field (EvtTest content field, the toolbar search field) **hangs the main thread of the
  application for ever**: AppKit activates the text input context, `TextInputUIMacHelper` creates an NSWindow
  (`-[TUINSWindow init]`), `-[NSWMWindowCoordinator performTransactionUsingBlock:]` asks the render server for a fence
  (`+[CAFenceHandle newFenceFromDefaultServer]` -> `_CASCreateFencePort`) and `mach_msg` never returns. carender-stub
  logged `fence port made` for that request, so its reply was lost or never delivered. A hung main thread explains bug 3
  (the field shows the focus ring, then nothing is typed) and every later "no effect" of the Finder window.
  An earlier run hung at another place of the same activation (`CFPasteboardCopyData` waiting for the pasteboard).
* The slider drag: the first events arrive at once, then the tracking loop gets nothing for ~10 s; the remaining
  drag events and the mouse-up arrive together after the stall.

## Finding: part of the "bugs" is the e2e harness (not the platform)

`apps/finder-cocoa/test/e2e/lib.sh` `winfind` locates the Finder window by the bounding box of the pixels that have the
colour of the red close button (255,95,87, tolerance 20) in the region 0,40 .. 1280,600, and takes the centre of that box
as the position of the red button (RX, RY); every toolbar / slider / search click is `RX + W_*`.  Since the Notification
Center widgets exist in the image (run 2: calendar widget at the top left of the desktop) the red "today" circle of the
calendar widget (screen 76,107) is in that region too; `notes.txt` of run 2 and run 3 say `window at: 76 106` while the
red button of the window is at 206,94 (the window is at 180,68, `s06-list.png`).  `lost-input.txt` of both runs lists the
clicks the harness made: `V click 434 106` and `V click 381 99` (for W_LIST = 358 and W_COL = 398 that is RX = 76, RY = 106)
and the slider drag at RX + W_SLIDER = 910: none of them is on a toolbar button or on the slider (list button 564,93; slider
1040,568), so "no effect" is the right result.  The search field click (RX + W_SEARCH = 810, 106) is inside the field
(797..1087, 80..110), which is why it focused (blue ring) and typing then did nothing: that part is real (see above).
Hit testing was checked with `wshit` (WindowServer/tools/wshit.c: FindWindow over a grid): every point of the toolbar,
the slider, the sidebar and the content area of the window returns the Finder's window (owner 8, level 0); nothing else
(Dock window, Spotlight window, desktop windows) takes events there.

## Finding: Cmd-A and Cmd-W work; the harness judged them with the same wrong locator

Run 3 (`out/20261202-171031/`, same image, fresh boot):
* `s02-all.png` (taken after `V key cmd+a`) shows every desktop icon selected (blue labels). The check "Cmd-A selects
  every icon" failed because `pills` / the selection pattern it compares does not match this layout, not because the key
  did nothing.
* `s13-closed.png` (after `V key cmd+w`) shows no Finder window: Cmd-W closed it. The check `! winfind` failed because
  `winfind` still finds a "red button": the calendar widget's red circle at 76,107 (see above).
* Cmd-D, Cmd-Shift-N, Cmd-Delete passed, as before.
So bug 4 is not a platform bug. Suggested harness fix (not made: `apps/finder-cocoa/test/e2e` belongs to another session):
`winfind` must require the three traffic-light colours (red 255,95,87; yellow 254,188,46; green 40,200,64) at the same y
and 20 px apart, or look only below y = 40 in a region that excludes the widget column (x < 380 and y < 400), and the
selection check of s02 should compare against the screenshot, not `pills` of 6 slots.
