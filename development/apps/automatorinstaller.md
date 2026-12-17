# Automator Installer (apps/automatorinstaller, branch feature/automatorinstaller)

Our `Automator Installer.app` (`com.apple.AutomatorInstaller` 2.10 / 534.1, `LSUIElement`, document type `workflow`, rank Owner).  No window.

From the original's strings (class `AMIAppDelegate`): a non-file URL is refused (`Can't open non-file URL: %@!`), a file whose type is not a workflow is refused (`URL %@ has UTI %@, which is not a Workflow.`), a workflow is opened with the Automator application, an error is presented, and a timer ends the process.  Ours does the same, with the same log lines (our selftest passes on the Mac VM: a text file and a web URL are refused, a .workflow path is accepted; the original's own log on the VM showed none of these lines for a text file, so its refusal path was not observed).  The original quit about 5 s after launch (VM log), ours 5 s too.

Not done: installing plugin-type workflows (Service, Folder Action, Print and other plug-ins) into `~/Library`, which the original does through the private plugin API of Automator.framework (`isPluginType`, `libraryDirectoryPathComponent`, `installedURL`); ours opens every workflow in Automator.  Not compared: opening a real workflow (the VM has no Automator workflow to open).  `.workflow` is accepted by extension when the system has no type registered for it (as on the VM).

Build: `sh build.sh OUT`; `--selftest`.  No pictures: it has no window.
