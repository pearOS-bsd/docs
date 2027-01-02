# WindowServer as a Mac (Mach-O) program: feasibility probe

Status 2027-01-01: **the bridge works.**  A small Mach-O program on pearOS draws on the screen through a FreeBSD process that owns the
display and the GPU.  Window surfaces and scan-out buffers are shared without a copy between the two processes, and page flips are
synchronized.  WindowServer itself has **not** been moved.  Input was not part of the probe.

Code: `WindowServer/probe/macho-bridge` (`pws-bridge` FreeBSD, `pws-probe` Mach-O, `metalcompose`).

![the probe's windows on the VM's screen](windowserver-macho-probe.png)

*The screen of the pearOS test VM, read over QEMU's VNC server while the Mach-O program presented through the bridge.*

## How it works

| what | how | copy between the processes |
|---|---|---|
| scan-out buffers | the bridge sends its DRM descriptor with `SCM_RIGHTS`; the Mac program `mmap`s the dumb buffers with it (darwinator passes both through) | none |
| window surfaces | IOSurfaces of the Mac program, opened by the bridge through darwinator's `/dev/iosurface` | none |
| page flip | `drmModePageFlip`; the bridge answers after the flip event, with the next free buffer | none |
| GPU composition | GLES on GBM (virgl), the GBM buffer itself is scanned out (no read-back) | surfaces are uploaded to textures |

Nothing else had to be added to darwinator.  The Mac program issues no DRM `ioctl`.

"No copy" is about the guest's processes only.  virtio-gpu without blob resources (`-resource_blob -host_visible`) still transfers the
pixels from guest memory to the host at every flip, and a virgl texture upload is a guest-to-host transfer.

## Setup of the measures

- pearOS test image VM (`testvm.sh`, `GPU=gl`): 4 vCPU, 6 GB, 1920x1080, `virtio-vga-gl` + the pearOS virtio driver, virgl on the host's
  Intel Iris Xe, `kern.hz=100`.  The system's WindowServer stopped, login window only.
- Scene: 8 opaque windows of 900x610 moving on ellipses (`bench_fps` with `BENCH_PLAIN=1`).
- The laptop ran other VMs (load 8 to 11).  Numbers are medians, one or two runs of 300 to 600 frames.  Differences under about 20 % are noise.

## Through the bridge (milliseconds per frame, median)

"Frame" is from the start of drawing to the flip event.

| path | frame | of which | frames/s |
|---|---|---|---|
| round trip, no drawing | 0.006 | | |
| Mac program fills the scan-out buffer | 9 to 10 | drawing 1.6, flip 7 | 94 to 100 |
| Mac program composes 8 IOSurfaces into the scan-out buffer | 10.3 | drawing 5.4 | 92 |
| bridge composes the IOSurfaces on the CPU | 10 to 11 | copy 5.5 | 90 |
| bridge composes on the GPU, no `glFinish` | **6.6** | | 140 to 150 |
| same, with `glFinish` before the flip | 16 to 17 | upload none, draw and wait 16 | 55 |
| windows redrawn every frame, GPU, no `glFinish` | 14.5 | | 60 |
| windows redrawn every frame, CPU in bridge | 11.5 to 12 | | 80 to 88 |
| whole frame sent through the socket (baseline) | 18 to 47 | unstable | 20 to 38 |

Copy costs, idle VM: filling a 1080p frame 0.9 ms, `memcpy` of it 0.9 ms, composing the 8 windows 3.1 ms into normal memory and
5.3 to 5.8 ms into the scan-out mapping.

## Against today's WindowServer (same VM, same scene)

WindowServer's number is its own frame time (composition and the copy to the display); it does not include the wait for the flip.

| | plain windows | with glass and shadows |
|---|---|---|
| WindowServer, GL on virgl (what the image runs) | 33 to 41 ms | 33 to 41 ms |
| WindowServer, software compositor | 7.3 ms | 30 to 40 ms |
| probe, GPU in the bridge | 6.6 ms (with flip) | not implemented |
| probe, CPU | 10 to 11 ms (with flip) | not implemented |

