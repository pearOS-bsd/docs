# Contacts

Source: `apps/contacts/src/main.m`. Bundle id `com.apple.AddressBook`, version 14.0. AppKit, no daemon.

## The original

Window 931 x 438: lists sidebar (hidden at first), card list 460 points with 52 point rows, card pane 460 points. Store `AddressBook-v22.abcddb`, served by `contactsd` and `abd`. URL schemes `addressbook`, `contacts-sensitive`; document types vCard, LDIF and Contacts data.

## Ours

Same window, list, card pane, edit form, lists sidebar and menus. At first run it makes one card, My Card, from the account's full name; `mycard.uid` records which card that is.

Cards and lists are vCard 3.0 in `~/Library/Application Support/AddressBook/Sources/pearOS-Local/cards.vcf`. Lists are groups with `X-ADDRESSBOOKSERVER-KIND:group` and `X-ADDRESSBOOKSERVER-MEMBER`. Apple's Contacts does not read this file.

Missing: Apple's store, accounts and sync, Shared Name and Photo, Send Message, Block, duplicates and merge, smart lists, printing, LDIF, Settings.
