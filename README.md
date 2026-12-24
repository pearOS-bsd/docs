# pearOS BSD — documentation

Start here:

| | |
|---|---|
| [What is pearOS?](what-is-pearos.md) | in plain words |
| [Run a Mac app](run-a-mac-app.md) | `open Notes.app` and what to expect |
| [How the pieces fit](architecture.md) | the picture, one line per repository |
| [Build the image](build-the-image.md) | from the sources to a bootable ISO |
| [Running without the cache disk](development/CACHE-FREE.md) | status list of the plan (items 1 to 7), ICU data and feature flags: what the Mac's programs read and how we checked ours |
| [Roadmap: no Mac needed](development/NO-MAC-ROADMAP.md) | what still comes from a Mac and the steps to replace it |
| [System Settings](development/SYSTEM-SETTINGS.md) | how Apple's works, where our SwiftUI and ExtensionKit stand, the plan |
| [System Integrity Protection](development/SIP.md) | what macOS protects, how pearOS does it, and its limits |
| [ABI completeness](development/ABI-COMPLETENESS.md) | how many of Apple's exported names each of our libraries defines, and the script that counts them |
| [Camera, privacy indicator](development/PRIVACY-INDICATOR.md) | design: camera daemon that fails closed, green dot drawn by WindowServer, kernel device rule |
| [Development](development/) | the notes of the developers: repositories, gaps, the Dock, the UI measurements |

Every repository has its own README with how to build it.  The list of repositories is in [development/REPOS.md](development/REPOS.md).
