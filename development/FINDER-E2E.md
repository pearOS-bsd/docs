# Finder end-to-end tests

Black-box tests of the Cocoa Finder (`apps/finder-cocoa`) on a pearOS ISO in a QEMU test VM (virtio-gpu with
virgl, 1280x800). Input goes in through the VNC server, as a user's would. Results are read from screenshots
(OCR, pixel counts) and from the guest file system over ssh. The harness is `apps/finder-cocoa/test/e2e/`.

## Running

    ./run-all.sh              # all scenarios, PASS/FAIL per scenario, screenshots in out/<time>/
    ./run-all.sh 02 06        # some scenarios
    ./run-all.sh -k 04        # keep the fixture (do not restore the Desktop)
    ./one.sh s06              # one scenario without the bookkeeping
    FAILSTOP=1 ./run-all.sh   # stop at the first failure and keep the VM state
    flock /tmp/glvm.lock ./open-close-cycles.sh 30   # 30 window opens and closes, the Finder keeps its pid

`run-all.sh` and `one.sh` take `flock /tmp/glvm.lock`, because the VM is shared. `run-all.sh` stops the widgets,
puts a fixture on `~/Desktop` and `~/Documents/e2e`, and restores the Desktop at the end.

| File | Contents |
|---|---|
| `vncctl.py` | RFB client: click, double click, drag, scroll, keys, typing, screenshots. `CLICK_LOG=FILE` logs the time of every button press. |
| `lib.sh` | helpers: `try` repeats an action until its condition holds; VM health check; window offsets `W_*` from the red close button |
| `scenarios.sh` | the scenarios |
| `imgtool.py` | OCR and pixel tools (needs `tesseract` and Pillow) |
| `vmboot.sh` | reboots the VM when its window server is wedged. `ISO=` pins the image (default: the newest `d?.iso`). |
| `mon.py`, `ser.py` | QEMU monitor and serial console |
| `dbg/` | deploy a new Finder, Dock, pbs, window server or kext into the running VM (`deploy-*.sh`), sample stacks (`FCStackProbe.m`, `sym.py`), trace drags |

`E2E_LAYOUT=glass` (default) tests the Finder linked against SDK 26. `E2E_LAYOUT=classic` tests a Finder built
with `FC_SDK=14.0`. In the glass layout `view_mode` presses Cmd-1..4 instead of clicking a segment.

A second, private VM: `vmboot-rb.sh` (ssh 2226, VNC :11) with
`E2E_SSHPORT=2226 E2E_VNC=5911 E2E_VMDIR=~/.pear/rbvm`.

## Scenarios

| | Checks |
|---|---|
| s01 | desktop shows `~/Desktop`, menu bar titles, clock, live update |
| s02 | selection: click, rubber band, Cmd-click, Cmd-A |
| s03 | double click opens a folder window or an application |
| s04 | New Folder and rename, on the desktop and in a window |
| s05 | duplicate, move to Trash, Empty Trash |
| s06 | the four views |
| s07 | sidebar, Back, Forward, Cmd-Up |
| s08 | path bar, status bar, icon size slider |
| s09 | search field |
| s10 | Get Info |
| s11 | context menus |
| s12 | drag and drop |
| s13 | Cmd-W, the Dock's Finder tile |
| s14 | stability: no crash, same process, idle CPU |
| s15, s16 | menu bar menus: titles, content, Escape, outside click, Help |
| s17 | click wallpaper to reveal desktop (`DESKTOP-REVEAL.md`) |
| s18 | desktop widgets: gallery, add, drag, remove |
| s19 | Dark and Light through Control Center, menu bar text colour (`MENUBAR.md`) |
| s20 | Quick Look (`QUICKLOOK.md`); `E2E_QL_REMOTE=1` adds the view service checks |
| s21 | popup menus keep opening (`MENUS.md`) |
| s22 to s27 | View Options, tabs, Go menu and Connect to Server, Trash and Put Back, list Group By, Get Info permissions |
| s28 to s33 | desktop stacks, column Group By, favorite servers, saved searches, Settings panes, ACL editing |
| s34, s35 | sidebar selection pill, scroll pocket under the toolbar |
| s36 | window tiling (`WINDOW-SNAPPING.md`) |
| s37 | Services menu |
| s38 | text file icon, gallery inspector kind and dates |
| s39 | not in the default run, open: a service installed while the Finder runs shows up in its Services menu |

The function checklist is in `FINDER-PARITY.md`.

## State

The last full run recorded was on ISO 33: 35 of 38. The three failures (s19 clicked the clock, s36 read the
window frame too early and lost edge drags in long sessions, s07 repeated Cmd-Up) are fixed, and s07, s36 and
s19 then passed five times in a row on a private VM. A full run with those fixes is not verified.

Open:

* A window tiling animation that should take 0.5 s takes 1.3 to 7.4 s on a loaded VM. Cause not known. The
  darwinator "ulock lost wakeup" lines in `dmesg` (each a 5 s stall of one thread) are a candidate.
* The frame a tiled window ends on is 1 to 3 points off the Mac's.
* s13 failed once ("Cmd-W closes it again") and was not reproduced.
* s39 (see above).
* `carender-stub` holds one port name for each context, fence and image (about 8000 after 2 hours).

