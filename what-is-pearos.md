# What is pearOS BSD?

pearOS BSD is an open-source implementation of macOS on FreeBSD. It uses the same protocols, programming interfaces and file formats as macOS, so that Mac programs can run on it and our parts can take the place of Apple's.

It has a Mac-style desktop (menu bar, Dock, Finder, windows, Control Center) and runs some Mac apps.

## How it works

1. A FreeBSD kernel module, `darwinator`, lets FreeBSD run Mac programs. Apple's open-source `dyld`, built by us, loads them.
2. Our window server, `WindowServer`, speaks the same window protocol as the Mac's.
3. The libraries Mac programs use are being rebuilt one by one, including AppKit.

## What it does not contain

No file made by Apple is in the repositories or the image. Most Mac libraries are not rebuilt yet, so a running desktop still takes them from a disk you make from your own Mac with `macdeps`. See [Running without a Mac](development/NO-MAC-INVENTORY.md).
