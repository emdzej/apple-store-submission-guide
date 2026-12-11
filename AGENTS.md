# AGENTS.md

Operating rules for AI coding agents helping to put an iOS, iPadOS or macOS app on the App Store. Copy this file
into a project root or merge it into an existing `AGENTS.md` / `CLAUDE.md`. The same material is packaged as
installable skills in [`skills/`](skills). Human-facing detail is in [`docs/`](docs).

## 1. What you do, what the user does

You can: edit the project (versions, Info.plist, entitlements), archive and upload builds, check and fill in store
text and screenshots through the API, and tell the user exactly what to click.

Only the user does these. Never do them yourself, even if the API would allow it:

- accept agreements, enter bank or tax details;
- set or change the price or the availability;
- enter the App Review contact (their name, phone, email);
- answer legal questions as fact (export rules, China, France);
- **Submit for Review** and **Release**.

Ask before every write to App Store Connect (`asc.sh rename`, `text`, `shots`, `fastlane deliver`). Read-only
calls (`asc.sh check`, `asc.sh builds`) need no permission.

## 2. Credentials

- The API key: Key ID, Issuer ID, `AuthKey_<id>.p8` in `~/.appstoreconnect/private_keys/`. Read them from the
  environment (`ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_FILE`).
- **Never print, cat, echo, paste or log the `.p8` content.** Never write it into the repository. A fastlane key JSON
  goes to a `mktemp` file with mode 600 (`asc.sh fastlane-key`) and is deleted afterwards.
- If key content does end up in output, tell the user and recommend revoking the key.
- Keep the user's personal details (review contact, email, phone, bank, tax ID) out of files, commits and logs.

## 3. Before the first upload

```bash
grep -rn 'CFBundleShortVersionString\|CFBundleVersion\|MARKETING_VERSION\|CURRENT_PROJECT_VERSION' --include='*.plist' --include='*.yml' --include='*.pbxproj' .
```

- Every target, extensions included, maps the two keys to the build settings. A literal `1.0` anywhere ends up in
  the store.
- Every permission the binary can request has its purpose string.
- Decide export compliance with the user (section 5) and write the decision next to the key.

## 4. Uploading

```bash
scripts/archive-upload.sh --platform ios|macos --project P.xcodeproj --scheme S --team TEAMID
scripts/inspect-archive.sh build/appstore/S.xcarchive
scripts/asc.sh builds <bundle id>
```

- Raise `CURRENT_PROJECT_VERSION` before every upload of the same version. Platforms count separately.
- `manageAppVersionAndBuildNumber` stays false.
- `Upload Symbols Failed` for a helper built outside Xcode is harmless. Say so instead of retrying.
- Rebuild non-Xcode code (Rust, Go) before archiving, every time.

## 5. Export compliance

| The app | Say |
|---|---|
| Only Apple's HTTPS, or no crypto | exempt: `ITSAppUsesNonExemptEncryption = NO` |
| Its own crypto (rustls, SQLCipher, libsodium, E2E, VPN) | not exempt: leave the key out, answer per build (TestFlight > Missing Compliance) |

- Never set `NO` for a non-exempt app to avoid the questions.
- Never set `YES` without `ITSEncryptionExportComplianceCode`.
- Without an ANSSI declaration, the user must untick **France** in Availability. The questionnaire answer alone
  does not remove it.
- China mainland: the security assessment is for E2E messaging or AI-generated content. Recommend excluding China
  unless the user has an ICP filing.
- Mention the US annual self-classification report as "usually required, confirm with BIS". Do not state it as
  settled.

## 6. Store text and screenshots

- The macOS version has its own text and screenshots. Write them for the Mac.
- The text and captions must match the build and the price. Re-read them after any price or feature change.
- Name only Apple platforms in store text, captions and screenshots (Guideline 2.3.10). "Your other devices", not
  "Windows and Android".
- Avoid "VPN" in store text unless the app is one: it triggers a VPN questionnaire. Write "a private network
  such as Tailscale".
- Review notes stay in App Store Connect, not in a public repository. Templates are in `examples/`.
- Screenshots use demo data only: invented names, `example.com`, no real network, fixed demo addresses. Inspect
  every image before upload.
- `fastlane deliver`: the key JSON field is `key` (content). Never pipe deliver into `head`. A macOS version with no
  review details crashes deliver; use `asc.sh text` / `asc.sh shots` instead.

## 7. The user's screen

Capturing a Mac window, testing paste into another app, and launching the app all take the user's focus.

- Ask before each such run, say what will appear, and do **one** run.
- Never call `activate` on another app, and never loop over GUI launches.
- Prefer headless checks: simulators via `simctl`, sandboxed helpers driven from a terminal, a Debug build that
  starts its helper and quits.
- If the user says you are taking their focus: stop everything, close what you opened, restore what you quit.

## 8. The Mac App Store

Every Mac App Store app is sandboxed. Before porting, list what the sandbox forbids and agree with the user what
goes. Details: [`docs/06-mac-sandbox.md`](docs/06-mac-sandbox.md), skill `mac-app-store-sandbox`.

- Helpers in `Contents/MacOS`: only `app-sandbox` + `inherit`, signed in the copy phase, verified after export.
- A sandboxed helper's keychain items: a **new service name**, or it reads another build's items and blocks on a
  prompt.
- Quitting the app stops its helpers.
- `network.server`: explain in the review notes what listens (process, port, Bonjour type) and who connects, or
  the submission is stopped by an automated check.
- When a real copy of the app runs on the same Mac, test with a separate port, a separate data directory, and no
  shared app group socket.

## 9. Verify before reporting

```bash
scripts/asc.sh check <bundle id>     # exits 1 and lists what is missing
```

Then tell the user what the API cannot see: App Privacy published, Paid Apps Agreement active. "Uploaded" is not
"selectable": a build needs `VALID` and answered compliance.

## Common mistakes, ranked

1. `ITSAppUsesNonExemptEncryption = NO` on an app with its own crypto, or `YES` without a code.
2. An extension left at version 1.0.
3. Printing the API key while debugging fastlane.
4. Forgetting to **save** Availability, so the app is sold nowhere.
5. Answering "not in France" and leaving France ticked.
6. Store captions saying "free" on a paid app.
7. Real names, IPs or device names in screenshots.
8. Reusing the iPhone description for the Mac.
9. Looping GUI test runs on the user's Mac.
10. Mac: a helper with extra entitlements next to `inherit`, or one that keeps running after Quit.
11. Mac: `network.server` with no explanation in the review notes, or "VPN" in the text of an app that is not one.
12. Other platforms (Android, Windows) named in the description or captions.
