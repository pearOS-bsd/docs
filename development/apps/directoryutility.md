# Directory Utility (apps/directoryutility)

Original: `com.apple.DirectoryUtility` 7.0 (464), measured on the Mac VM (macOS 26.7.2, 2026-12-18).

## Measured

Window 809 x 637 at (162,82). Toolbar: Services, Search Policy, Directory Editor.

- Services: table "Service" with Active Directory and LDAPv3 (greyed), pencil button, lock "Click the lock to make changes.", help, Apply.
- Search Policy: Authentication and Contacts tabs, "Search Path:" popup (Automatic), table "Directory Domains" (/Local/Default).
- Directory Editor: "Viewing" popup, "in node" popup, "Not authenticated", search field, record list, Name/Value table, Text and Data switch, "133 records".

Menus: File (Connect..., Disconnect, Close Window, Close All, Save Changes), Edit (including Change Root Password..., Root User...), Window, Help.

## Ours

Same frame, toolbar, layout and menus. The Directory Editor reads real records through OpenDirectory (ODNode, ODRecord), read only. Search Policy reads the nodes of /Search and /Contacts. The lock asks Authorization Services for `system.preferences`.

## Not done

- Editing records, Active Directory and LDAP configuration, Connect, Disconnect, Save Changes, Text and Data editing.
- The Search Path popup values (not measured).
- The editor and Search Policy pages were not compared pixel for pixel; the lock was not clicked.
- On pearOS the OpenDirectory framework is needed.
