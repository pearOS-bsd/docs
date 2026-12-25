# System services of macOS 26.7.2 and their state on pearOS

The full table is `d/darwin/services-inventory/services.tsv`, with counts in `summary.json`. It lists 884 launchd jobs (420 daemons, 464 agents) and 434 XPC services, 1,318 rows in all.

## Classes

The classes are our own judgement (`rules.py`).

| class | meaning | rows |
|---|---|---|
| core | the userland cannot run without it | 139 |
| common | ordinary apps use it | 282 |
| feature | used only by one feature | 424 |
| cloud | iCloud, Apple Account, push, Find My, Siri, store, telemetry, MDM | 333 |
| hardware | Apple hardware only, or Bluetooth, camera, power | 140 |

## State

Counts from `summary.json`. The table is generated, so it can lag behind `main`; run the generator to refresh it.

| state | meaning | rows |
|---|---|---|
| ours-real | a launchd job of ours | 50 |
| ours-app | an app of ours has the name, no job starts it | 18 |
| ours-branch | on an unmerged branch when the table was made | 10 |
| apple-oss-built | Apple's open source, built by us (diskarbitrationd) | 1 |
| freebsd-native | FreeBSD's program does the job (syslogd, sshd, cron, CUPS, ...) | 26 |
| stand-in | answers only the minimum | 7 |
| apple-cache-disk | Apple's binary from your own Mac | 14 |
| absent | no job; clients get `ESRCH` from the bootstrap look-up and most tolerate it | 1,192 |

`containermanagerd`, `secinitd`, `fseventsd`, `mds`, `securityd` and `secd` have their own code in `d` or `Security`; see [secinitd and containermanagerd](SECINITD.md), [fseventsd](FSEVENTSD.md), [mds](MDS.md) and [securityd](SECURITYD.md).

## Cloud services

A cloud service is never left out. It gets an empty shell: the same launchd label and Mach service names, answering what a signed-out Mac answers, so that Apple's clients show their own signed-out state. No data is invented. The names stay Apple's; text shown to the user says Pear Account.

`emptyshelld` (`d/darwin/emptyshell`) serves services that speak plain XPC dictionaries:

```sh
emptyshelld TABLE [-v]
```

A table line is `NAME MODE [KEY=TYPE:VALUE ...]`. `reply` answers with exactly the listed keys, `none` accepts and never answers, `-v` prints every message. The generated tables `shell-system.tab` and `shell-user.tab` list 127 system and 793 user names.

Not done:

- Most cloud daemons use NSXPC, which needs a second shell that builds the protocols at run time.
- No signed-out reply has been measured on a Mac.

Contacts, Calendar, Reminders and Notes are local services, not shells; only their sync parts are cloud services.

## Special ports

`special-ports.tsv` lists the host and task special ports of xnu and who holds them. darwinator has the task ports, and `host_get_special_port` / `host_set_special_port` for ports 8 to 37.

## Regenerating the table

This needs the launchd plists copied from a Mac into a directory outside every repository.

```sh
python3 scan-cache-names.py DSC_DIR cachenames.json
python3 build-table.py --mac MACDIR --live MACDIR --wire program-wire.tsv --cache cachenames.json --out .
sh test/run.sh
```
