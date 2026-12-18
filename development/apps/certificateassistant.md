# Certificate Assistant (apps/certificateassistant)

Original: `com.apple.CertificateAssistant` 5.0 (55202), measured on the Mac VM, 2026-12-18.

## Measured

Window 616 x 446 at (332,111). Pages:

- Introduction.
- Options: six choices, Learn More..., Go Back, Continue.
- Create Your Certificate: Name, Identity Type "Self Signed Root", Certificate Type "S/MIME (Email)", "Let me override defaults", Create. This window is 463 high.

Menus: File (Open CSR..., Open CA Configuration File..., Page Setup..., Print...), Edit, Window. No Help menu.

## Ours

Same pages and frames. Create makes a 2048-bit RSA key and a self-signed certificate in the login keychain. It finds the private Security call (`SecGenerateSelfSignedCertificate`) at run time; this worked once on the VM.

## Not done

- The other five Options choices, "override defaults", other identity and certificate types, CSR and CA files.
- The artwork on the left is Apple's, so it is blank in ours.
- The alert screenshot after Create was not looked at.
