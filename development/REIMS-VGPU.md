# reims-vgpu as the GPU of the pearOS VM: probe

Status 2027-01-01: **compute runs from the pearOS guest on the host's GPU.  Metal does not use the device yet.**

Source looked at: [steelbrain/reims-vgpu](https://github.com/steelbrain/reims-vgpu) `8188685`, licence
`GPL-2.0-or-later OR LGPL-3.0-or-later`.  No code of it is in any pearOS repository.  The probe program links its guest
sources in place and stays private; it is a derivative work and may only be published under that licence.

## What was run

- pearOS test image, 4 vCPU, 4 GB, on the reims QEMU with `-device reims-graphics-pci` beside `virtio-vga`, guest memory
  from `memory-backend-memfd` with `share=on`, `max-ram-below-4g=1G`.
- The guest sees `vgapci0`, `1234:5247`: BAR 0 registers (4 KiB), BAR 2 region (1 GiB), BAR 4 doorbell pages (4 MiB).
- A **FreeBSD userland process** (no kernel module) maps BAR 0 and BAR 2 with `PCIOCBARMMAP` on `/dev/pci`, builds the
  messages with the bundle's own `RgfxSerializer` / `RgfxEncoder`, and polls the completion rings.  It loads a
  `.metallib`, makes a compute pipeline, two shared buffers and a queue, and dispatches 1M threads.
- Host: Intel Iris Xe (TGL GT2).  Result: all 1,048,576 words right.

| submit to completion, 300 runs, two passes (ms) | median | p90 | min | GPU time |
|---|---|---|---|---|
| empty command buffer | 0.05, 0.09 | 0.16, 1.12 | 0.04 | 0 |
| 64 threads | 1.2, 1.0 | 3.2, 3.8 | 0.28 | 0.045 |
| 1M threads, 4 MiB | 2.9, 3.0 | 4.5, 5.0 | 0.93 | 1.85 |

The laptop was loaded (load about 13, a Mac VM and two other VMs on the same GPU).  The probe busy-polls; a driver that
sleeps until an interrupt will be slower.  Over virgl a command buffer costs at least about 11 ms
([WINDOWSERVER-MACHO.md](WINDOWSERVER-MACHO.md)).

**Not measured:** a render pass, a frame on screen, any comparison of the same workload with the Mac VM.  The Mac VM uses
the same device and host library, so its GPU times are the level to expect, not a level pearOS has beaten.

## What Apple's Metal needs to load the reims bundle

The bundle (`/Library/GPUBundles/reims-graphics.bundle`, class `RgfxMetalDevice`) is a subclass of Apple's private
`IOGPUMetalDevice`.  `PearMetalDriver` is a subclass of `MTLIOAccelDevice` instead and needs no kernel driver.

| need (from the kext's source) | pearOS today |
|---|---|
| IORegistry: `IOAccelerator` node with `MetalPluginName` = `reims-graphics`, `MetalPluginClassName` = `RgfxMetalDevice` | the mechanism exists (`darwinator/src/mach_ipc.c`, node `pear-gpu`) |
| user client type 5 (IOGPU base): selector 2 returns exactly 536 bytes, selector 0 exactly 64 | **missing**: every method of an unknown user client returns 16 zero bytes, so the base returns nil |
| user client type `'RGFX'`: features (3), device info (0x10b), open context (0x100), alloc/free (0x101, 0x102), queues (0x103, 0x104), submit (0x105), resource ids (0x106), wait (0x107), doorbell (0), surface blocks (0x109, 8, 9, 0x10c) | **missing**: `io_service_open` ignores the type; only IOSurfaceRoot and AppleKeyStore have real methods |
| the context's window: part of BAR 2 mapped into the process, plus its doorbell page | **missing** for a PCI BAR |
| IOSurface: one shared block per plane, CPU lock seeds, optionally the surface's guest pages in place | darwinator's IOSurface has none of these hooks; the copy path should be enough to start |
| user client type 4 (display pipe) | only for display; not needed for compute and off-screen render |

Whether `IOGPUMetalDevice` makes further calls on pearOS is not known: it was not run.  The bundle builds only on a Mac
(`make -C guest/bundle`); upstream carries it inside `RgfxGate.kext`.

## Two ways to use it

1. **A helper behind `PearMetalDriver`'s socket** (as `gl/` does for OpenGL): a FreeBSD program drives the device as the
   probe does.  No kernel work, no IOGPU.  Only the Metal that `PearMetalDriver` forwards; surfaces are copied through
   the region.  Needs the translation of the socket protocol to the serialiser and encoder, and a screen path.
   Estimate: 2 to 4 agent sessions to a window server frame.
2. **Their bundle under Apple's Metal**, as on their Mac guest: a FreeBSD driver for `1234:5247` (PCI, MSI-X, control
   ring, blocks, contexts, queues, mapping into the process, sleep until completion) and the two user clients in
   darwinator.  Their kext is large, but display, OpenGL, video and in-place surfaces can be left out by not offering
   their feature bits.  Estimate: 3,000 to 5,000 lines of C, not verified; 1 to 2 weeks of agent work for compute, more for
   surfaces and the window server.

## Helper (2027-01-02)

Option 1 is built: <https://github.com/pearOS-bsd/pear-metal-reims> (GPL-2.0-or-later, reims-vgpu's guest serialiser in
`upstream/`, FreeBSD CI).  `pear-metal-reims [socket]` takes the place of `pear-metal-gl` behind `PearMetalDriver`; the GL
helper stays the fallback.  Tested in the pearOS VM under the reims QEMU (host Iris Xe):