The probe does no damage tracking, blending, rounded corners, shadows or glass, so this is not a claim that a Mach-O WindowServer is
faster.  What it does show: the Mach-O boundary adds no measurable cost, and today's GL compositor loses most of its time elsewhere.  It
renders, reads the frame back and converts it into a dumb buffer (`virtio/PORTING.md`, "Corrections").  Scanning out the GL buffer
directly, as the bridge does, is worth trying in today's WindowServer whatever is decided about Mach-O.  Not tried.

## Against the Mac VM (a like measure only, **different graphics paths**)

The same binaries, off screen.  The Mac VM is macOS 26 under reims (guest Metal forwarded to the host's Iris Xe).  pearOS runs Apple's
Metal.framework over `PearMetalDriver`, `pear-metal-helper` and **lavapipe, that is on the CPU**: virtio-gpu offers no Vulkan here (no
Venus).  Screen latency on the Mac was not measured.

| median, ms | pearOS VM | Mac VM |
|---|---|---|
| fill a 1080p IOSurface | 0.9 | 1.0 |
| copy it | 0.9 | 0.9 |
| compose 8 windows on the CPU | 3.1 | 3.5 |
| Metal, 8 windows, encode to completed | 12.0 | 7.4 |
| Metal, GPU time reported | 11.0 | 5.1 |
| Metal, windows redrawn every frame | 16.7 | 27.2 |

The pearOS CPU and Metal rows were taken on an idle VM with `kern.hz=1000`; the Mac guest was still busy (load 14).

## Findings

1. **Frame pacing is not vsync.**  virtio-gpu has no vertical blank.  The flip event arrives when the commit is done: back-to-back flips
   sit at a median of 10 ms (9 ms with `kern.hz=1000`), with steps to 20 ms.  The cause of the 10 ms is not established.  A display
   link for the Mac side cannot be derived from flips on this VM; on real hardware (i915, amdgpu) the event is the vblank (not tested).
2. **`glFinish` before the flip costs about 10 ms** on virgl.  The flip already waits for the drawing.
3. **IPC is cheap** (6 to 10 microseconds round trip).  Pixels through a socket are not an option.
4. The pearOS CPU paths are as fast as the Mac VM's.  The gap is the GPU: only GL is accelerated in this VM, and Apple programs speak Metal.

## What moving the whole WindowServer needs

WindowServer is 11,300 lines of C, the SkyLight server code it compiles 7,400.

| part | today | in a Mach-O WindowServer |
|---|---|---|
| window, space, event and CA scene logic, SkyLight server, software compositor, blur, shadows | portable C | builds as Mach-O; replace `kqueue`/`sysctl`/`/proc`-style uses with Darwin's (same calls exist, check each) |
| transport | Unix sockets, translated from Mach messages by `d/darwin/wsbridge` | registers the Mac's services itself and answers MIG; `wsbridge` goes away.  This is the main gain.  Not probed |
| GL compositor and GPU glass (`compositor_gl.c`, `glass_gpu.c`: EGL, GBM, GLSL) | Mesa ELF libraries in process | cannot load in a Mach-O process.  Either Metal (as Apple's WindowServer does) or drawing commands to the bridge |
| display: KMS, console framebuffer, hotplug, hardware cursor, VT switching | in process | bridge: new requests (modes, cursor, hotplug event, VT release/acquire) |
| input: evdev, touchpad, XKB | in process | HID event system hosted by the server, devices as virtual services ([WINDOWSERVER-INPUT.md](WINDOWSERVER-INPUT.md)); later IOHIDEventService nodes in darwinator |
| VNC server, Capsicum sandbox | in process | VNC: portable; sandbox: on the bridge, the Mach-O side gets the Mac's sandbox work |
| window surfaces | POSIX shm, IOSurface | IOSurface by Mach port (exists) |

Decisions still open:

- **Which GPU API the Mach-O side uses.**  Metal is Apple's way and needs `pear-metal-helper` to present on screen (KMS in the helper,
  which is GPL-2.0-or-later; or the BSD bridge importing the helper's images as dma-bufs).  In VMs Metal is then software until the virtio
  driver has Venus (blob resources, host-visible memory, `context_init`) or the helper gets a GL back end.
- **GPU zero copy for window surfaces.**  IOSurface memory is POSIX shared memory.  virgl cannot import it, so it is uploaded.  Vulkan
  with external host memory can (the helper already does); for GL, IOSurfaces would have to be backed by GEM objects.
- **Security.**  The probe hands the DRM descriptor to its client, which gives full control of the display.  The real bridge must check
  the peer (audit token or user) and serve WindowServer only.
- **Boot and recovery.**  launchd must start the bridge before WindowServer; the console framebuffer path (no DRM: NVIDIA today, CI,
  `nogpu`) needs a bridge back end too.

### NVIDIA

FreeBSD's NVIDIA driver is a kernel module (`nvidia-drm` for KMS) with a **closed userland of FreeBSD ELF libraries** (EGL, GL, Vulkan
ICD).  A Mach-O process cannot load them and they cannot be rebuilt.  The bridge is therefore the only way to NVIDIA for a Mach-O
WindowServer, and nothing on the Mach-O side of this design depends on Mesa.  Porting Mesa to Mach-O would not help NVIDIA.

Not verified, no NVIDIA hardware was used: dumb buffers and their `mmap` through `nvidia-drm`; GBM on FreeBSD's NVIDIA driver (EGLStream or
`VK_KHR_display` may be needed instead); `VK_EXT_external_memory_host` there; whether one descriptor can be shared as here.  The image
ships no NVIDIA driver today (EFI framebuffer, software compositor).

