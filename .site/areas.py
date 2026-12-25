"""Where each document belongs on the site: categories of technologies, like developer.apple.com/documentation.

Each technology is (key, title, one line, [patterns]); a pattern is matched against the path of a document without
`.md` (fnmatch). The first match wins. A document that matches nothing is listed under "More notes", so a new .md
file still appears on the site without any change here.
"""

GET_STARTED = {
    "what-is-pearos": "The project in plain words.",
    "run-a-mac-app": "What open Notes.app does, and what to expect.",
    "architecture": "The picture of the system, one line per repository.",
    "build-the-image": "From the sources to a bootable ISO.",
}

CATEGORIES = [
    ("Kernel and boot", [
        ("darwinator", "Darwinator", "The Darwin personality of the FreeBSD kernel: Mach, work queues, key store, protection.",
         ["development/FSEVENTS-KERNEL", "development/NET-XNU", "development/WORKQ", "development/APPLEKEYSTORE",
          "development/SIP", "development/SEATBELT-PLAN", "development/BASE"]),
        ("iokit", "IOKit", "The I/O Kit registry and HID events as Mac programs see them.",
         ["development/IOKIT-REGISTRY", "development/IOHID-EVENT"]),
        ("boot", "Boot and launchd", "From firmware to the desktop, launchd as process 1, and rescue.",
         ["development/BOOT", "development/LAUNCHD-*", "development/RESCUE"]),
    ]),
    ("Runtime and libraries", [
        ("libsystem", "libSystem", "The system library and how much of Apple's ABI is covered.",
         ["development/USR-LIB-SYSTEM", "development/ABI-COMPLETENESS", "tools/abi-completeness/*"]),
        ("libdispatch", "Dispatch", "Grand Central Dispatch as Mach-O.", ["development/LIBDISPATCH"]),
        ("libobjc", "Objective-C Runtime", "libobjc.A.dylib as Mach-O.", ["development/LIBOBJC"]),
        ("libcxx", "libc++", "Our libc++, libc++abi and libunwind.", ["development/LIBCXX"]),
        ("libxpc", "XPC", "Our libxpc.dylib.", ["development/LIBXPC"]),
        ("cache", "Shared cache libraries", "The libraries of the dyld cache, built by us.", ["development/CACHE-L*"]),
    ]),
    ("Core frameworks", [
        ("corefoundation", "Core Foundation", "Our CoreFoundation compared with Apple's.", ["development/COREFOUNDATION"]),
        ("foundation", "Foundation", "Functions, constants and classes compared with Apple's.", ["development/FOUNDATION-*"]),
        ("graphics", "Core Graphics and Text", "Drawing, text, fonts and icons.",
         ["development/COREGRAPHICS-*", "development/FONTS", "development/ICONS"]),
        ("security", "Security", "Keychain, trust, authorization and containers.",
         ["development/SECURITY*", "development/SECINITD", "development/TRUSTD-SECD", "development/AUTHD"]),
        ("systemconfiguration", "System Configuration", "configd and the system daemons.",
         ["development/CONFIGD", "development/SYSTEM-DAEMONS"]),
    ]),
    ("App frameworks", [
        ("appkit", "AppKit", "Windows, menus, events, scrolling, drag and drop.",
         ["development/APPKIT-*", "development/MENUS", "development/MENUBAR", "development/NSWINDOW-HANG",
          "development/SCROLL-VIEWS", "development/DRAG-AND-DROP", "development/UI-MAC", "development/OWN-LAYOUTS",
          "development/EVENTS"]),
        ("swiftui", "SwiftUI", "How a SwiftUI app reaches the screen.", ["development/SWIFTUI"]),
        ("solarium", "Solarium", "Liquid Glass.", ["development/SOLARIUM"]),
        ("webkit", "WebKit", "Apple's WebKit on pearOS.", ["development/WEBKIT"]),
        ("inputmethods", "Input methods", "Text input methods.", ["development/INPUT-METHODS"]),
    ]),
    ("Desktop", [
        ("finder", "Finder", "A Finder written for Cocoa, tested against the real one.", ["development/FINDER-*", "development/QUICKLOOK"]),
        ("dock", "Dock", "The Dock: measurements, protocol, animations and replacement.", ["development/DOCK-*"]),
        ("controlcenter", "Control Center", "Control Center, volume display and privacy indicator.",
         ["development/CONTROLCENTER-*", "development/VOLUME-HUD", "development/PRIVACY-INDICATOR"]),
        ("desktop", "Desktop and windows", "Widgets, window snapping, wallpaper reveal and the pear menu.",
         ["development/WIDGETS", "development/WINDOW-SNAPPING", "development/DESKTOP-REVEAL", "development/APPLE-MENU"]),
        ("settings", "System Settings", "Settings panes and ExtensionKit.", ["development/SYSTEM-SETTINGS"]),
    ]),
    ("System services", [
        ("services", "Services inventory", "The system services of macOS and their state here.", ["development/SERVICES-INVENTORY"]),
        ("files", "Spotlight and file events", "mds and fseventsd.", ["development/MDS", "development/FSEVENTSD"]),
        ("interapp", "Pasteboard and Services", "Desktop services and the Services menu.", ["development/DESKTOP-SERVICES", "development/PBS"]),
        ("media", "Media and notifications", "MediaRemote and user notifications.", ["development/MEDIAREMOTE-*", "development/USERNOTED-*"]),
        ("power", "Power and packages", "powerd, mDNSResponder, disk images and installer packages.", ["development/POWER*"]),
    ]),
    ("Apps and tools", [
        ("apps", "Applications", "The applications of macOS and the ones written for pearOS.",
         ["development/apps/*", "development/APPS-ON-PEAROS", "development/DEFAULT-APPS"]),
        ("commands", "Command line tools", "Apple's commands in place of FreeBSD's.",
         ["development/APPLE-CMDS", "development/CMDS-IN-BIN", "development/MACOS-TOOLS"]),
    ]),
    ("Project", [
        ("nomac", "Running without a Mac", "What still comes from a Mac and how it is replaced.",
         ["development/NO-MAC-*", "development/CACHE-FREE"]),
        ("repositories", "Repositories", "What lives where, what is missing, and upstream code.",
         ["development/REPOS", "development/REPO-GAPS", "development/UPSTREAM-INTEGRATION", "development/EXISTING-PROJECTS",
          "development/REEF-FRAMEWORKS"]),
        ("process", "Process and licences", "Licences, audits and working notes.",
         ["development/LICENSES", "development/GAP-AUDIT-*", "development/BRANCH-CLEANUP-*", "development/CODE-INDEX",
          "development/EASIEST"]),
    ]),
]
