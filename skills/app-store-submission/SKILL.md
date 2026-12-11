---
name: app-store-submission
description: Submit an iOS, iPadOS or macOS app to the App Store end to end. Use when preparing a first submission or a new version, uploading a build with xcodebuild, asking what App Store Connect still needs, why no build can be selected, setting up pricing, availability, App Privacy, age rating, App Review notes, universal purchase (one record for iPhone and Mac), or using the App Store Connect API or fastlane deliver.
compatibility: macOS with Xcode (27.2 verified) signed in to the team; an App Store Connect API key for the scripts (Python 3 with a private venv); fastlane optional (2.241.2 verified).
metadata:
  repo: emdzej/apple-store-submission-guide
  verified-with: "Xcode 27.2, macOS 27, fastlane 2.241.2, App Store Connect API v1"
---

# App Store submission

Work through the stages in order. After each, say what is done and what the user must do by hand. Several steps can
only be done in the App Store Connect web UI or need the account holder.

Script paths are relative to this skill's folder. The API scripts read `ASC_KEY_ID`, `ASC_ISSUER_ID` and optionally
`ASC_KEY_FILE` (default `~/.appstoreconnect/private_keys/AuthKey_<id>.p8`) from the environment. Ask the user for
the key ID and issuer ID. Never print, paste or log the `.p8` content. If it leaks, tell the user to revoke the key.

## 1. Identity (once)

- App ID = bundle ID of the app. Extensions are `<app id>.<name>`. A Mac app in the **same record** must use the
  **same bundle ID** as the iOS app (universal purchase: one price, one purchase).
- iOS app groups: `group.<id>`, registered. macOS: team-prefixed `$(TeamIdentifierPrefix)<id>`, no registration.
- Xcode-created IDs are named "XC ...". The user can rename them in the portal; it changes nothing else.
- The record is made in the web UI (Apps > +). Ticking iOS and macOS creates both version slots. The macOS slot
  starts at 1.0.

## 2. Versions and upload

- `MARKETING_VERSION` -> `CFBundleShortVersionString` and `CURRENT_PROJECT_VERSION` -> `CFBundleVersion` in
  **every** target, extensions included. A literal `1.0` in an extension's Info.plist breaks the upload.
- Raise the build number for every upload of the same version. Platforms count separately.
- Rename the editable store version to match: `scripts/asc.sh rename <bundle id> MAC_OS 0.2.0`.

```bash
scripts/archive-upload.sh --platform ios --project App.xcodeproj --scheme App --team TEAMID
scripts/inspect-archive.sh build/appstore/App.xcarchive     # versions, signatures, entitlements
scripts/asc.sh builds <bundle id>                            # VALID? export compliance answered?
```

`manageAppVersionAndBuildNumber` stays false. `Upload Symbols Failed` for a non-Xcode helper is harmless.

## 3. Export compliance

Every build needs an answer before it can be attached to a version. Use the `app-store-export-compliance` skill if
it is installed. The short version: an app with its own crypto (rustls, SQLCipher, libsodium, E2E) is **not**
exempt. Leave `ITSAppUsesNonExemptEncryption` out and answer per build in TestFlight > Missing Compliance. Never set
`YES` without `ITSEncryptionExportComplianceCode`: the upload fails. Exclude France without an ANSSI declaration.

## 4. Text and screenshots

- App-level (shared by platforms): name 30, subtitle 30, categories, privacy URL. Version-level (per platform):
  description 4000, keywords 100, promotional text 170, support and marketing URLs, screenshots, review notes.
- Upload text and screenshots with `fastlane deliver` (temporary key from `scripts/asc.sh fastlane-key`, delete it
  after) or with `scripts/asc.sh text` / `scripts/asc.sh shots`. Use the API path for a macOS version that has no
  review details yet: deliver crashes there.
- deliver pitfalls: the key JSON wants `key` (content), not a path. Never pipe deliver into `head`. Review details
  need all four contact fields, so leave them to the web UI.
- Screenshots: use the `app-store-screenshots` skill if it is installed.

## 5. The rest of App Store Connect

Run `scripts/asc.sh check <bundle id>`. It lists what is missing and exits 1 if anything is. Then go through
what it cannot see:

- **App Privacy**: Get Started (blue button in the grey box) > "Data Not Collected" if nothing leaves the user's
  devices to you or a partner > **Publish**.
- **Age rating**, **content rights** (No third-party content when the app shows only the user's data).
- **Paid apps**: Business > Paid Apps Agreement, bank account, tax forms (W-8BEN for non-US individuals). Until it is
  Active, submit with **Manually release** chosen.
- **Price** (base country USA) and **Availability**: select all, untick France / China mainland as needed,
  **Save**. Unsaved means sold nowhere. Untick "available on Mac" / Vision Pro for an iPad app when a native Mac
  app exists.
- **App Review**: contact (all four fields, entered by the user) and notes: first-run steps, where a menu bar app
  is, each permission's purpose, and what needs a second device. Answer automated checks up front: on the Mac,
  what uses `network.server` (process, port, Bonjour type, who connects); "no VPN functionality" when the text
  says VPN or the binary links `NetworkExtension`. Keep the real notes in App Store Connect, not in a public repo.
- **Build**: "+" on the version, once VALID and compliance is answered.

## 6. Submit and release

Add for Review on each version (iOS and macOS go in one submission), then Submit. An "automated message" asking
about an entitlement or VPN needs a reply **and** the same text in the review notes, then resubmit; no new build
when the answer is text. After approval with manual
release: check the agreement is Active, press Release, and only then publish links to
`https://apps.apple.com/app/id<apple id>`.

## Rules

- Do not submit, release, change price or availability, or accept agreements yourself. Tell the user the clicks.
- Read-only API calls are fine. Ask before any write (`rename`, `text`, `shots`).
- Store text and captions must match the build and the price. Re-read them when either changes.
- Name only Apple platforms in store text, captions and screenshots (Guideline 2.3.10): "your other devices",
  never "Windows" or "Android".
