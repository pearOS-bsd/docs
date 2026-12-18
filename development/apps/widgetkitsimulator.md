# WidgetKit Simulator (apps/widgetkitsimulator)

Original: `com.apple.widgetkit.simulator` 1.0, measured on the Mac VM (macOS 26.7.2), 2026-12-18.

## Measured

- One window "Choose a Widget", 800 x 500 at (240,82). Left: source list headed "Applications" (icon and name per app). Right: widget list (empty on the VM even with a row selected). Bottom: Cancel and Open (disabled).
- 55 widget extensions in app PlugIns and in `/System/Library/ExtensionKit`. The list shows apps, not the ExtensionKit ones.

## Ours

Same layout, with an NSSplitViewController sidebar. The source list is built from `.appex` bundles whose `NSExtensionPointIdentifier` is `com.apple.widgetkit-extension`, in `/Applications`, `/System/Applications` and its Utilities folder, `/System/Library/CoreServices` and `~/Applications`. Icons come from each app. With none installed, both lists are empty.

## Not written

- The preview window that Open creates (not measured; Open stays disabled), timelines, and the content of the widget list (the original's stayed empty on the VM).
- The Contacts row, the sort order and the exact set of apps were not compared.
- Our title is left-aligned and Apple's is centred.
