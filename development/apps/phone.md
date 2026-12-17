# Phone (apps/phone, branch feature/phone)

Original: `/System/Applications/Phone.app`, `com.apple.mobilephone` 1.0 (1). Measured 2026-12-17 on the Mac VM.

## Measured
* With no account signed in the app shows one window, a dialog of 640 x 647 at (320,63): app icon (82 x 82), a two-line bold heading, one line of text, an account field ("Email or Phone Number"), a "Forgot password?" link, Cancel and Sign In (dimmed until text is typed). The process also asks for notification permission.
* Menus: Phone (About, Settings… dimmed, Services, Hide, Quit dimmed), Edit, Video (Mute, Always on Top, Use Portrait, Enter Full Screen, Automatic Camera Selection: all dimmed), Window, Help. No File menu.
* Libraries: the original is a thin C/AppKit shell over the calling frameworks (see `phone-libs`); calls need the account, the relay and the telephony daemons.

## Ours
The same window and positions with our own icon and wording; Sign In and Forgot password show a message that no account service exists on this system; menus from the original's tree.

## Not done
Calls, the dialler, recents, contacts, voicemail, the Video menu actions. Nothing is simulated.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); window frame and layout compared by screenshot.
