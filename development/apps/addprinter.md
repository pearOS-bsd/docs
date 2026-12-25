# Add Printer

Source: `apps/addprinter`. Original `com.apple.print.add` 12.2, `LSUIElement`.

The window "Add Printer" is 547 x 512 with a toolbar Default / IP / Windows.

- Default: search field, table Name and Kind, a box with Name, Location and Use, Add, Help.
- IP: Address, Protocol pop-up ("Internet Printing Protocol - IPP"), Queue.
- Windows: an empty browser.

Ours has the same window. Printers come from `cupsEnumDests` with `CUPS_PRINTER_DISCOVERED`. Add runs `lpadmin -m everywhere` and on failure shows "An error occurred while trying to add the selected device." with the tool's message.

Missing: SMB browsing, the Use driver list, fax, options and Wi-Fi join pages, queue settings. Add has not been tried with a real printer.
