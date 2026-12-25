# Run a Mac app

```sh
open Notes.app                     # start an app from its bundle
open -a TextEdit /path/file.txt    # open a file with an app
open /path/file.txt                # open with the default app
```

TextEdit opens documents and takes typing. Stickies works. Apple's Calculator and most of our applications open a window. Their behaviour is mostly not tested.

Not working: SwiftUI apps (SwiftUI [compiles but does not run](development/SWIFTUI.md)), Chess, and programs that wait for an Open panel, such as QuickTime Player and Installer. Third-party apps are not tested as a group.

The status of each application is in [Our applications on pearOS](development/APPS-ON-PEAROS.md).

## Where the files come from

Apple's applications and the system libraries in the *dyld shared cache* are copied from your own Mac with `macdeps`. They are never part of this project's repositories. AppKit on pearOS is Apple's, from the cache; see [Running without a Mac](development/NO-MAC-INVENTORY.md) for what is ours.
