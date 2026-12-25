# Solarium (Liquid Glass)

Repository: github.com/pearOS-bsd/Solarium (layer 3, above QuartzCore, below AppKit; BSD-2). Documents in its `docs/`.

## What works

* The window server draws Control Center's glass with QuartzCore's `glass_background_sdf_lpf` shader
  (`WindowServer/src/glass_gpu.c`, uniforms decompiled). Light and dark mode match the Mac within 6 per channel
  (`docs/CONTROLCENTER-GLASS.md`).
* Without Metal, the GL compositor runs the same shader as GLSL ES 3.00. `macdeps` (`glass-shaders.sh`,
  `tools/msl2gles.py`) makes it from the user's own metallib.
* The image enables the glass path by default (dyld's extended version map and the Finder linked against SDK 26.0).

## What is known about Apple's implementation

* `CASDFLayer` with effects (`CASDFGlassDisplacementEffect`, `CASDFGlassHighlightEffect`), defaults read from the real
  classes (`tools/sdf-defaults.m`).
* `CA::OGL::GlassBackgroundFilter::render` in QuartzCore: about 50 numeric filter keys with Apple's defaults, packed into
  the shader constants.
* The 18 glass Metal shaders (`glass_background*`, `glass_foreground*`, `displacement_map`, `sdf_gen_*`) translate to
  valid SPIR-V with metal2vulkan (GPL/LGPL, used only as a tool).

To repeat: copy the dyld cache from the Mac, `ipsw dyld extract <cache> QuartzCore`, open it in REA; copy the metallib
files from the Mac (never commit them); build `metal2vulkan` and use `spirv-val` from SPIRV-Tools v2026.4 (older ones
lack the FMA capability).

## Missing

Key names, `GlassForegroundFilter`, the AppKit mapping of `NSGlassEffectView` / `GlassMaterialProvider`.
