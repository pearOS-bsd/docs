# Script Editor (apps/scripteditor, branch feature/scripteditor)

Our `Script Editor.app` (`com.apple.ScriptEditor2`), AppKit + OSAKit.  The first version (a351721, another agent) was compared on the Mac VM.  Added on 2026-12-16, **builds and starts on the Mac VM, merged to apps main; our menu tree diffed equal to the original apart from items AppKit adds itself (Open Recent, Window items), which were then removed from the spec and not re-dumped**: the original's complete menu tree (`common/MenuSpec.h` + `src/MenuSpecData.h`, read from the original with the accessibility API: File with New from Template / Open Dictionary / Export / Revert, Edit with Find, Spelling, Substitutions, Transformations, Speech, View with Hide Description / Show Result / Show Log, Script with Run in Foreground and Run Application, Font, Format, Window with Log History / Library, Help), window frame 700 x 682 at 20,34 (the original's), the second toolbar group (results / accessory view), find bar, own icon.

Measured: the original's window `Untitled` is 700 x 682 at 20,34; the first build of ours was 700 x 698 at 20,31 (fixed in code, not re-measured).

Not done: syntax colouring, element popup contents, Record, Stop of a running script, Dictionary browser and Open Dictionary, Library window, Settings window, New from Template contents, pretty printing after compile, Export, version browser.
