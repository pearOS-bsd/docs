# Mail (apps/mail)

Our `Mail.app` (`com.apple.mail`, executable `Mail`, version 16.0 / 3864.700.51.1.4 as the original on macOS 26.7.2).  Objective-C, AppKit, one file (`apps/mail/src/main.m`), no private frameworks.  It has **no mail account support**: no IMAP, no SMTP, no daemon.

## What the original is (measured on the Mac VM, macOS 26.7.2, 2026-12-16)

* SwiftUI + AppKit, 6505 KB, sandboxed, 43 mach names in the exceptions (`com.apple.email.maild`, `com.apple.email.AccountsUISupportService`, `com.apple.aa.daemon.xpc`, `com.apple.icloudmailagent.secret.xpc`, `com.apple.ak.privateemail.xpc`, `com.apple.proactive.PersonalizationPortrait.Contact`, `coreduetd`, `biome`, the Apple Intelligence services and others): the mail engine is `maild` and its helpers, not the app.
* Without an account: viewer window `Mail.messageViewer.window.1`, title "Inbox (Read Only)", 896 x 560 pt at (192, 66); sidebar 208 pt (`MailboxesOutlineView`: Favorites with Inbox and Sent, Smart Mailboxes), message list 327 pt (`Mail.messageList`), pane 360 pt ("No Message Selected"); toolbar: Sidebar, Filter, View Options, New Message, Reply / Reply All / Forward group, Archive / Delete / Junk group, more, search.  Over it the **Add Account** sheet (470 x 416 at 405, 138): heading, "Enter your email address", field `emailAddressTextField`, "Sign in to your mail account provider or choose from a list.", Continue, Help, Cancel.
* Menus: Mail, File (New Message, New Viewer Window / Tab, Open Message, Close, Save, Save As..., Attach Files..., Save Attachments..., Insert From iPhone or iPad, Quick Look Attachments..., Import Mailboxes..., Export as PDF..., Print...), Edit, View, Mailbox (Get New Mail, Synchronize, ...), Message (Send, Reply, Reply All, Forward, Redirect, Mark as Read, Move to Junk, Flag, Archive, ...), Format, Window, Help.
* Bundle: URL schemes `mailto`, `message`, `mail-pref-pane`; document types `com.apple.mail.email`, `com.apple.mail.emlx`, `com.apple.mail.emlx.part`, `com.apple.mail.mbox`, imapmbox, ewsmbox.  No preference domain exists before the first run.

## What ours does

* The same window (896 x 560 at 192, 66), unified toolbar with the same groups, sidebar, list and pane in the same sizes, title "Inbox (Read Only)" and the same Add Account sheet at the same place on start.  Continue says plainly that there is no IMAP / SMTP client; Cancel closes the sheet.
* Mailboxes on disk in Apple's layout: `~/Library/Mail/V10/pearOS-Local/<Mailbox>.mbox/Messages/<n>.emlx` (`.emlx`: byte-count line, the RFC 5322 message, a property list with `flags`; flags read 1, answered 4, flagged 16, draft 64 as remembered from the format, not checked against Apple's files).  Mailboxes: Inbox, Drafts, Sent Messages, Junk, Deleted Messages, Archive (the sidebar calls them On My Mac).
* Messages arrive by File > Import Mailboxes... (mbox, `From ` separators), by opening an `.eml` or `.emlx`, or by copying `.emlx` files in.  MIME reader: header folding, RFC 2047 encoded words, quoted-printable and base64 bodies, charsets by IANA name, multipart (alternative text preferred, HTML reduced to text), attachment names listed.
* List rows (sender, time or date, subject, two lines of preview, blue dot when unread), message pane (sender, subject, To, date, attachments, text), Reply, Reply All, Forward (quoted text, "Re: " / "Fwd: "), Archive, Delete (to Deleted Messages, then removed), Junk, Mark as Read / Unread, Flag, unread filter, search, Dock badge with the unread count.
* Compose window (`New Message`, also `mailto:` URLs): To, Cc, Subject, From (read only, the account name), body, Send.  **Send cannot deliver**: it says so and offers to save the message in Drafts (Cmd-S saves a draft too).  Drafts open again in the compose window on double-click.

## Verified (Mac VM, macOS 26.7.2, 2026-12-17)

* Builds with clang and runs.  Frame, toolbar, sidebar and sheet positions agree with the original's accessibility dump (window 896 x 560 at 192, 66; sheet 470 x 416 at 405, 138).  Pictures in `~/.pear/pics/apps/mail-*`: `mail-add-account.png` is ours in the no-account state (no sample data); `mail-seeded-test-*` use two test messages (`test/sample/*.eml`) and are test evidence only.  A crash in the header parser (found with the test messages, exit status 132) was fixed; the compose window was seen working.
* Not verified: the message pane and list after selecting a message (the keyboard / mouse driven test did not get past the open sheet), Reply / Forward / Archive / Delete paths, `mailto:` handling, other languages, dark mode, FreeBSD.  No picture of Apple's no-account Mail without other windows was taken; its measurements are from the accessibility dump.

## Differences and what is not done

* **Needs a daemon we do not have:** all accounts and servers (`maild`, IMAP, SMTP, Exchange, iCloud mail, `AccountsUISupportService`), conversations and threading, mail categories and summaries (Apple Intelligence), rules, VIPs, smart mailboxes, search index, Siri / Spotlight, Contacts completion (`PersonalizationPortrait`), notifications, rich text and attachments in compose, signatures, undo send, tabs and extra viewer windows, Settings.
* The original lists only Favorites and Smart Mailboxes without an account; ours also lists the local "On My Mac" mailboxes.
* `.emlx` and mbox are read as ours writes them; reading Apple's own mailbox folders (`~/Library/Mail/V10/<account>`) and their `.emlx` part files, `Envelope Index` and attachments folders is not done.
* CI: `apps/.github/workflows/mail.yml` builds on a hosted macOS runner (waits for one); build and runs were done on the Mac VM.

## Services (NSServices)
Info.plist declares "New Email With Selection" (mailSelection) and "New Email To Address" (mailTo) as the original does; both open the compose window (body = the selected text, or To = the selected address).  Not yet compiled or run (branch feat/nsservices of apps).