## Reference

[tuxintosh](https://github.com/snooped-xl/tuxintosh) (GPL-3.0-or-later; parts GPL-2.0-or-later OR LGPL-3.0-or-later and MIT) was looked
at as a reference for a Metal-to-Vulkan bridge on a Linux host.  **No code was taken.**

## The GPU in a VM: Metal over OpenGL instead of Venus (probe, 2027-01-01)

virtio-gpu gives no Vulkan here, so Metal runs on lavapipe.  The probe `pear-metal-gl` (Metal repository, `gl/`) is a
FreeBSD process that answers PearMetalDriver's socket with OpenGL: Apple's Metal.framework and the driver are unchanged, and
`PEAR_METAL_SOCKET` picks it.  Functions are translated from AIR to GLSL by reef-src's translator (BSD-3, unchanged in `upstream/`, builds
on FreeBSD with llvm19; one file needed a fix: a computed level of detail was taken as a bias).

![glass: Mac, pearOS over OpenGL, pearOS on lavapipe](windowserver-metal-gl-glass.png)

*QuartzCore's `sdf_filter_vert_lpf` + `glass_background_sdf_lpf` with the same program and inputs (`tests/glasspic.m`): Mac VM, virgl, lavapipe.*

**What virgl gives** (pearOS test VM, host Intel Iris Xe, Mesa 26.2.2): OpenGL 4.3 core, GLSL 4.30, OpenGL ES 3.2, compute shaders (1024
invocations, 16 storage blocks a stage), clip control, draw parameters, stencil export.  **Not there:** 64-bit integers in shaders,
formatted image loads, subgroups (ballot), 16-bit floats, buffer storage (no persistent mapping), framebuffer fetch, bindless textures.

**QuartzCore's `default.metallib`** (a fat file; the AIR64 slice): of 180 functions 146 translate and compile, 7 need function constants
(not tried), 27 fail: 16 imageblock / tile functions, 8 with an argument kind the translator does not know, 2 texture offsets known only at
run time, 1 SIMD sum.

**Pictures against the Mac VM** (difference per channel of 255):

| | over OpenGL | lavapipe |
|---|---|---|
| glass 400x300 | max 2, mean 0.012 | max 2, mean 0.096 |
| glass 1920x1080 | max 1, mean 0.003 | max 6, mean 0.086 |
| `tests/art` | mean 0.005, 0.017 % of pixels over 2 | mean 0.67, 2.0 % |
| `tests/surface` (IOSurface) | max 1 | mean 0.69, 2.0 % |

**Frame times** (ms, median of 100 frames, three alternating runs, encode to completed; the laptop was loaded, load about 9):

| glass | over OpenGL | of it GPU time | lavapipe | Mac VM |
|---|---|---|---|---|
| 400x300 | 11.0 | 0.6 | 4 to 7 | 2.7 |
| 1920x1080 | 13.4 to 13.9 | 5 to 7 | 58 to 62 | 7.1 |

