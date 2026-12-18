# AddPrinter (apps/addprinter)

Original: `com.apple.print.add` 12.2, LSUIElement, measured on the Mac VM (macOS 26.7.2), 2026-12-18.

## Measured

Window "Add Printer" 547 x 512 at (38,216), with a centred toolbar Default / IP / Windows (plug-ins Uber, IP, SMB).

- Default: a search field, a table Name | Kind (empty on the VM), a box Name / Location / Use (disabled), Add (disabled), Help.
- IP: Address ("Enter host name or IP address."), Protocol pop-up ("Internet Printing Protocol - IPP"), Queue.
- Windows: an empty browser.

Menus: Add Printer (Quit Printer Proxy), Edit, Window, Help.

## Ours

Same window and layout. The list comes from `cupsEnumDests` with `CUPS_PRINTER_DISCOVERED`. Choosing a printer or an address enables Add, which runs `lpadmin` (`-m everywhere`). On error it shows Apple's text "An error occurred while trying to add the selected device." plus the tool's message.

## Not written or not verified

SMB browsing, the Use driver list, the fax, installable options and Wi-Fi join pages, queue settings. Add was never run against a real printer (the VM has none).
