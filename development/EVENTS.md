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

## Root cause 1 (slider drag, every redraw during a tracking loop): CASSynchronize is not answered (found with USR1 stack)

`tests/events` run with `ET_TICK=1`, slider drag, `kill -USR1` during the stall: the main thread is in

    NSSliderCell trackMouse -> NSControlTrackMouse -> nextEventMatchingMask (tracking mode) -> CFRunLoopRun
      -> observer NS_setFlushesWithDisplayLink -> CATransaction commit -> CALayer display_if_needed -> CALayer _display
      -> CABackingStoreUpdate_ -> CABackingStorePrepareUpdates_ -> CABackingStoreSynchronize
      -> CA::Context::synchronize -> CA::Render::Context::wait_for_synchronize   (mach_msg)

The first three actions of the drag arrive at once, then the loop sits there for about ten seconds, then the rest arrives
(`ACTION slider` at +0.07 s, +0.11 s, +0.28 s, then +10.4 s).  Disassembly of QuartzCore 26.7.2 (llvm-objdump of the file extracted
from the Mac, `~/.pear/extracted/QuartzCore`, symbols `__CASSynchronize`, `__XSynchronize`, `CA::Context::synchronize`,
`CA::Render::Context::wait_for_synchronize`, `CA::Render::send_synchronize_reply`):

* request: Mach id 0x9d09 (CASSynchronize), complex, size 0x44, one port descriptor (the client's send-once right, word 7), NDR, five
  u32 at 0x30..0x40: a, b, c (the sequence number of the commit the client waits for: `ebx` of `CA::Context::synchronize`), d, e;
* reply: simple message to that port, id `0x73796e63` ('sync'), size 0x24, three u32 (the real server sends: b, the last applied sequence
  number of the context, the last painted one); the client succeeds when the third value is not below c;
* `wait_for_synchronize(port, NULL, &x, &y, 1000)`: one second per try and `CA::Context::synchronize` tries again up to nine times: a
  stub that never answers freezes the main thread for 9 to 10 seconds, and it does it at EVERY redraw of a backing store while the
  application is in a tracking loop (a slider, a pressed segmented control, a scroller, window resize), which is also the reason why
  controls look "dead" in the e2e screenshots taken a few seconds after the click.

`d/darwin/carender-stub/carender-stub.c` did not know id 0x9d09.  Fix (d, commit "carender-stub: answer CASSynchronize"): the
answer `sync` with (b, c, c) at once, because everything a client commits is applied at once in the stub.

## Root cause 2 (the hang after a click into a text field): the render server's fence port

Click into any NSTextField (EvtTest content field, toolbar search field): AppKit activates the text input context,
TextInputUIMacHelper creates an NSWindow (`-[TUINSWindow init]`) and the window coordinator asks for a fence
(`+[CAFenceHandle newFenceFromDefaultServer]` -> `_CASCreateFencePort`, message 0x9d10): `mach_msg` never returns although
carender-stub logged `fence port made`.  In the stub only the first 64 fences of its whole life were tracked (`fences[64]`,
`nfence` never went down); every later fence port stayed in the stub's port table for ever and an exhausted table
(darwinator: 1024 entries per task) makes `mach_port_allocate` fail, after which the reply carried a port descriptor that names
nothing: the send failed and the client waited for ever.  Changes (d, commit "carender-stub: fences in a ring of 512"): ring of 512,
the oldest fence is given up when a new one comes, an allocation failure answers with an error reply and is logged with the size of the
stub's port table (`fence port NOT made, allocate ... ports ...`), and every 16th fence logs the table size.  The port table size is
the number to watch: if the logs of a long session show it climbing to 1024, per-context ports (render contexts, 0x0ca0c7e1) leak too.

## Verified on the GPU VM (2026-12-02, ISO de.iso, the new carender-stub overlaid with `mount -t nullfs /tmp/lx /usr/libexec/pearos` and `service wsbsd_macstack restart`, then login with `vncctl settle 2 type pear key Return`)

* `tests/events/run.sh` (EvtTest, window at level 30): button, content segmented control, toolbar segmented control (selects segment 2), slider drag
  (7 actions in the first 0.7 s of the drag, last value 82.4; before the fix: 3 actions, then nothing for 10.4 s), Cmd-D (Duplicate), Cmd-A (Select All): **ok**.
  `carender-stub: synchronize answered, seq ... kr 0` in `/var/log/launchd-stack.log`.
* The real Cocoa Finder, clicks at the REAL positions of the controls: list button (564,93) switches to the list view (columns Name / Date Modified / Size / Kind),
  column button (604,93) to the column view (`~/.pear/tmp/events-evidence/finder-list-view-works.png`, `finder-column-view-works.png`).  Bug 1 was the harness.
* Cmd-A selects all desktop icons and Cmd-W closes the window (run 3 screenshots, see above).

## Open: text input hangs the application (bug 3 is real)

Reproduced in the real Finder: click into the toolbar search field -> the focus ring appears, the window is left half laid out (the title label jumps to the
bottom left), the main thread sits in `machmsg` at 0 % CPU for ever and nothing is typed (`~/.pear/tmp/events-evidence/finder-search-click-hangs.png`).
In EvtTest: `tests/events/repro-pasteboard-hang.sh` (and check 4 of `run.sh`, which FAILS on this image) show where the main thread stops; it is always inside
HIToolbox's input source cache that a text view builds when it becomes first responder (`TISCreateInputSourceList` -> `islGetInputSourceListWithAdditions` ->
`InitializeInputSourceCache` -> `IntlFCOpenComponentData` -> `CCFFetchComponentData`):

