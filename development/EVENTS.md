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
