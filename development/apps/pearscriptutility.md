# PearScript Utility (apps/pearscriptutility, branch feature/pearscriptutility)

Our `PearScript Utility.app`, bundle identifier `com.apple.AppleScriptUtility` (the original is `/System/Library/CoreServices/AppleScript Utility.app` 1.1.2; the name is Apple's trademark: ours is PearScript Utility).

Layout taken from the original's `MainMenu.nib` (read on the Mac VM): window 440 x 334, `Default Script Editor:` popup (with `Select...`, tooltip `Choose any available application.`), `GUI Scripting:` with `Enable GUI Scripting` and its note, `Accessibility...`, `Folder Actions:` with `Set Up Actions...`, a separator, `Show Script menu in menu bar`, `Show Computer scripts`, `Show application scripts at:` with two radio buttons; menus App, File (Close), Edit, Window, Help (`AppleScript Help`).  Every control frame is the nib's.

Behaviour written: the popup lists the applications that open `.scpt` and sets the default for scpt, applescript and scptd; `Accessibility...` opens the Accessibility pane; `Set Up Actions...` opens Folder Actions Setup; the Script menu boxes write `com.apple.scriptmenu` (`ScriptMenuEnabled` is the key the original's domain holds on the VM; `ShowLibraryScripts` and `ApplicationScriptsPosition` are the names of the original's setters, not read from a file).

Not verified: **the original's window did not appear on the Mac VM within 9 seconds, so there is no visual comparison**; the titles of the two radio buttons (`Top`, `Bottom`) come from the action names; the Help menu item's behaviour.  Not written: `Enable GUI Scripting` (the original sets it in the system's TCC database; ours shows the box disabled), starting Script Menu itself.

Build: `sh build.sh OUT`; `--selftest`.  Pictures: `pearscriptutility-window*.png` (ours, Mac VM).
