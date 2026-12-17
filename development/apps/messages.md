# Messages (apps/messages)

Our `Messages.app` (`com.apple.MobileSMS`, executable `Messages`, version 26.0 / 1450.700.71.1.6 as the original on macOS 26.7.2).  Objective-C, AppKit, one file (`apps/messages/src/main.m`), links `libsqlite3`.  **The iMessage / SMS service is out of scope**: there is no sign-in, no sending and no receiving.

## What the original is (measured on the Mac VM, macOS 26.7.2, 2026-12-16)

* A **Mac Catalyst** application (it links `/System/iOSSupport/.../ContactsUI.framework`), 356 KB executable, 7.6 MB bundle, sandboxed, 90 mach names in the exceptions: the service is `imagent` / `IMDPersistenceAgent` (`com.apple.imdpersistence.IMDPersistenceAgent`), `identityservicesd`, `imtranscoding`, `MessagesBlastDoorService`, `contactsd`, `avatarsd`, `commcenter`, `findmy` and many more.
* Not signed in (the state of the Mac VM): the only window is a dialog, 640 x 663 pt at (320, 63): green Messages icon (82 pt), "Sign in to iMessage with your Apple Account", "Sign in with your Apple Account to send unlimited messages to any device right from your Mac.", field "Email or Phone Number", "Forgot password?", Cancel and Sign In (disabled until the field has text).  Cancel leaves the application without a window (accessibility tree: menu bar only; what a later "New Message" does was not observed).
* Menus: Messages, File (New Message, Close, Close All, Open Conversation in New Window, Quick Look, Print...), Edit (... Send Message, Reply to Message..., Continue Last Reply..., Tapback Message..., Edit Last Message..., Send Later...), View (text size, Show Times, Messages / Spam / Recently Deleted, Filter By), Conversation, Format, Window, Help.  URL schemes `sms`, `imessage`, `im`, `iChat`, `Messages`, `itms-messages` and others.

## What ours does

* Starts with the same sign-in window (same size, position, texts and controls).  Sign In (enabled once the field has text) says that there is no connection to Apple's iMessage service; Forgot password? opens Apple's iforgot page.  **Cancel shows our conversation window** (this step is ours: what Apple's does after Cancel was not observed).
* Conversation window: sidebar with search and the list of conversations (avatar circle with the initial, name, time, two lines of the last message), the conversation with bubbles (grey received, blue sent; red with "Not Delivered" for messages that could not be sent), the "iMessage" message field, New Message (toolbar and Cmd-N: "To:" bar), Delete Conversation, next / previous conversation, search.
* Sending stores the message and marks it not delivered (`error` 1, `is_sent` 0); nothing leaves the Mac.
* Data in the file format Apple uses: a SQLite database with the table and column names of `~/Library/Messages/chat.db` (`handle`, `chat`, `message`, `chat_message_join`, `chat_handle_join`; dates in nanoseconds since 2001-01-01; `chat_identifier`, `guid` as `iMessage;-;<id>`), only the columns this program uses; at `~/Library/Messages/pearOS-Local/chat.db`.  Apple's own `chat.db` (owned by `imagent`, protected by TCC) is neither read nor written.  No sample data is shipped; `test/seed.sh` makes a test database.

## Verified (Mac VM, macOS 26.7.2, 2026-12-17)

* Builds with clang and runs.  The sign-in window frame agrees with the original's accessibility dump (640 x 663 at 320, 63).  Pictures in `~/.pear/pics/apps/messages-*`: `messages-sign-in.png` is ours (not signed in, no sample data), `messages-apple-signin-full.png` is Apple's for comparison; `messages-seeded-test-*` use test conversations and are test evidence only: the conversation list, bubbles, selection and the New Message bar were seen working.
* Not verified: typing and sending in the conversation (the "Not Delivered" path), Delete Conversation, `sms:` and `imessage:` URLs, other languages, dark mode, FreeBSD.  The layout of the conversation window is ours, not measured on Apple's (it never opened in the lab).

## Not done

* Everything behind the service: sign-in and Apple Account, iMessage and SMS relay, receiving, attachments, Tapbacks, effects, replies and threads, read receipts, typing indicators, Send Later, Spam and Recently Deleted, group chats, FaceTime and screen-sharing buttons, contact cards and Contacts lookup, notifications, Settings, Quick Look.  The Mac Catalyst UI of the original is not reproduced (ours is AppKit).
* Reading Apple's `chat.db` with its attachments folders and `attributedBody` blobs.
* CI: `apps/.github/workflows/messages.yml` builds on a hosted macOS runner (waits for one); build and runs were done on the Mac VM.
