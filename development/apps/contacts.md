# Contacts (apps/contacts)

Our `Contacts.app` (`com.apple.AddressBook`, executable `Contacts`, version 14.0 / 2732.700.1 as the original on macOS 26.7.2, so LaunchServices accepts the bundle id).  Objective-C, AppKit, one file (`apps/contacts/src/main.m`), no private frameworks, no daemon.

## What the original is (measured on the Mac VM, macOS 26.7.2, 2026-12-16)

* SwiftUI + AppKit, 1351 KB, sandboxed.  Window 931 x 438 pt at (144, 291) (`ABMainCleanWindowIdentifier`), `NSSplitViewController`-style three panes: Lists sidebar (hidden on first run), card list 460 pt wide (`personList`, rows 52 pt: 36 pt picture, name, "My Card" under the owner's card), card pane 460 pt (picture 112 pt, name, "Shared Name and Photo" row, Notes, Send Message / Share Contact / Block Contact).  Toolbar: Sidebar, Edit, `+` menu button (`add`), search field (`ABBookSearchField`).
* Menus (titles taken from the accessibility tree and `System Events`): Contacts, File (New Card, New List, New List From Selection, New Smart List..., Import..., Export as PDF..., Export), Edit (Delete Card, Remove From List, Edit Card, Edit Distribution List...), View (Show Lists, Show Last Import), Card (Go to Next / Previous Card, Merge Selected Cards, Look for Duplicates..., Add Field, Mark as a Company, Show Last Name Before First, Make This My Card, Go to My Card, Share My Card, Clear Custom Image, Choose Custom Image...), Window, Help.
* Bundle: URL schemes `addressbook`, `contacts-sensitive`; document types vCard (`public.vcard`), LDIF, Contacts Person / Group / Card Data, Backup File.  Preference keys of the original seen: `ABBirthDayVisible`, `ABMetaDataChangeCount`, `ABMetadataLastOilChange`, `ABVersion`.
* Daemons (26 mach names in the sandbox exceptions): `com.apple.AddressBook.abd`, `com.apple.AddressBook.ScheduledSync`, `com.apple.contactsd.persistence` (the store, `AddressBook-v22.abcddb`), `com.apple.corerecents.recentsd`, `com.apple.suggestd.suggestionmanager`, `com.apple.sharingd.pairedcontactmanager`, the iCloud / Apple Account services (`ak.auth.xpc`, `ak.anisette.xpc`, `storeaccountd`, `icloud.fmfd`), `coreduetd`, `locationd` and others.

## What ours does

* Same window size and position, unified toolbar (Sidebar, Edit, `+` with New Card / New List, search), the card list with letter headers and 36 pt pictures (initials monogram when there is no photo, the photo of the vCard when there is one), "My Card" under the owner's card, the card pane (112 pt picture, name 24 pt bold, company, labelled fields as in the original: label small and grey above the value, links in blue), Share Contact (writes a `.vcf`) and Delete Contact.
* Edit (button or Cmd-L): form with first / last, company, nickname, phones, emails, URLs, addresses (street, city, state, ZIP, country), birthday and notes, label and value per field, add and remove; Done writes the card.
* Lists sidebar (Show Lists, Ctrl-Cmd-1) with All Contacts and the lists; New List, New List From Selection, Remove From List.
* Menus with the original's titles, shortcuts and enabled states where the function exists (the others are present and disabled).
* First run: one card, "My Card", made from the account's full name (`NSFullUserName`); the file `mycard.uid` next to the cards says which card is My Card.  No sample data is shipped.
* Data in Apple's own format: vCard 3.0 (`BEGIN:VCARD`, `N`, `FN`, `ORG`, `NICKNAME`, `TEL;type=CELL;type=VOICE`, `EMAIL;type=INTERNET`, `URL`, `ADR`, `BDAY`, `NOTE`, `PHOTO;ENCODING=b`, `UID`; custom labels with `itemN.X-ABLabel` groups as Apple writes them; lines folded at 75).  Lists are vCard groups the way CardDAV and Apple's own export write them: `X-ADDRESSBOOKSERVER-KIND:group` with `X-ADDRESSBOOKSERVER-MEMBER:urn:uuid:<UID>`.  Cards and lists live in `~/Library/Application Support/AddressBook/Sources/pearOS-Local/cards.vcf`.  Import... reads `.vcf` files, Export vCard... writes them.

## Verified (Mac VM, macOS 26.7.2, 2026-12-17)

* Builds with clang (`sh apps/contacts/build.sh OUT`) and runs; pictures in `~/.pear/pics/apps/contacts-*`: `contacts-my-card.png` (ours, first run) and `contacts-apple-full.png` (Apple's, for comparison); the `contacts-seeded-test-*` pictures use test data from `test/sample.vcf` and are test evidence only.
* Window frame (931 x 438 at 144, 291) and the toolbar's positions agree with the original's accessibility dump; the card list, the card pane, the edit form and the lists sidebar were seen working with the test data; a second launch finds the card and My Card again.

## Differences and what is not done

* The store of the original (`AddressBook-v22.abcddb`, `contactsd`, `abd`), iCloud / CardDAV / Exchange accounts, Shared Name and Photo, Send Message, Block Contact, Look for Duplicates, merge, smart lists, distribution lists, labels and envelope printing, LDIF, the Settings window, photos from the camera and Photos, Siri suggestions.  Those menu items are present and disabled.
* The original shows the owner's photo and the "Shared Name and Photo" row on My Card; ours shows initials and no such row.
* The Edit button keeps its title "Edit" while editing (the toolbar label is not updated); the `+` menu has two items.
* Not verified: other languages, dark mode, Apple's own Contacts reading our `cards.vcf` (it never reads that file: it has its own store), FreeBSD (Mach-O app, Mac VM only).
* CI: `apps/.github/workflows/contacts.yml` builds on a hosted macOS runner (waits for one); the build and the runs were done on the Mac VM.
