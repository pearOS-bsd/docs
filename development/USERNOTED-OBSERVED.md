# usernoted: Apple's protocol and store (observed on the Mac VM, 2026-12-16)

Why: `d/bsd/usernoted` (wsbsd protocol, `db.plist`) and the Notification Center list of `apps/notificationcenter-cocoa` use a protocol of our own, which breaks rule 8a.  This is the evidence needed to replace both.  Mac VM macOS 26.7.2 (build 25G332), `snapshot=on`, nothing kept.

## The client protocol: NSXPC service `com.apple.usernotifications.listener`

Found by running a bundle (`com.apple.finder` as bundle id: an unsigned tool with a `com.apple.*` bundle id is trusted and authorised; any other id gets `UNErrorDomain 1 "Notifications are not allowed for this application"` until the user allows it) that calls `UNUserNotificationCenter` (`requestAuthorization`, `addNotificationRequest`, `getDeliveredNotifications`, `removeAllDeliveredNotifications`) under the XPC interposer (`d/darwin/mediaremoted/test/observe/xi.c` with `XI_FILTER=notif`).  Trace: `mediaremote-traces/apple-usernotifications-listener.log`.

* Mach service `com.apple.usernotifications.listener` (user session).  It is NSXPC: each message is an XPC dictionary `{f: 0x1 (one way) or 0x21 (with reply), proxynum: 1, sequence: n, replysig: "<block signature>", root: data}`; `root` is an `NSXPCCoder` typed archive (`bplist17`) whose first strings are the selector and its type encoding; the reply is `{root: bplist17}` with the signature of the completion block.
* Selectors seen (the server protocol of `UserNotifications.framework`):

| selector | type encoding | reply block |
|---|---|---|
| `setObservingUserNotifications:forBundleIdentifier:` | `v28@0:8c16@20` | none |
| `requestAuthorizationWithOptions:forBundleIdentifier:completionHandler:` | `v40@0:8Q16@24@?32` | `v20@?0c8@"NSError"12` |
| `addNotificationRequest:forBundleIdentifier:withCompletionHandler:` | `v40@0:8@16@24@?32` | `v16@?0@"NSError"8` |
| `getDeliveredNotificationsForBundleIdentifier:withCompletionHandler:` | `v32@0:8@16@?24` | `v16@?0@"NSArray"8` |
| `removeAllDeliveredNotificationsForBundleIdentifier:completionHandler:` | `v32@0:8@16@?24` | `v20@?0c8@"NSError"12` |

* Objects are secure-coded: `UNNotificationRequest` (`identifier`, `content`, `trigger`, ...), `UNNotificationContent` (`title`, `subtitle`, `body`, `badge`, `categoryIdentifier`, `launchImageName`, `attachments`, `defaultActionURL`, `shouldSuppressScreenLightUp`, ... about 30 keys), `UNNotification` (`date` as `NSDate` `NS.time`, `request`).  The delivered list comes back as `NSArray` of `UNNotification` (title, subtitle and body are redacted to the caller unless it is entitled).
* So a wire-compatible server is an `NSXPCListener` (ObjC, Foundation of the cache or ours) on that name whose exported protocol has exactly these selectors; `d/darwin/windowmanager` is the pattern for an NSXPC peer built without an SDK.

## The store: `~/Library/Group Containers/group.com.apple.usernoted/db2/db` (SQLite, WAL)

```
dbinfo(key, value)          compatibleVersion 17, version 19, build 25G332
app(app_id PK, identifier, badge)            e.g. 48 com.apple.finder; system ones "_system_center_:com.apple.sharingd"
record(rec_id PK, app_id, uuid BLOB(16), data BLOB, request_date REAL, request_last_date REAL, delivered_date REAL, presented BOOL, style INTEGER, snooze_fire_date REAL)
requests(app_id PK, list BLOB)   delivered(app_id PK, list BLOB)   displayed(app_id PK, list BLOB)   categories(app_id PK, categories BLOB)
trigger app_deleted: deleting an app row deletes its record/requests/delivered/displayed/categories
```

* `delivered.list` is the concatenation of the 16-byte uuids of the delivered records of the app (16 bytes for one notification).
* `record.data` is a binary plist: `{styl: 1, app: "com.apple.finder", uuid: <16 bytes>, date: <CFAbsoluteTime>, srce: <16 bytes>, orig: 2, req: {iden: "id-1", titl: "Hello title", subt: "sub", body: "Hello body", dest: 15}}` (253 bytes for that notification); `delivered_date` is the same time as `date`, `presented` 0, `style` 1.
* Written a few seconds after the post (the row was not there right after the process exited, it was 5 s later); `delivered` rows exist for apps without notifications (empty list).

## What this lets us do (not done yet)

1. `usernoted` of `d` keeps its store in this SQLite schema (instead of `db.plist`): `sqlite3` is in the image (`tccd` links it); the Notification Center panel can read the same file read-only.
2. Serve the five selectors above as NSXPC on `com.apple.usernotifications.listener` so that Apple's `UserNotifications.framework` works unchanged; keep the wsbsd protocol only for the banner path until Apple's `com.apple.usernoted.*` presentation protocol is read (the banner is drawn by `NotificationCenter` / `UserNotificationCenter` on the Mac).
3. Then the Notification Center list in `apps/notificationcenter-cocoa` reads `record` rows (title/subtitle/body from `req`, app from `app.identifier`, date from `date`), which is Apple's format.

Not observed: the presentation side (what `NotificationCenter.app` receives to show a banner), actions and categories (`categories` blob), grouping (`threadIdentifier`), the format of `requests` and `displayed` lists.
