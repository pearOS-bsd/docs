# Installer

Source: `apps/installer`. Original `com.apple.installer` 6.2.0.

## The original

- Without a package: an Open panel. With one: window "Install <title>", 620 x 448.
- Steps: Introduction, Read Me, License, Destination Select, Installation Type, Installation, Summary. Destination Select is skipped with one volume.
- Read Me and License have Print... and Save...; License asks to Agree.
- Change Install Location opens Destination Select.
- Installing asks for the right `system.install.software`.
- Cmd-L opens the Installer Log window.

## Ours

The same windows and texts. The package is read with `pkgutil --expand`; installing runs `/usr/sbin/installer -target VOLUME` through Authorization Services.

Not verified: a complete install, the Summary and Conclusion pages. Packages without a Distribution file or with Customize have not been compared.
