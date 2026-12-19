# Pear Cloud: the plan (2026-12-19, planning only, nothing started)

Owner's wish: an iCloud-equivalent for pearOS, with the same services and the same wire protocols where Apple's own clients talk to them (rule 4: Apple's client against our server, ours against Apple's). Our own server, our own accounts ("Pear Account", formerly Apple Account in user-visible text; format identifiers stay Apple's). Plus "Sign in with Pear" for third-party sites, a password manager like iCloud Keychain/Passwords, and every other iCloud service.

Related decisions already taken: user-visible "Apple Account" reads "Pear Account"; rows of DEFAULT-APPS.md that depend on Apple cloud services are "planned: Pear Cloud equivalent (later)" with the Mach services and wire protocols Apple's clients use (44 rows, memory cloud-and-input-methods-have-roles).

## What iCloud contains, and what the Mac side uses

| Service | What the Mac client talks | Notes for Pear |
|---|---|---|
| Account and sign in (Apple Account) | GSA (SRP-6a, `gsa`/`idmsa`), device registration, two-factor, trusted devices | Pear Account: our own identity provider, same SRP wire where Apple's clients call it (measure on the Mac VM with a proxy, rea on AuthKit/AOSKit) |
| Activation / device registration | ADS/albert activation | "activare Pear ID": our activation server |
| Push | APNs (courier, binary TLS protocol, device tokens) | needed by everything below: our own APNs-compatible push service first |
| iMessage / FaceTime signalling | IDS (`identityservicesd`, madrid), APNs payloads, end-to-end encryption (public keys in IDS) | Messages and FaceTime apps already exist as UI; our IDS server = the "iMessage nostru" |
| iCloud Drive and documents | CloudKit (HTTP + protobuf), `bird`/`brctl`, file provider | our CloudKit-compatible container service; the data model is CloudKit's: records, zones, subscriptions, assets |
| Photos | CloudKit (shared libraries, albums), asset storage | large storage service |
| Notes, Reminders, Calendar, Contacts | CloudKit and the open protocols CalDAV/CardDAV | CalDAV/CardDAV are public: easy first |
| Mail | IMAP/SMTP (iCloud Mail), mail aliases | standard servers |
| Keychain and Passwords (iCloud Keychain) | CloudKit "Octagon"/CKKS, end-to-end encrypted, circle of trust between devices, passkeys (WebAuthn) | hardest security part: needs a design review |
| Find My | `fmfd`, `findmylocated`, CloudKit and an offline-finding network (Bluetooth crowd) | server part first, no crowd network |
| App Store and in-app purchase | `storeservices`, `commerce`, StoreKit, receipts | "App Store nostru": catalogue, accounts, payments, signing of apps |
| Backup, iCloud+ (Private Relay, Hide My Email, custom mail domain) | CloudKit, relay protocols | later |
| Settings and sync (Safari bookmarks and tabs, preferences, Handoff/Continuity) | KVS (key-value store), CloudKit, Continuity over BLE and IDS | KVS is simple and used by many apps |
| Sign in with Apple | OAuth 2.0 / OpenID Connect at `appleid.apple.com`, ES256 JWT, form-post response, "Hide My Email" relay addresses | **Sign in with Pear**: public, documented behaviour to copy; see below |

## Sign in with Pear (for third-party sites)

- An OpenID Connect provider at a Pear domain: `/.well-known/openid-configuration`, `authorize`, `token`, `jwks`, and `revoke`.
- Behaviour copied from Sign in with Apple: client ids (Services IDs), return URLs registered per client, the `form_post` response mode, ES256 client secrets signed by the developer's key, id_token claims (`sub`, `email`, `email_verified`, `is_private_email`), name and email shared only on the first sign-in, "Hide My Email" relay addresses (`...@privaterelay.pear...`), server-to-server notifications for account changes and deletion.
- A developer portal to register apps and sites. A JavaScript SDK and a button. Documentation public, so that anyone can implement it.
- Passkeys with the same account (WebAuthn relying party, platform authenticator in pearOS).

## Password manager

- The Passwords app already exists (`apps/passwords`); the keychain store of the Mac is not decoded. Plan: a keychain format of ours that is readable by Apple's Security framework API (SecItem), a sync layer with end-to-end encryption (keys never on the server), a circle of trust between the user's devices, passkey storage, and Safari/Pafari AutoFill. Security review and an external audit before any real user data.

## Architecture (first idea)

- One identity service (Pear Account) in front of everything: SRP login, devices, two-factor, tokens.
- APNs-compatible push gateway, the base of all the rest.
- Object storage plus a record store for CloudKit-style containers; per-user encryption keys; regional deployment.
- Everything speaks Apple's wire formats on the paths Apple's clients use. Where the Mac client is closed (it is), we measure with proxies and rea, as done for the DNS, claims and file-coordination work.
- Our own clients: pearOS apps (Messages, Mail, Passwords, App Store, Photos, Notes, Find My, Settings > Pear Account) talk the same protocols, so the real Apple apps on the dev disk and ours both work.

## Phases

1. **Foundations** (weeks): Pear Account (identity, SRP, tokens), Sign in with Pear (OIDC), activation, a push gateway.
2. **Open-protocol services** (weeks): CalDAV/CardDAV, IMAP/SMTP mail, key-value store sync.
3. **File and data sync** (months): CloudKit-compatible containers, iCloud Drive, Photos, Notes, Reminders.
4. **Messaging** (months): IDS and iMessage-compatible signalling, end-to-end encryption, FaceTime signalling.
5. **Keychain and passkeys** (months, with an audit).
6. **App Store** (months): catalogue, purchases, receipts, signing, a developer programme.
7. **Find My, backup, Private Relay and the rest.**

## What it needs from the owner (not decided)

- A legal entity and operator identity for the service. A Pear Cloud that handles accounts, mail, messages and payments is subject to GDPR and consumer law (identity of the operator, privacy policy, data protection officer, breach notification, payment-service rules for the App Store).
- Hosting (regions, budget), domains (`pear...`), an email-sending reputation (SPF, DKIM, DMARC set up properly: the bounce of 2026-12-19 on pear-software.com shows it matters), abuse handling.
- Security: threat model, key management, audits, a bug-bounty route.
- Which services are for the first public release.

Nothing in this plan has been started or measured beyond what the 2026-12-18 triage found (Mach service names of the Mac's cloud jobs in DEFAULT-APPS.md).
