# pearOS BSD documentation

Start here:

| | |
|---|---|
| [What is pearOS?](what-is-pearos.md) | in plain words |
| [Run a Mac app](run-a-mac-app.md) | `open Notes.app` and what to expect |
| [How the pieces fit](architecture.md) | the picture, one line per repository |
| [Build the image](build-the-image.md) | from the sources to a bootable ISO |
| [Running without a Mac](development/NO-MAC-INVENTORY.md) | what is still taken from a Mac |
| [The 18 points](development/LIST-18.md) | what is left before no Mac file is needed, easiest first |
| [Cache-free items](development/CACHE-FREE.md) | ICU data, feature flags, time zones and other files built by us |
| [System Settings](development/SYSTEM-SETTINGS.md) | how it works and what ours does |
| [System Integrity Protection](development/SIP.md) | what macOS protects, how pearOS does it, and its limits |
| [ABI completeness](development/ABI-COMPLETENESS.md) | exported names each library defines |
| [Kernel gaps](development/KERNEL-GAPS.md) | what the kernel still lacks against XNU, ordered by what blocks programs |
| [Camera, privacy indicator](development/PRIVACY-INDICATOR.md) | camera access and the green dot |
| [Development](development/) | all other documents |

Every repository has its own README with how to build it.  The list of repositories is in [development/REPOS.md](development/REPOS.md).
