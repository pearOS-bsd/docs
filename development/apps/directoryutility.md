# Directory Utility

Source: `apps/directoryutility`. Original `com.apple.DirectoryUtility` 7.0.

## The original

Window 809 x 637 with Services (Active Directory, LDAPv3), Search Policy (Authentication, Contacts) and Directory Editor. The lock uses the right `system.services.directory.configure`. File > Connect... opens "Authenticate" (address, user name, password).

## Ours

Same frame, pages and menus. The editor reads records through OpenDirectory, read only. The lock asks for the same right with the same prompt. Connect opens an OpenDirectory proxy session. On pearOS it needs the OpenDirectory framework.

Missing: editing records, Active Directory and LDAP setup, Save Changes, the Search Path values. The connected state has not been tried with a server.
