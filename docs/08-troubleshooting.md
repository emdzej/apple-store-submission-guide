# 08 Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Upload refused: `ITSAppUsesNonExemptEncryption` is true but there is no `ITSEncryptionExportComplianceCode` | `YES` needs a code that exists only after documents were approved | Remove the key and answer per build (03) |
| The version page shows no build to choose | The build is processing, or its export compliance is not answered | `asc.sh builds`, then TestFlight > the build > Missing Compliance |
| The build appears as version 1.0 | An `Info.plist` with a literal version, often an extension's | Map `CFBundleShortVersionString` to `$(MARKETING_VERSION)` in every target (02) |
| "The bundle version must be higher than the previously uploaded version" | Same build number for the same version and platform | Raise `CURRENT_PROJECT_VERSION` |
| `fastlane deliver` authentication fails with an API key JSON | `key_filepath` instead of `key`, or a path in `key` | `key` holds the `.p8` **content** (`asc.sh fastlane-key` writes the right file) |
| `deliver` stops part way without an error | Output piped into `head` (SIGPIPE) | Redirect output to a file |
| `deliver` fails on review information | Contact fields incomplete | All four fields, or leave review details to the web UI |
| `deliver --platform osx`: `No data` in `fetch_app_store_review_detail` | The macOS version has no review details yet | `asc.sh text` / `asc.sh shots`, or add review contact by hand first |
| Availability: API 404, app sold nowhere | Countries never saved | Pricing and Availability > Set Up Availability > Save |
| The France questionnaire asks for an "approval form" | Non-exempt encryption + "available in France" | Answer No and untick France (03) |
| No "Get Started" in App Privacy | It is the blue button in the grey box below the privacy URL | Get Started, answer, **Publish** |
| Mac: helper killed at launch | `inherit` plus other entitlements, or started without a sandboxed parent | Only `app-sandbox` + `inherit`, started by the app (06) |
| Mac: helper hangs at start, a keychain prompt appears | It found another build's legacy keychain item | Own service name for the sandboxed build (06) |
| Mac: "Operation not permitted" writing a backup | A path outside the container | Write in the container, copy via a security-scoped bookmark (06) |
| Mac: `kAXErrorCannotComplete` reading another app | Sandboxed AX read, process launched from a terminal | Test the store/TestFlight build launched normally; events still post (06) |
| Mac: helper keeps running after Quit | No stop in `applicationShouldTerminate` | Ask the helper to exit, with a short timeout, then reply `true` (06) |
| Archive: "failed with exit code 0 but produced no further output" | Xcode noise | Check that the archive exists, and go on |
| Export: "Upload Symbols Failed ... dSYM for <helper>" | Helper built outside Xcode | Harmless |
| Store screenshot rejected | Wrong size, or an alpha channel | Exact size from 04, flattened to RGB |
| Section titles clipped in a glass pill on macOS 26 | A large custom `Text` in `ToolbarItem(.navigation)` | `.sharedBackgroundVisibility(.hidden)` on that item (macOS 26+) |
| Screenshot shows the developer's LAN addresses or device names | Real network data in the demo | Demo mode with no discovery and fixed addresses (04) |
| Automated message: `network.server` "does not appear to have matching functionality" | The listener is in a helper, or nothing explains it | Reply and add to the notes: what listens, port, Bonjour type, who connects, authentication. Or remove the entitlement (07) |
| Automated message: "the app contains VPN functionality" | "VPN" in the description, or `NetworkExtension` linked | Reply and add to the notes: no VPN, what NetworkExtension is for, the three answers (07). Reword to "a private network" next time |
| Guideline 2.3.10: "third-party platforms", "remove Android references" | Other platforms named in the description or a caption, even when the screenshots themselves show none | Name only Apple platforms in all store text and images, reply, resubmit (07) |