* most often in `CacheFMMapData` -> `CFPasteboardCopyData` -> `___onqueue_CFPasteboardRequestDataFromDaemon` -> `CFRunLoopRun` (a request to `com.apple.pasteboard.1`
  that gets no answer; the pasteboard daemon, Apple's pboard run by the launchd job `com.apple.pboard`, is idle in `wqpark`; killing it does not change the hang);
* once in `SetCCFFileLock` <- `OpenCCFFile` (the cache file's lock) while another process (the hung Finder) sat inside the same code: a hung process keeps every later program
  out of the cache, so one hang becomes many;
* another variant (old stub, after many windows): `-[TUINSWindow init]` -> `_CASCreateFencePort` (see root cause 2).
It is flaky: a program that goes through the same steps in another order does not hang, and `repro-pasteboard-hang.sh` passes with the pasteboard daemon dead and the
file lock free.  Run 1 of the e2e (earlier image, before the `com.apple.pboard` job existed: lsd-stub answered the pasteboard's "create") typed into the search field and
filtered; so the first suspect is the pasteboard service of this image (Apple's pboard with our libxpc / darwinator: the data request's reply never arrives).  Not
solved here: needs a message trace of the request (`kern.darwinator.debug=2` fills the 4 KB dmesg with Dock / wsbridge noise in seconds; trace only the pid of the program).
Next steps for whoever takes it: (1) trace the XPC message of `CFPasteboardRequestDataFromDaemon` and pboard's reaction (does pboard receive it, does it reply, to which port);
(2) as a stop gap start the image without the `com.apple.pboard` job (the lsd-stub fallback) and compare; (3) make the program give up instead of waiting for ever.

## Open: EvtTest at level 0 died at launch (twice)

`Assertion failed: MACH_PORT_VALID(txn->completionPort), SLSTransactionPostCommit` (SkyLight client) a few seconds after the start of EvtTest with the window at level 0,
twice in a row on a VM that had been up for 1.5 h; not seen again after a reboot (level 30 or 0).  A failed `mach_port_allocate` in the program (port table, see the
stub's port numbers) is the likely cause; the counts of EvtTest are ~190 ports, so the table of the program is not full: not understood.

## Commits

* d: `carender-stub: fences in a ring of 512 ...`, `carender-stub: answer CASSynchronize (0x9d09) ...` (d/darwin/carender-stub/carender-stub.c, libSystem.tbd)
* WindowServer: `tools: wshit` (FindWindow over a grid)
* tests: `events/EvtTest.m`, `build-bsd.sh`, `run.sh`, `repro-pasteboard-hang.sh`
* docs: this file

## What the main agent must integrate

1. The ISO needs the new `carender-stub` (d/darwin/build.sh builds it: `sh d/darwin/build.sh`); until then every redraw in a tracking loop freezes the program for ~10 s.
2. Fix or work around the e2e harness (apps/finder-cocoa/test/e2e, not touched here): `winfind` (calendar widget's red dot is taken for the window's close button: bugs 1, 2 and
   the Cmd-W / Cmd-A verdicts); click positions of the toolbar are `RX + 319 / 358 / 398 / 440` from the real red button (206,94 here).  With the right RX, RY the s06 / s08 checks
   should pass on the new stub.
3. The text input hang (above) is the remaining real bug of the four; it also blocks s09.
4. How to try a stub on a running guest without an ISO build: copy `/usr/libexec/pearos` to `/tmp/lx`, replace the file, `mount -t nullfs /tmp/lx /usr/libexec/pearos`, kill every
   `launchd` and stand-in daemon (`ps | grep /usr/libexec/pearos`), `service wsbsd_macstack restart`, wait 50 s, log in again (`vncctl.py settle 2 type pear key Return`; a second
   loginwindow left over from an earlier restart keeps the shield windows (level 2000) on top and eats every click: `wswins | grep 2000`).  Reboot to undo.
