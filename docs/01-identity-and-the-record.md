# 01 Identity and the App Store Connect record

Before anything is uploaded, four things have to exist and agree with each other: the App IDs in the developer
portal, the app group, the signing team in Xcode, and the app record in App Store Connect.

## App IDs

One App ID per bundle: the app and each extension.

| Bundle | Example ID | Notes |
|---|---|---|
| App | `com.example.app` | The record in App Store Connect is tied to this ID. It cannot be changed after the first upload. |
| Keyboard, AutoFill, Share extensions | `com.example.app.keyboard`, `.autofill`, `.share` | Must start with the app's ID followed by a dot. |
| Mac app in the same record | `com.example.app` | The **same ID** as the iOS app. That is what makes it a universal purchase (see below). |
| Mac extensions | `com.example.app.autofill`, `.share` | Can be the same IDs as the iOS extensions. An App ID is not tied to one platform. |

**Automatic signing creates App IDs on its own** and names them `XC com example app` (the "XC" prefix marks
Xcode-managed IDs). Rename them in the portal (Certificates, Identifiers & Profiles > Identifiers > the ID >
Description) if you want readable names. Renaming changes nothing else.

Capabilities are switched on per App ID: App Groups, AutoFill Credential Provider, Associated Domains, and so on.
With automatic signing, Xcode turns on whatever the entitlements file asks for. With manual signing, turn it on in
the portal and regenerate the profiles.

## App groups

| Platform | Form | Registration |
|---|---|---|
| iOS | `group.com.example.app` | Registered in the portal and added to every App ID that uses it. |
| macOS | `$(TeamIdentifierPrefix)com.example.app`, e.g. `TEAMID1234.com.example.app` | A team-prefixed group needs **no** portal registration. `group.` groups on macOS 15+ need a provisioning profile that lists them. |

A Mac app and its extensions sharing data (a socket, a database, defaults) need the same group in each target's
entitlements. On macOS the group container is `~/Library/Group Containers/<group>/`.

## The App Store Connect record

Apps > "+" > New App. The choices that matter later:

- **Platforms.** Ticking iOS **and** macOS creates one record with two version slots. The macOS slot can only take
  a build whose bundle ID equals the iOS one. That is universal purchase: one purchase covers both, and price and
  availability are shared. A Mac app with a different bundle ID needs its own record, and then its own price.
  A slot that was ticked and never used does no harm. It stays in "Prepare for Submission" and is never submitted.
  As far as observed, a platform cannot be removed from a record once it is added.
- **Primary language.** It sets the fallback locale for every field. It can be changed later, but the record must
  then have complete text in the new primary language.
- **SKU.** Private, free-form, permanent. For example `example-ios`.
- **Bundle ID.** Picked from the App IDs the team has. It is the app's identity for its whole life.

The **Apple ID of the app** (a number such as `1234567890`) appears under App Information. It gives the store URL
`https://apps.apple.com/app/id1234567890`, which works only once a version is released.

## Signing

Automatic signing (`CODE_SIGN_STYLE = Automatic`, `DEVELOPMENT_TEAM = TEAMID1234`) is enough for App Store builds.
`xcodebuild -allowProvisioningUpdates` creates the Apple Distribution certificate and the App Store profiles the
first time it needs them. Xcode must be signed in to an account in the team (Settings > Accounts).

The distribution signature is applied at **export**, not at archive. An archive is signed "Apple Development".
`xcodebuild -exportArchive` with `method = app-store-connect` re-signs every nested bundle and executable with
Apple Distribution. It keeps each one's entitlements and identifier, which matters for Mac helpers (06).

## The API key

The App Store Connect API (Users and Access > Integrations > App Store Connect API) is what `fastlane`,
`altool`/`xcrun notarytool` and [`scripts/asc.sh`](../scripts/asc.sh) use:

- **Key ID** (10 characters), **Issuer ID** (a UUID), and the private key `AuthKey_<KEYID>.p8`. The private key
  can be downloaded **once**.
- Keep the `.p8` in `~/.appstoreconnect/private_keys/`. `altool` and `xcodebuild` look there. Never put it in a
  repository.
- Role **App Manager** is enough for metadata, screenshots, pricing and builds. **Admin** is needed for agreements
  and user management.
- If a key's content ever lands in a log, a terminal scrollback or a chat, revoke it and make a new one. Revoking
  breaks nothing else.
