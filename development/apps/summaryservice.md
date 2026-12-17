# Summary Service

Our own `Summary Service.app` (apps/summaryservice, branch feature/summaryservice 71924c6, merged to apps main). Written 2026-12-17.

## Measured on the Mac VM (macOS 26.7.2)
- The empty window of Apple's Summary Service: frame 15,230, size 490 x 430.
- The service "Summarize" is declared in the bundle's Info.plist (NSServices).

## Ours
- Same bundle id and window frame as Apple's; the Summarize service is declared the same way.
- It produces a real extractive summary at a size chosen by the user (a slider), from text handed over by the Services menu or typed in.
- `--selftest` passes.

## Verified
- Built and run on the Mac VM with the vGPU boot; window frame compared by screenshot and System Events: equal.
- Pictures: summaryservice-empty, summaryservice-summary (Mac VM, not pearOS).

## Not verified
- Apple's summarising algorithm is not decoded: ours may choose different sentences.
- Calling Summarize from another application's Services menu was not tried.
- The full menu tree was not diffed against Apple's.
- Not run on pearOS.
