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

### Measured in the second round (2026-12-18, Mac VM, accessibility tree and screenshots)

Window top is y = 95 (the first round wrote 111); height 446 for Introduction and Options, 463 for the pages with "Create".

- Options choices, in order: "Create a certificate for yourself", "Create a Certificate Authority (CA)", "Use your CA to create a certificate for someone else", "Request a certificate from an existing CA", "Set the default CA", "View and evaluate certificates".
- Create a Certificate Authority (CA): page "Create Your Certificate Authority", "Please specify some information about your CA:", the text "You are about to create a root certificate authority that will issue S/MIME certificates. The key pair created will be 2048-bit RSA. If you want to change these defaults, click "Let me override defaults."", Name "<full name>'s CA", Identity Type "Self Signed Root CA", User Certificate "S/MIME (Email)", "Let me override defaults" (unticked), "Make this CA the default" (ticked), "Email from:" combo box ("Required"), Go Back, Create.
- Use your CA ...: alert "There are no configured Certificate Authorities. You first need to create one using the 'Create a Certificate Authority' option." with OK (no CA is configured on the VM).
- Request a certificate...: page "Certificate Information", "Enter information for the certificate you are requesting. Click Continue to request a certificate from the CA.", User Email Address (combo), Common Name (full name), CA Email Address, "Request is:" "Emailed to the CA" / "Saved to disk", "Let me specify key pair information", Go Back, Continue.
- Set the default CA: page "Set The Default Certificate Authority", "Please select a Certificate Authority (CA) from the list. Your selection will become the default CA.", a list, "Add a Certificate Authority...", Learn More..., Go Back, Continue.
- View and evaluate certificates: page "Viewing and Evaluating Certificates", "To evaluate certificates, first select the appropriate trust policy.", radios "S/MIME (Secure Multipurpose Internet Mail Exchange)" (Email Address field), "SSL (Secure Sockets Layer)" ("Ask Host For Certificates", Host Name field, "(example: https://www.example.com/)"), "Generic (certificate chain validation only)" (selected), "Code Signing".
- "Let me override defaults" on the self-signed page turns Create into Continue. Continue shows the alert "You are about to create a self-signed certificate." / "A self-signed certificate does not provide the security guarantee of a certificate issued by a Certificate Authority. Before your self-signed certificate is accepted, the recipient will be asked to confirm that they wish to trust and accept it." (Cancel, Continue). Then the pages: "Certificate Information" (Serial Number 1, Validity Period (days) 365, Valid From "Today, <time>", Valid To "<date>, <time>"), "Certificate Information" (Email Address combo, Name (Common Name), Organization, Organizational Unit, City (Locality), State/Province, Country or Region combo with the region code), "Key Pair Information" (Key Size "2048 bits", Algorithm "RSA"), "Key Usage Extension" (Include Key Usage Extension, "This extension is critical", Capabilities: Signature, Non Repudiation, Key Encipherment, Data Encipherment, Key Agreement, Certificate Signing, CRL Signing, Encipher Only, Decipher Only; Signature and Key Encipherment ticked), "Extended Key Usage Extension" (Any, SSL Client Authentication, SSL Server Authentication, Code Signing, PKINIT Client/Server Authentication, Email Protection ticked), "Basic Constraints Extension" (Include Basic Constraints Extension, unticked). More pages follow; they were not reached.

## Ours, second round

All five other choices open their measured pages (texts and positions from the accessibility tree); the override flow is written up to Basic Constraints Extension. Continue / Create on the CA, request, default-CA and evaluation pages and Continue after Basic Constraints show "This step is not written yet" (an honest alert, nothing is created). Creating a certificate for yourself (default path) is the only one that creates anything. The window top and the heights were corrected to the measured ones.

Verified on the Mac VM: the Create a Certificate Authority page matches the original's elements and positions (accessibility tree) and "Use your CA" shows the same alert text. The other pages were compared in screenshots in the verification pass below (the override flow pages after "Let me override defaults" were measured on the original but their screenshots were not compared one by one).

### Verification pass (2026-12-18, Mac VM, screenshots of original and ours, same click sequence)

Original and ours were driven through Options -> every choice (alert OK, Go Back) and the override flow, with a screenshot and an accessibility dump of each page (pictures `certificateassistant-{request,setdefault,evaluate,create}[-full].png` ours, `certificateassistant-apple-{request,setdefault,evaluate}-full.png` original). The first measurement was partly wrong: the radio buttons of the choices after "Use your CA" were never pressed because the loop left the Options page, so the "original" pages 3 to 5 were the Options page. Fixed in the harness (it checks for the Options page before pressing a choice).

Found and fixed:

- the white box around the page has a grey line (170/255) in the original, ours was almost invisible;
- the Request and Evaluate pages use small controls in the original (11 point labels and fields, 16 high radios and boxes), ours had 13 point;
- the Request page fields show the placeholder "Required" (User Email Address and CA Email Address);
- the list of "Set the default CA" has no column header and a permanent scroll bar (original list 381 x 134);
- the "no configured Certificate Authorities" alert uses the caution style (yellow triangle with the app icon);
- the window is 462 high on every page after Options in the original (ours 450 or 467 before).

Still different: the original draws a faded certificate picture on the left (Apple artwork, blank in ours), body text sits 3 to 5 points lower in ours (the original's run measured the window at y 94, earlier runs at 95), the original's window height was 467 on the Create page in an earlier run and 462 in this one (not explained).

## Not done

- The pages after Basic Constraints Extension, the final Create of the override flow, CA creation, certificate requests (CSR files), evaluation, "Open CSR..." and "Open CA Configuration File..." (File menu items).
- Pop-up items of Identity Type and User Certificate other than the shown values, the Key Size list.
- The artwork on the left is Apple's, so it is blank in ours.
- The alert screenshot after Create was not looked at.
