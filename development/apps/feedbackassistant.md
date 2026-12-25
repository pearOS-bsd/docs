# Feedback Assistant

Source: `apps/feedbackassistant`. Original `com.apple.appleseed.FeedbackAssistant` 5.1.

A 646 x 546 welcome window with a sign-in field, under a licence sheet (Open in New Window, Decline, Accept). Ours is the same, with "Pear Account" wording. The licence text is read at run time from the system bundle's `License.rtf`. `NSApp.applicationIconImage` blocks for a bundle without an icon, so the app uses Apple's icon file when present, else a symbol.

Missing: sign-in, drafts, Seed Program pages, Settings.
