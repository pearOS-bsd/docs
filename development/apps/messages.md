# Messages

Source: `apps/messages/src/main.m`. Bundle id `com.apple.MobileSMS`, version 26.0. AppKit and SQLite. There is no iMessage or SMS service.

## The original

A Mac Catalyst program backed by `imagent`, `IMDPersistenceAgent` and `identityservicesd`. Not signed in, it shows a 640 x 663 sign-in dialog.

## Ours

The same dialog. Sign In says there is no connection to Apple's service. Cancel opens our conversation window; what the original does then is not known, so that window is our own design. Sending stores the message as not delivered (`error` 1, `is_sent` 0).

Data is in `~/Library/Messages/pearOS-Local/chat.db`, with the table and column names of Apple's `chat.db` (`handle`, `chat`, `message` and join tables; dates in nanoseconds since 2001). Apple's database is not touched. `test/seed.sh` makes test data.

Missing: everything behind the service, attachments, group chats, contacts, notifications, Settings.
