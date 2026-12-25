# Automator Installer

Source: `apps/automatorinstaller`. Original `com.apple.AutomatorInstaller` 2.10, no window, opens `.workflow` files.

A non-file URL is refused (`Can't open non-file URL: %@!`), as is a file that is not a workflow (`URL %@ has UTI %@, which is not a Workflow.`). A workflow is opened in Automator. The process ends after about 5 seconds.

Missing: installing plug-in workflows (Services, Folder Actions, Print) into `~/Library`, which needs the private plug-in API.

```sh
sh build.sh OUT
```
