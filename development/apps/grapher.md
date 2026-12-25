# Grapher

Source: `apps/grapher`. Bundle id `com.apple.grapher`, version 2.8. Public AppKit.

## The original

A "New Graph" window (472 x 351) with 2D and 3D templates. Documents are `.gcx` files in the old NSArchiver typedstream format of private classes, not decoded. The graph window and equation entry have not been observed.

## Ours

New Graph with the 2D templates Default, Margins, Classic, Polar, Lin-Log, Log-Log and White. The graph window (640 x 512, our size) takes `y=f(x)`: `+ - * / ^`, implicit multiplication, trigonometric, hyperbolic, exp, ln, log, sqrt, abs, floor, ceil, sgn, pi, e. Drag pans, pinch zooms.

```sh
sh grapher/build.sh OUTDIR
```

Missing (menu items disabled): opening and saving, export, printing, examples, 3D, parametric, polar, implicit and vector definitions, the equation palette and inspectors.