A command buffer takes at least about 11 ms over virgl however little it draws: the wait for the GPU (`glFinish`, and a polled fence
alike).  The cause is not measured; QEMU's 10 ms poll of virgl fences is the likely one.  The first use of a pipeline costs 0.7 to 1.3 s.

**Metal's tests** (outputs compared with the Mac): compute, render, msl, raster, nocopy, parallel pass.  state: one line
(`currentAllocatedSize`).  objects: buffer textures, full texture views and multisample textures are not written.  features: 64-bit
integers, SIMD group functions and read-write textures cannot be done on virgl.  lavapipe passes all of these.

**Can it replace Venus?**  For what the desktop draws, largely yes: the window compositor and QuartzCore's render shaders (glass) come out
as on the Mac and 4 times faster than lavapipe at screen size.  As a full Metal device, no: compute-heavy programs need int64, subgroups,
imageblocks and argument buffers, which virgl or this translator do not give.  A possible middle way: OpenGL for render pipelines,
lavapipe for what OpenGL refuses (not designed: the two do not share objects).

Missing before it could be the image's default:
- protocol: argument encoders and argument buffers, device pointers, function constants, visible function tables, dynamic libraries,
  visibility results, indirect draws, 3D / cube / array / multisample textures, linear textures over shared memory;
- translator: imageblocks (tile shaders), the argument kinds above;
- copies: GL cannot adopt the program's memory, so shared buffers and IOSurfaces are copied in and out around every command buffer
  (3.5 ms to read back a 512x512 surface with its wait);
- one context on one thread, commands run at commit: no overlap of command buffers, so the 11 ms also limits throughput;
- not tried: the window server using it, CAMetalLayer on screen, RenderBox / SwiftUI drawing, a real application; the image would need
  the program, libGL/libOpenGL and the translator's source compiler (60 MB).

### The 11 ms floor, and the compositor on Metal (2027-01-02)

The floor is QEMU's (8.2.2, virglrenderer 1.0.0) timer for virgl fences.  Median of 200 waits in the guest, ms: 64x64 `glFinish` 11.3, a
polled fence 11.1, a polled fence while another thread queues small commands 4.4; 1920x1080 11.4 / 11.6 / 3.1.  The helper now queues such
commands while it waits (`gl/README.md`).

`glasspic`, same program and inputs, same host (load 14 to 21), median ms of 60 or 100 frames, range of the runs:

| glass | Mac VM | pearOS, no kick | pearOS, kick |
|---|---|---|---|
| 400x300 | 5.9 to 7.5 | 12.4 to 16.2 | 4.5 to 10.0 |
| 1920x1080 | 13.2 to 13.6 | 16.9 to 24.6 | 15.7 to 21.8 |

At 400x300 pearOS is about level with the Mac VM; at 1080p it is still slower.  The runs vary a lot (the host was busy).

The Mach-O WindowServer has a compositor on Metal (`src/compositor_metal.m`, shaders `src/compositor.metal`), chosen with
`WSD_COMPOSITOR=metal`; the software compositor stays the default and draws what the Metal one does not (screen-wide effects, glass with no
`glassBackground` parameters).  `test/metal_compare` draws the same scenes with both.  Metal against software on the Mac VM: blur max 3; plain
differs on 0.07 % of the pixels (edges of the rotated window).  pearOS over OpenGL against the Mac VM's Metal pictures: max 1.  Glass differs
from the software path on purpose: the Metal one runs QuartzCore's shaders.

`metal_compare`, mean frame ms, 30 frames, two runs (pearOS: helper with the kick):

| scene | Mac VM, Metal | pearOS, Metal | pearOS, software |
|---|---|---|---|
| 8 windows moving | 37 to 44 | 31 | 42 to 49 |
| small damage | 21 to 29 | 8 | 4 |
| glass, a window moving below | 28 to 35 | 33 | 163 to 200 |

Small damage is slower on Metal than in software on both systems: one command buffer costs more than the copy.  The kick did not change these
frame times beyond the noise of the runs.

**The desktop** (test VM, login window, sign-in, Finder, Dock, widgets) draws with the Metal compositor, the same picture as software.  It is **slower than software**, so software stays
the default.

