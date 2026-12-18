# Directory Utility (apps/directoryutility)

Original: `com.apple.DirectoryUtility` 7.0 (464), measured on the Mac VM (macOS 26.7.2, 2026-12-18).

## Measured

Window 809 x 637 at (162,82). Toolbar: Services, Search Policy, Directory Editor.

- Services: table "Service" with Active Directory and LDAPv3 (greyed), pencil button, lock "Click the lock to make changes.", help, Apply.
- Search Policy: Authentication and Contacts tabs, "Search Path:" popup (Automatic), table "Directory Domains" (/Local/Default).
- Directory Editor: "Viewing" popup, "in node" popup, "Not authenticated", search field, record list, Name/Value table, Text and Data switch, "133 records".

Menus: File (Connect..., Disconnect, Close Window, Close All, Save Changes), Edit (including Change Root Password..., Root User...), Window, Help.

## Ours

Same frame, toolbar, layout and menus. The Directory Editor reads real records through OpenDirectory (ODNode, ODRecord), read only. Search Policy reads the nodes of /Search and /Contacts. (First round: the lock asked for `system.preferences`, which was a guess; see below.)

### Measured in the second round (2026-12-18, Mac VM)

- The lock: clicking "Click the lock to make changes." makes SecurityAgent ask "Directory Utility is trying to modify the Directory Services configuration. Enter your password to allow this." with the user, Password, "Modify Configuration" and "Cancel". The authorization right is `system.services.directory.configure` ("For making Directory Services changes."; rule is-root, entitled, authenticate-admin-nonshared). Before the unlock the Search Path pop-up ("Automatic") is dimmed and Apply is dimmed.
- File > Connect... opens a window "Authenticate" (445 x 203): "Address:", "User Name:" (filled with the short name of the current user), "Password:", network icon, "Cancel" and "Connect".
- Window frame: top at y = 88 (accessibility position 162,88), not 82 as the first round wrote.

### Ours, second round

The lock asks for `system.services.directory.configure` with the original's prompt text and unlocks the Search Path pop-up; File > Connect... shows the "Authenticate" dialog and opens an OpenDirectory proxy session (`ODSessionProxyAddress`, `ODSessionProxyUsername`, `ODSessionProxyPassword`), Disconnect drops it and the editor reads through the chosen session. Verified on the Mac VM with the right set to `allow` on the throw-away VM: the lock unlocked (icon, text "Click the lock to prevent further changes.", pop-up enabled) and Connect... showed the dialog. The original's lock could not be opened in the same way (setting the right to `allow` did not unlock it), so the unlocked pages of the original (Search Path values, Connect result, editing) were not measured.

## Not done

- Editing records, Active Directory and LDAP configuration, Save Changes, Text and Data editing; the Connect result (no remote server to test), the Search Path pop-up values (not measured: needs the unlocked original).
- The editor and Search Policy pages were not compared pixel for pixel.
- On pearOS the OpenDirectory framework is needed.
