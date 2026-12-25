# Certificate Assistant

Source: `apps/certificateassistant`. Original `com.apple.CertificateAssistant` 5.0.

## The original

Window 616 x 446 (462 on pages after Options). Introduction, then Options:

1. Create a certificate for yourself
2. Create a Certificate Authority (CA)
3. Use your CA to create a certificate for someone else
4. Request a certificate from an existing CA
5. Set the default CA
6. View and evaluate certificates

With no CA configured, choice 3 shows "There are no configured Certificate Authorities." With "Let me override defaults" the self-signed path asks, in order: serial number and validity (365 days), name fields, key pair (2048 bits, RSA), Key Usage, Extended Key Usage, Basic Constraints and more. Menus: File (Open CSR..., Open CA Configuration File..., Page Setup..., Print...), Edit, Window.

## Ours

The same pages for all six choices and the override path up to Basic Constraints. Only "a certificate for yourself" with default settings creates something: a 2048-bit RSA key and a self-signed certificate in the login keychain, using `SecGenerateSelfSignedCertificate` found at run time. The other Continue and Create buttons say "This step is not written yet".

Missing: the pages after Basic Constraints, CA creation, certificate requests, evaluation, the two Open items, the other pop-up values. The picture on the left is Apple's and stays blank.