### Why a Metal frame took 180 ms (2027-01-02, agent wsframes)

Measured with `WSD_METAL_STATS=1` (parts of every frame; software frames print their time too):

* **Textures were sent again in full.**  A window marked damaged as a whole, or a double buffered one, went to its texture with `replaceRegion` entirely: 40 MB in a frame (p90 of the
  upload 360 ms; each call is a synchronous round trip to the helper).  Now the rows are compared with what the texture holds (in bands, `dispatch_apply`) and only changed rows are sent.
* **Scratch textures were made anew every frame** (10 ms a frame for the glass).  They are kept.

| desktop, 16 clicks on the wallpaper, ms (host load about 12) | median | p90 | of it encode, median / p90 |
|---|---|---|---|
| Metal before | 126 | 457 | 68 / 372 |
| Metal after | 86 | 134 | 36 / 59 |

Same desktop, settled (all icons drawn), one server switched between the two compositors, three rounds each, host load 4 to 9:

| | median | p90 |
|---|---|---|
| Metal | 34.3 to 34.9 | 40 to 45 (encode 7.8, of it comparing rows 7.4; wait 25; copy back 1.3) |
| software | 22.7 to 23.8 | 30 to 33 |

What is left: every frame of this desktop is the whole screen (the menu bar and the Dock have effects, so the damage rectangle reaches from top to bottom), Metal composes and reads back
1920x1080 through virgl (the 25 ms wait), and compares every window's pixels (7 ms).  Both go away only with zero copy: IOSurface textures without a copy and a scan-out the GPU
writes, which virgl cannot (it needs virtio-gpu blob resources).  Commits are not pipelined: a second frame in flight would raise the rate and also the delay to the screen; not tried.

`metal_compare`, mean of 30 frames, off screen, idle guests (two runs on pearOS):

| scene | Mac VM Metal | Mac VM software | pearOS Metal | pearOS software |
|---|---|---|---|---|
| 8 windows moving | 24.6 | 26.1 | 23.5 to 26.5 | 29 to 37 |
| small damage | 14.3 | 2.9 | 3.9 to 4.0 | 2.4 to 3.4 |
| glass, a window moving below | 18.1 | 486 | 23 to 24 | 81 to 90 |

**Blank icons and pale widgets are not the compositor's.**  After a sign-in the programs draw their icons and widgets for some minutes (IconServices draws on the CPU, over lavapipe);
the software picture of the same moment (`WSD_METAL_DEBUG`, `PATH.sw.ppm`) shows the same blanks.  Do not set `PEAR_METAL_SOCKET` to `pear-metal-gl` for the whole system: it lacks
function constants, and IconServices then draws nothing.

The image now has the compositor: `macho-bsd.sh` builds `compositor_metal.m` on FreeBSD (declarations in `src/compat/Metal/Metal.h`) and `iso/build.sh` puts `compositor.metal` beside the
server; `wsbsd_compositor="metal"` in `/etc/pearos.conf` selects it.  The image's Metal helper is `pear-metal-helper` (Vulkan, on lavapipe in a VM without Venus); `pear-metal-gl` is not
in the image.  **Not measured: the desktop over `pear-metal-helper`** (the figures above are over `pear-metal-gl`).  The server asks for the device once: started before the helper listens,
it stays in software.

**Deviation from the Mac:** its window server always composites with Metal on the GPU; ours composites on the CPU by default.

