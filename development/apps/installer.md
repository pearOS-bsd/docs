# Installer (apps/installer)

Original: `com.apple.installer` 6.2.0, measured on the Mac VM, 2026-12-18.

## Measured

- Without a package: an Open panel, 888 x 448.
- With a `pkgbuild` test package: window "Install Test", 620 x 448 at (330,120). Steps: Introduction, Destination Select, Installation Type, Installation, Summary.
- Introduction: "Welcome to the Test Installer".
- Installation Type: "Standard Install on "Untitled"", "This will take 1 KB of space on your computer."
- Destination Select is skipped when there is one volume.

### Measured in the second round (2026-12-18, Mac VM)

Test package: `pkgbuild` component + `productbuild --distribution` with Welcome.html, ReadMe.html, License.txt, Conclusion.html resources and `customize="never"`.

- Window title "Install <distribution title>" (so "Install Install Test" for the title "Install Test"); steps listed: Introduction, Read Me, License, Destination Select, Installation Type, Installation, Summary.
- The pages show the package's own files as rich text (HTML in Times, plain text in the system font). Headings: Welcome "Welcome to the <title> Installer", Read Me "Important Information", License "Software License Agreement".
- Read Me and License have "Print..." (516,530) and "Save..." (616,530) buttons (90 x 26) left of Go Back (767,529, 77 x 26) and Continue (850,529, 81 x 26).
- Continue on License: sheet "To continue installing the software you must agree to the terms of the software license agreement." / "Click Agree to continue or click Disagree to cancel the installation and quit the Installer." with "Read License", "Disagree", "Agree".
- Installation Type: "Standard Install on "Untitled"", the size text, and "Change Install Location..." is ENABLED (the first round wrote "disabled": wrong). It opens Destination Select: heading "Select a Destination", top box "Select the disk where you want to install the Install Test software.", the volumes (name bold, "235.3 GB available", "274.67 GB total"; the Cryptex volume is dimmed with a warning badge: "3.1 MB available", "4.2 MB total"), bottom box "Installing this software requires 1 KB of space." and "You have chosen to install this software on the disk "Untitled".". Go Back is dimmed there.
- Install: moves to Installation ("Installing <title>", progress bar, "Preparing for installation...") and then SecurityAgent asks: "Installer is trying to install new software. Enter your password to allow this.", user "Alexandru Balan", Password, buttons "Install Software" and "Cancel". The right is `system.install.software` ("Checked when user is installing new software.", admin group).
- Cmd-L: window "Installer Log" (1244 x 220 at (18,497)), pop-up "Show Errors Only", print and save icon buttons, search field "Search"; it lists system log lines such as "Failed to load specified background image" and softwareupdated messages.

### Ours, second round

Same windows and texts, near pixel-equal. The package is read with `pkgutil --expand`. Install runs `/usr/sbin/installer` through Authorization Services, with progress.

Written from the measurements: the Welcome / Read Me / License pages show the package files as rich text with Print... and Save... on the two last, the Agree sheet, Change Install Location opens the Destination Select page with the real volumes (free and total space), Install moves to the Installation page first and then asks for `system.install.software` with the measured prompt, the volume chosen is the `installer -target`, Cmd-L opens the Installer Log window (own log lines, "Show Errors Only" filter and search).

Verified on the Mac VM against the original (same package, same steps, screenshots): Read Me and License pages and buttons, the Agree sheet text and buttons, Installation Type with the enabled Change Install Location, the Destination Select page (first version, layout close; the labels were then changed to truncate in the middle), the password prompt text, the Installer Log window opens.

## Not done or not verified

- The real install run (the original's password dialog could not be answered over ssh, the prompt appears in both), the Summary and Conclusion pages after an install, the Save... file format (ours writes RTF), the other items of the log pop-up, the dialog's "Install Software" button label and icon (ours shows "OK" and a plain lock because the right's own strings are not used), the green-arrow drive icon of the original (ours puts a green arrow badge on the volume icon).
- Packages without a Distribution (component only) and with several choices (Customize) were not measured.
