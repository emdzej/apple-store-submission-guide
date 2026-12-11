# 06 The Mac App Store and the App Sandbox

Every Mac App Store app runs in the App Sandbox (App Review Guideline 2.4.5(i)). There are no exceptions. Apps
that cannot be sandboxed ship outside the store with a Developer ID signature and notarisation. An app built for
Developer ID first usually needs a port. This page is what that port involves.

## What still works in the sandbox

With the right entitlement ([`examples/mac-app.entitlements`](../examples/mac-app.entitlements)):

| Need | Entitlement | Notes |
|---|---|---|
| Outgoing connections | `network.client` | |
| Listening (a QUIC/TCP server, Bonjour advertising) | `network.server` | Bonjour browsing and advertising worked inside the sandbox with both. Add `NSLocalNetworkUsageDescription` and `NSBonjourServices`. Automated review stops the submission unless the notes say what listens and why (07). |
| Bluetooth | `device.bluetooth` | Plus `NSBluetoothAlwaysUsageDescription`. |
| Files the user picks | `files.user-selected.read-write` | NSOpenPanel and NSSavePanel grant access to the chosen item. |
| A folder kept across launches | `files.bookmarks.app-scope` | A security-scoped bookmark (below). |
| Keychain | none | Items the app creates. See "the keychain" below. |
| Touch ID / LocalAuthentication | none | |
| Clipboard | none | |
| Launch at login | none | `SMAppService.mainApp.register()`. |
| Global hotkeys | none | Carbon `RegisterEventHotKey`. |
| Posting keystrokes into other apps | none | Needs Accessibility, granted by the user (below). |
| App group with extensions | `application-groups` | |

## What does not work

- **Running system tools.** `Process` can start a binary, but a child inherits the sandbox. `networksetup`,
  `security`, `defaults write` on other domains, `launchctl` and `osascript` against other apps fail. Typical
  losses: joining a Wi-Fi network, reading saved Wi-Fi passwords from the System keychain, installing a command
  into `/usr/local/bin`.
- **Writing anywhere.** Only the container, the app group's container, `NSTemporaryDirectory()`, and what the user
  picked are writable. `/tmp` is not shared with other processes.
- **Leaving work running after quit** (Guideline 2.4.5(iii)). Processes may not keep running after the user quits
  without consent. Stop helpers in `applicationShouldTerminate`, or ship them as a login item the user turns on.

Decide what to drop before porting, and say so in the store text and docs. Ship the dropped features outside the
store, for example as a separate command-line download.

## Data moves into the container

`NSHomeDirectory()` and `~` expand to `~/Library/Containers/<bundle id>/Data` inside the sandbox. Code that builds
paths from `~` keeps working and lands in the container. A Developer ID build's data in the real
`~/Library/Application Support` is **not** visible. Users moving from a Developer ID build to the store build start
empty. Tell them how to bring their data across (a sync, an export and import, a restore).

Unix domain sockets live in the container or the group container too. Their path must stay under **104 bytes**.
`/Users/<long name>/Library/Group Containers/<TEAM>.<group>/x.sock` is close; keep socket file names short.

## Helpers: command-line binaries inside the app

A helper in `Contents/MacOS` (a daemon written in Rust, a CLI) that the app starts with `Process` or `posix_spawn`
runs in the app's sandbox if it is signed with exactly two entitlements
([`examples/helper.entitlements`](../examples/helper.entitlements)):

```xml
<key>com.apple.security.app-sandbox</key><true/>
<key>com.apple.security.inherit</key><true/>
```

Sign it in the build phase that copies it, with hardened runtime and a unique identifier:

```sh
codesign --force --options runtime --entitlements helper.entitlements \
  --identifier "com.example.app.$name" --sign "${EXPANDED_CODE_SIGN_IDENTITY:--}" "$DEST/$name"
```

The export re-signs it with Apple Distribution and keeps both entitlements and the identifier. Verify with
`scripts/inspect-archive.sh`. Apple documents that a child with `inherit` plus any other entitlement is killed at
launch. A helper started by hand from a terminal also fails: there is no parent sandbox to inherit.

Environment: `Process` passes the app's environment on, including `APP_SANDBOX_CONTAINER_ID`. A helper can test
that variable to know it is sandboxed, for example to choose a different keychain item name.

## The keychain

A sandboxed helper with only `inherit` has no `application-identifier`, so it uses the **file-based login
keychain** with ACLs, not the data-protection keychain. Two things follow:

1. **Item names collide across builds.** If a Developer ID build created `service = app.example` items, the store
   build's helper finds them. Reading them triggers "<helper> wants to use your confidential information"
   prompts, and the process blocks in `SecKeychainItemCopyContent` until someone answers. Give the sandboxed build
   its **own service name**.
2. **ACL prompts after re-signing.** A legacy item trusts the creator's designated requirement. A build signed
   differently is asked again. Repeated "Always Allow" prompts that keep coming back point to the partition list.
   `security set-generic-password-partition-list -S apple-tool:,apple:,teamid:TEAMID -s <service> -a <account>`
   fixes existing items for a team-signed app. This needs the login password.

## Folders the user chose, used by a helper

Access granted by an open panel belongs to the app process. Do not rely on a helper started later being able to
use it. A robust pattern:

- the helper writes only inside the container (for example `.../Application Support/App/backups`);
- the app stores a **security-scoped bookmark** of the folder the user picked
  (`url.bookmarkData(options: .withSecurityScope)`), resolves it at launch, calls
  `startAccessingSecurityScopedResource()`, and copies new files from the container to the folder;
- the app deletes from the folder only files it copied there itself, and records their names.

## Accessibility in a sandboxed app

What was observed with a sandboxed build that has been granted Accessibility:

- **Posting events works.** `CGEvent` keystrokes and a ⌘V after writing the pasteboard arrived in TextEdit exactly.
- **Reading other apps through the AX API failed** with `kAXErrorCannotComplete` (-25204) for
  `kAXFocusedUIElementAttribute` and `kAXFocusedWindowAttribute`. That was with the app binary started **from a
  terminal**, where macOS attributes the Accessibility permission to the terminal. Whether a copy launched normally
  (Finder, `open`) and granted Accessibility in its own name can read other apps was **not** confirmed. Test it in
  the TestFlight or store build before relying on caret positions or window titles of other apps.

Explain every Accessibility use in the App Review notes. Mac App Review asks.

## Testing a sandboxed build without taking the desktop

- Build Debug with the sandbox entitlements. Run the binary with a flag that does its work and quits, for example
  "start the helper and print the menu". The helper starts inside the sandbox, and nothing appears on screen.
- Drive the helper from a terminal (its control socket is reachable from outside the sandbox) and check
  networking, the keychain and file writes from there.
- Use a different port, no group socket, and a demo data directory when a real copy of the app runs on the same Mac.
  Two copies sharing an app group otherwise share its socket.
- Anything that needs a window (screenshots, paste tests) takes the user's focus: ask, do one run, then stop.

## Universal purchase and the Mac build

- The Mac build takes the iOS bundle ID (`com.example.app`). Extensions can reuse the iOS extension IDs.
- `CURRENT_PROJECT_VERSION` counts per platform. The first Mac upload can be build 1 even if iOS is at build 7.
- `xcodebuild archive` for macOS uses `-destination 'generic/platform=macOS'`. The export produces a `.pkg`
  signed with the Mac Installer Distribution certificate. Automatic signing creates it.
- Export compliance is answered for Mac builds too, separately from iOS (03).