Open: zero copy, pipelined commits, the glass luminance is not reported back from the Metal path, nothing restarts a server that crashed (the Mac's launchd does, and the sessions end).

## The move, stage by stage (started 2027-01-01)

The image builds both, and since 2027-01-02 the Mach-O one is the default (`wsbsd_windowserver="macho"` in `/etc/pearos.conf`; `native`
selects the FreeBSD one, which is also started when the Mach-O one does not come up).

| stage | what | state |
|---|---|---|
| 1 | portable core (server, SkyLight handlers, software compositor) as x86_64 Mach-O | done: `make macho`, `test/macho/` |
| 2 | display through a FreeBSD helper (`WindowServerDisplay`, `-b bridge`) | done for picture and pointer plane |
| 3 | client connections as on the Mac | the server registers `com.apple.windowserver.active` itself (`-m`, `src/mach_front.c`), no `wsbridge`; the messages are still the ones `wsbridge` translated, not all of Apple's MIG |
| 4 | compositor on Metal | in the image behind `wsbsd_compositor="metal"`; software is the default (faster here) and the fallback |
| 5 | input (keyboard, mouse, touchpad), console switching | input done through the HID event system ([WINDOWSERVER-INPUT.md](WINDOWSERVER-INPUT.md)); console switching done in the display helper (not tried from the keyboard) |
| 6 | glass | QuartzCore's glass shaders in the Metal compositor |

![the desktop of pearOS on the Mach-O WindowServer](windowserver-macho-desktop.png)

*pearOS test VM (virtio-gpu, KMS): login and desktop drawn by the Mach-O WindowServer into the scan-out buffers that `WindowServerDisplay`
shares with it.  The sign-in was typed with `wsclick` / `wskey`: the picture is older than the hardware input.*

**Stage 1.**  The code needed few changes: who is at the other end of a socket and what program a process is moved to `src/peer.c` (FreeBSD
sysctl, Darwin libproc), and darwinator answers `LOCAL_PEERPID` (FreeBSD has `LOCAL_CREDS` under that number, so the process was 0).
Protocol tests with both ends Mach-O on pearOS (`sh test/macho/check.sh`): 12 of 13 pass.  `test_props` fails 3 checks of the active event
tap; the native FreeBSD server of the test image fails the same 3 with the Mach-O client, so the fault is not in the Mach-O server.  Cause
not found.

**pearOS' kernel has darwinator built in** (`kern.ident` PEAROS): a new `darwinator.ko` in `/boot/modules` does nothing there.  The
`LOCAL_PEERPID` fix was checked with a GENERIC kernel and the new module, and reaches the image with the next kernel build.

**Stage 3.**  `src/mach_front.c` is `wsbridge`'s translation inside the server (two threads: one serves the Mach port, one turns event
channel readability into a Mach message).  The server checks `com.apple.windowserver.active` in with the launchd of the system, so that
launchd must exist before the server and stay: `wsbsd_launchd` starts it at boot, the session adds its services to it with
`launchd-mach -l` (`d/darwin/launchd/README.md`) instead of starting a new one.  The HID event system, which the server hosts, needs the
same: this is what gives the login window input.  `pear-hid-evdev` is loaded by `macdesktop` right after the server.

The 3 failing `test_props` checks of the active event tap were the Mach-O client's: its event channel waited about 5 ms whatever timeout
was asked.  The camera / microphone indicator now reads the entitlement on the Mach-O side too (`proc_pidpath` + `getxattr`); not tried
with an entitled program.

**Stage 2.**  `include/ws_display.h` is a private driver boundary (the Mac's window server uses I/O Kit here).  With DRM the helper hands out
the two dumb buffers and a present is a page flip (no copy between the processes); with the vt framebuffer or the memory display the server
draws into shared memory and the helper copies what changed.  `src/backend_bridge.c` has the same interface as the KMS backend, so `wsd.c`
drives it unchanged.  Only root and the user given with `-u` may connect: the DRM descriptor gives full control of the display.  CI (FreeBSD)
runs `test/run_display.sh` with the memory display.

Trying it on a test VM: put the Mach-O server at a path whose command line still contains `WindowServer -b kms` (the session script looks for
exactly that and otherwise removes the socket), start `WindowServerDisplay` first, and append `-b bridge -c <helper socket>`.

**Frame times against the FreeBSD server** (2027-01-02, `bench_fps`, test VM without GPU: 1920x1080, software compositor in both,
console framebuffer; 3 runs of 10 s, mean frame ms per run; host load about 13).  The FreeBSD server is the test image's build, older than
the Mach-O one.

| scene | FreeBSD server | Mach-O server (through `WindowServerDisplay.fb`) |
|---|---|---|
| 4 windows with glass and shadows, moving | 591, 389, 475 | 369, 395, 353 |
| 8 plain 900x610 windows, moving | 91, 98, 79 | 72, 64, 83 |

The Mach-O server is not slower in software; both are far from smooth with glass on the CPU.

Missing besides the stages above: VNC and screenshots were not compared; only virtio-gpu was used.
