# Feedback Assistant (apps/feedbackassistant)

Original: `com.apple.appleseed.FeedbackAssistant` 5.1 (617.6), measured on the Mac VM, 2026-12-18.

## Measured

- Welcome window 646 x 546 (close and minimise only): icon, "Feedback Assistant", "Sign in with your Apple Account.", an "Email or Phone Number" field, Next (disabled), "Forgot Apple Account or password?", a help button.
- Over it, a sheet with the licence text, "You must accept the license agreement before using Feedback Assistant.", Open in New Window, Decline and Accept. Decline quits the app. Accept dismisses the sheet.
- Menus recorded in full.

## Ours

Same structure. The two user-visible "Apple Account" strings read "Pear Account". The licence text is Apple's, so it is not in the repository: it is read at run time from the system bundle's `License.rtf` and is empty when absent. Decline quits, Accept closes the sheet, Open in New Window shows the text in a window.

`NSApp.applicationIconImage` blocks in IconServices for a bundle with no icon and the window never showed. The app now uses Apple's icon file when it is there, else a symbol.

## Not written

- Signing in (needs an account server), feedback drafts, the Seed Program pages, Settings.
- The original hides the window title and uses a purple accent; ours shows the title and is blue. The sheet size is not matched exactly.
