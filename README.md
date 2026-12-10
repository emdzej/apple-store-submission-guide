# Apple App Store submission

A guide to getting an iOS, iPadOS and macOS app through App Store Connect from the command line where possible,
and to the exact clicks where not. It covers identity and signing, versions and uploads, export compliance
(France, China), store text and screenshots, pricing and availability, App Privacy, App Review, and the App
Sandbox port a Mac App Store app needs. It comes with scripts, examples and **skills for AI coding agents** in the
[Agent Skills](https://agentskills.io) format.

Everything here comes from one real submission. It was an open-source clipboard and password manager with a Rust
engine: an iPhone and iPad app with three extensions, and a Mac menu bar app with a bundled Rust daemon and two
extensions. Both were sold as one universal purchase. Verified with **Xcode 27.2**, **macOS 27**, **fastlane
2.241.2** and the App Store Connect API in December 2026. Where something comes from Apple's pages rather than from
doing it, the guide says so. So does every place where it was not confirmed.

## The 60-second version

```bash
export ASC_KEY_ID=ABC123DEFG ASC_ISSUER_ID=00000000-0000-0000-0000-000000000000   # an App Store Connect API key
scripts/archive-upload.sh --platform ios --project App.xcodeproj --scheme App --team TEAMID1234
scripts/inspect-archive.sh build/appstore/App.xcarchive    # versions, signatures, sandbox, encryption key
scripts/asc.sh builds com.example.app                       # processed? export compliance answered?
scripts/asc.sh check com.example.app                        # everything else App Store Connect still needs
```

Then do by hand what only the account holder can: App Privacy > Publish, the Paid Apps Agreement, the review
contact, Submit.

## The five things that cost the most time

| | |
|---|---|
| **No build to choose on the version page** | The build has no export compliance answer yet: TestFlight > Missing Compliance ([03](docs/03-export-compliance.md)) |
| **`ITSAppUsesNonExemptEncryption`** | `YES` without a code fails the upload. `NO` is false for an app with its own crypto. Leave it out and answer per build ([03](docs/03-export-compliance.md)) |
| **Extensions at version 1.0** | Every target's Info.plist must follow `MARKETING_VERSION` ([02](docs/02-versions-builds-upload.md)) |
| **Availability not saved** | The app is sold nowhere until the country list is saved ([05](docs/05-app-store-connect-checklist.md)) |
| **The Mac sandbox** | Helpers, keychain, container paths, user-chosen folders, quitting ([06](docs/06-mac-sandbox.md)) |

## Contents

| | |
|---|---|
| [01 Identity and the record](docs/01-identity-and-the-record.md) | App IDs, app groups, the App Store Connect record, universal purchase, signing, the API key |
| [02 Versions, builds, upload](docs/02-versions-builds-upload.md) | marketing version and build number, `xcodebuild` archive and export, what the output means |
| [03 Export compliance](docs/03-export-compliance.md) | exempt or not, the questionnaire, France, China mainland, the US report |
| [04 Text and screenshots](docs/04-text-and-screenshots.md) | fields and limits, fastlane deliver pitfalls, sizes, headless capture, demo data, API upload |
| [05 The App Store Connect checklist](docs/05-app-store-connect-checklist.md) | App Privacy, age rating, content rights, agreements, price, availability, App Review |
| [06 The Mac App Store sandbox](docs/06-mac-sandbox.md) | what works, what does not, helpers, keychain, bookmarks, Accessibility, testing |
| [07 Review and release](docs/07-review-and-release.md) | states, common reviewer questions, releasing, the next version |
| [08 Troubleshooting](docs/08-troubleshooting.md) | symptoms and fixes |

**Scripts**

| | |
|---|---|
| [`asc.sh`](scripts/asc.sh) / [`asc.py`](scripts/asc.py) | App Store Connect API: `check` (read-only), `builds`, `rename`, `text`, `shots`, `fastlane-key`. Never prints the key or the review contact |
| [`archive-upload.sh`](scripts/archive-upload.sh) | archive and upload (or export) with automatic signing |
| [`inspect-archive.sh`](scripts/inspect-archive.sh) | read-only: every bundle and helper in an archive, .app, .ipa or .pkg, with version, signer, sandbox and inherit |
| [`frame-screenshots.py`](scripts/frame-screenshots.py) | background, caption and capture, at the size App Store Connect wants |

**Examples**: [`ExportOptions-app-store.plist`](examples/ExportOptions-app-store.plist),
[`mac-app.entitlements`](examples/mac-app.entitlements), [`helper.entitlements`](examples/helper.entitlements),
[`xcodegen-versions.yml`](examples/xcodegen-versions.yml), [`metadata/`](examples/metadata) (the fastlane layout),
[`captions.json`](examples/captions.json), review notes for [iOS](examples/review-notes-ios.txt) and
[Mac](examples/review-notes-mac.txt).

**[`AGENTS.md`](AGENTS.md)**: operating rules for AI agents. What only the user may do, how to handle the API key,
the export compliance rules, and not taking over the user's screen.

## Agent skills

Four skills in the open [Agent Skills](https://agentskills.io/specification) format, usable by Claude Code and any
other client that supports it:

| Skill | Use it when |
|---|---|
| [`app-store-submission`](skills/app-store-submission/SKILL.md) | preparing a submission or a new version end to end, or asking what App Store Connect still needs |
| [`app-store-export-compliance`](skills/app-store-export-compliance/SKILL.md) | "Missing Compliance", `ITSAppUsesNonExemptEncryption`, France, China, encryption documentation |
| [`app-store-screenshots`](skills/app-store-screenshots/SKILL.md) | making, framing and uploading screenshots for iPhone, iPad and Mac |
| [`mac-app-store-sandbox`](skills/mac-app-store-sandbox/SKILL.md) | porting a Mac app, with helpers, to the App Sandbox |

Install (copies the folders into the skills directory; re-run to update):

```bash
make install-skills                         # to ~/.claude/skills (Claude Code)
./scripts/install-skills.sh --agents        # also to ~/.agents/skills
./scripts/install-skills.sh --dir DIR       # anywhere else, e.g. a project's .claude/skills
./scripts/install-skills.sh --check         # validate only
```

## Sources

- [App Store Connect Help](https://developer.apple.com/help/app-store-connect/): export compliance, China mainland compliance, availability, App Privacy
- [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) (2.4.5 for Mac apps)
- [App Store Connect API](https://developer.apple.com/documentation/appstoreconnectapi)
- [App Sandbox](https://developer.apple.com/documentation/security/app-sandbox) and [enabling sandbox inheritance](https://developer.apple.com/documentation/xcode/embedding-a-helper-tool-in-a-sandboxed-app)
- [fastlane deliver](https://docs.fastlane.tools/actions/deliver/)
- [Agent Skills specification](https://agentskills.io/specification)

---

Designed and built in Poland by [Michał Jaskólski](https://emdzej.pl)
