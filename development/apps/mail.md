# Mail

Source: `apps/mail/src/main.m`. Bundle id `com.apple.mail`, version 16.0. AppKit. There is no account support: no IMAP, no SMTP.

## The original

The engine is `maild` and its helpers. Without an account: a 896 x 560 window "Inbox (Read Only)" with sidebar, message list and pane, under an Add Account sheet. URL schemes `mailto`, `message`; document types `.eml`, `.emlx`, `.mbox`.

## Ours

Same window and sheet. Continue says there is no mail client.

Mailboxes are in `~/Library/Mail/V10/pearOS-Local/<Mailbox>.mbox/Messages/<n>.emlx`. An `.emlx` file is a byte count line, the RFC 5322 message and a property list with `flags` (read 1, answered 4, flagged 16, draft 64; not checked against Apple's files).

Messages arrive by importing mbox files or opening `.eml` / `.emlx`. Reading, replying, forwarding, archiving, flags, search and the Dock badge work on these. Send cannot deliver and offers to save a draft. The services "New Email With Selection" and "New Email To Address" are declared.

Missing: accounts and servers, threads, rules, VIPs, smart mailboxes, search index, contact completion, rich text and attachments, signatures, Settings, reading Apple's mailbox folders.