- Metal tests compute, render, raster, parallel, nocopy, msl and surface pass.  Argument encoders and dynamic libraries
  are not implemented.
- The Mach-O `WindowServer` composes the desktop with Metal and shows it through `WindowServerDisplay` (framebuffer).
- `metal_compare`, 1920x1080, host load 16-22, desktop running: 8 windows moving 18-22 ms (OpenGL helper 39 ms), glass
  22-37 ms.  The Mac VM takes 7.4 ms for 8 windows.  The goal of beating it is not met: the GPU is busy under 1 ms of
  these times, the rest is the round trip and the copies between program memory and the device region.
- Open: with Metal frames some Finder icons are missing and widgets look faded (correct in software composition); the
  cause (helper or compositor) is not known.  Some QuartzCore pipelines (`custom_fn`, `quad_vertex`) are still refused.

## Apple's way (owner decision 2027-01-02)

Target: Apple's `Metal.framework` loads the reims guest bundle, which talks to a FreeBSD driver through IOKit user
clients.  The helper and OpenGL stay as fallbacks until then.  First stage, tested in the pearOS VM:

- `pear-metal-reims/kernel` (`reimsgfx.ko`, GPL): attach, BAR mapping, MSI-X, a ring 0 round trip (386 us to 8 ms).  It
  needs `BUS_PROBE_VENDOR` and `devctl set driver -f`, because `vgapci` takes every display device.
- The first crash, in `IOGPUDeviceCreateWithOptions`, was ours: `darwinator` answers every unknown user client method
  with 16 zero bytes, so IOGPU read stack garbage as the number of heaps in the 536-byte device information (method 2).
- `darwinator` branch `feat/iokit-provider`: a driver module registers as the provider of a node class
  (`src/darwinator_uc.h`: open, methods, close); `reimsgfx` does that for `IOAccelerator`, and the node then names the
  `reims-graphics` bundle and `RgfxMetalDevice`.  The test tracer is gone.
- Tested on the GENERIC 14.5 kernel with `darwinator.ko` and `reimsgfx.ko` loaded by the loader (the driver wins the
  device over `vgapci`, no `devctl`): Apple's Metal loads the bundle, `IOGPUMetalDevice` initialises (IOGPU methods 0,
  2, 5), the bundle gets features and device information, then asks method 256 (open context).
- To do, in the driver: context with its window of the region mapped into the process, resource ids, blocks, queues,
  submit, completions, surfaces (`RgfxAcceleratorUserClient*.cpp` in reims is the model).  The methods run under
  `darwinator`'s global lock: a waiting method must drop it first.
- The reims bundle has to be copied to `/System/Library/Extensions` after each boot of the test image.

### State 2027-01-02: Metal works on Apple's path

- `pear-metal-reims/kernel` serves the IOGPU client and the `RGFX` client (context, region blocks, resource ids, queues, submit, doorbell, completion waits). darwinator (main) hands a registered driver's class to it (`darwinator_uc.h`) and drops the Mach IPC lock while a method runs.
- The bundle is built from reims-vgpu 8188685 on the `xcode-27` runner (it needs the macOS 27 SDK), release `bundle-8188685` of pear-metal-reims; `iso/build.sh` installs it in `/Library/GPUBundles` with `reimsgfx.ko`.
- Tested on the PEAROS kernel: device, queue, buffer, texture, compute, render, IOSurface render. The compositor (`metal_compare`) runs with a precompiled `compositor.metallib` (`tools/mkair.m`, `tools/mklib.py`); there is no `MTLCompilerService`, so source compilation fails.
- Not served: shared surface blocks (method 265), pages blocks, shared events, optional calls. A process has the whole region mapped (the Mac's kext maps only its own blocks).
- Open: on PEAROS kernels built from darwinator main f8080cd, with or without this driver, desktop processes crash in a loop (fault address 0x50; Finder menu and desktop icons missing). The 14.5p5-5 release kernel does not. Mach-O WindowServer with the Metal compositor on screen was not re-tested.

## Risks

- **Licence.**  The wire header, serialiser and bundle are GPL/LGPL.  A kernel module or helper that includes them cannot
  be BSD-2-Clause.  The helper has its own GPL repository (owner, 2027-01-01).
- **Only our own VMs.**  It needs the patched reims QEMU on a Linux host with Vulkan.  Other hypervisors and real
  hardware get nothing from it.
- The protocol is beta and versioned as one set (device, driver, bundle): each upstream update moves all three.
- `/dev/pci` mapping is for root; memory of the device is shared by everything that maps BAR 2.

## Running the probe again

Private files in `~/.pear/work/reims` on the development laptop: `vm.sh start`, then `push.sh tc` (needs FreeBSD's
`base.txz` unpacked in `tc/`), `push.sh src`, and `reims-probe 4 tests/shaders/compute_add.metallib` in the guest.
No CI: the probe is in no repository (the helper is, with CI).
