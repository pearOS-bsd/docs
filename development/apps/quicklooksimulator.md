# Quick Look Simulator (apps/quicklooksimulator)

Original: `com.apple.quicklook.QuickLookSimulator` 1.0, inside `QuickLookUI.framework`, measured on the Mac VM, 2026-12-18.

## Measured

No window at launch. Menus: Quick Look Simulator, File, Edit, Format, View, Window, Help (the full item lists are recorded). `open -a` with a text file also gave no window, so how Apple's app receives a file is not known.

## Ours

No window at launch. File > Open... (also New) chooses files. Each file opens a window titled with the file name, holding a QLPreviewView; a text file rendered on the VM. Menu titles as measured.

## Not written

Window size and toolbar of the original, the contents of Open Recent, Save, Print and the Format items.