## Behaviour of the test VM

* Command is the keysym `Super_L`. `Alt_L` and `Meta_L` do nothing.
* The VM draws 9 to 20 frames per second. A click holds the button 0.45 s and a key 0.16 s, or it is lost.
* A double click is two presses of 0.22 s with 0.05 s between them: the window server counts clicks with the same
  button on the same window within 0.5 s.
* The guest handles input late unless pointer events keep arriving, so every action and screenshot is followed or
  preceded by a one-pixel pointer move.
* Some events are still lost, so checks poll and actions are repeated. Repeats go to `lost-input.txt`. Do not
  repeat an action that is not idempotent (Cmd-Up).
* `V type` sends upper case as is and the guest keeps capitals for the next keys: type lower case paths.
* A resized panel can be photographed half drawn: poll with `try`.

## Rules for a run

* Use `run-all.sh N`, not `one.sh`, on a freshly booted VM. `one.sh` does not make the fixture, and the guest's
  own desktop files confuse the window search.
* Every scenario starts from a known state (`recover_ui`): popup closed, no Finder window, Finder active, a probe
  window built. A degraded window server gets the VM rebooted, which discards everything deployed by hand.
* Any script that sources `lib.sh` and shares a VM must set `E2E_NO_REBOOT=1`.
* Never kill Preview or the Dock on a shared VM. Restart the Finder with `kill -TERM`, not `-9`.
* Do not change the guest clock: launchd stops restarting a killed Finder for minutes.
* For ten minutes after boot the image copies report files to the Desktop. `run-all.sh` waits.
* Remove `/tmp/finder-frame` and `/tmp/finder-open` left by manual sessions.
* `/tmp` in the guest is a 20 MB tmpfs. A full `/tmp` stops the Finder from building windows. `reset` empties
  `/tmp/Finder.log`; check `df -k /tmp` first in an unexplained run.
* s12 depends on the fixture layout; it rebuilds the e2e folder before it starts.
* Run one Notification Center only. The launchd job is `KeepAlive`, so a killed one comes back, and two sets of
  widgets raise the compose time from about 10 ms to 550 ms a frame. Reset the layout with
  `NotificationCenter --reset`.
* `pkill -f` patterns match the shell that runs them: use `[l]oop`.

## Test aids of the Finder

`/tmp/finder-open` holds a path and optionally a view mode. `/tmp/finder-do` holds commands for the front window,
one per line: `select NAME`, `info NAME`, `settings`, `statusbar`, `pathbar`, `sidebar`, `mode N`, `size N`,
`frame X Y W H`, `dark`, `goto PATH`, `viewoptions`, `newtab [PATH]`, `tags`, `wallpaper PATH`,
`vset KEY int|bool|str VALUE`, `dset KEY int|bool|str VALUE`, `pane NAME`, `search TEXT`,
`stoken name|content|kind VALUE`, `savesearch NAME`, `infopath PATH`, `infocollapse PATH`,
`infounlock PATH PASSWORD`, `infoacl PATH u:NAME|g:NAME`, `wins`. `/tmp/finder-wmpref` sets
`EnableStandardClickToShowDesktop`. `/tmp/finder-debug` logs the layer tree, the grid, click counts and the drag
session. `/tmp/finder-oslog` writes the `os_log` lines of Apple's frameworks to the Finder log. A fatal signal
writes its stack to `/tmp/finder-crash.txt`.

## Event delivery to the Dock

A click on a Dock tile reaches the Dock as a copy sent by WindowServer to the Dock's event tap. Four things are
needed for it to arrive in time:

* A receive on a Mach port set takes the port whose first message is oldest, as XNU does (darwinator).
* WindowServer serves further requests for 3 ms (up to 24 passes or 60 ms) before composing a frame, because a
  Mac client sends three requests for every tap event: PostFilteredEventTapData 32025,
  EventTapSendDataProcessedAck 32033, GetWindowServerTimebase 32063.
* A tap that acknowledges has at most 2 events in flight. Pointer motion is coalesced, buttons and keys are never
  dropped, and an unacknowledged event is forgotten after 1.5 s (SkyLight `sls_tap.c`). See `EVENT-TAPS.md`.
* The Dock's magnification timer stops when nothing changes.

A full tap port makes `wsbridge` fail with `MACH_SEND_TIMED_OUT` (0x10000004). It logs up to 120 such failures.
On a VM with a read-only root, a rebuilt `wsbridge` goes in with `mount -t nullfs`.

## Dock reopen

A click on the tile of a running application should send it the Apple Event `'aevt' 'rapp'`, which AppKit turns
into `applicationShouldHandleReopen:hasVisibleWindows:`. Apple Events reach other processes through
`d/darwin/appleeventsd` (`APPLE-MENU.md`), but whether Launch Services sends `'rapp'` on pearOS is not verified.
The Dock therefore also posts the distributed notification `com.wsbsd.dock.reopen` (path, pid) and the Finder
handles it. This is not Apple's mechanism. `apps/dock-cocoa/test/aesend.m` sends one event by bundle id.
