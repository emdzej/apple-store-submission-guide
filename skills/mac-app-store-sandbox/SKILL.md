---
name: mac-app-store-sandbox
description: Port a macOS app to the App Sandbox for the Mac App Store. Use when a Mac app is being prepared for the Mac App Store, has a bundled helper or daemon (Rust, Go, a CLI) in Contents/MacOS, a helper crashes or hangs only when sandboxed, keychain prompts appear for a sandboxed build, files outside the container fail with Operation not permitted, a folder chosen by the user must stay writable, Accessibility or CGEvent paste in a sandboxed app, or App Review guideline 2.4.5 (processes after quit).
compatibility: macOS 14+ deployment, Xcode 27.2 verified, macOS 27.
metadata:
  repo: emdzej/apple-store-submission-guide
  verified-with: "Xcode 27.2, macOS 27, a menu bar app with a Rust daemon and two extensions"
---

# Mac App Store sandbox

Every Mac App Store app is sandboxed, with no exceptions. Start by listing what the app does that the sandbox
forbids, and agree with the user what to drop or move outside the store.

## 1. Audit

```bash
grep -rnE 'Process\(\)|NSTask|posix_spawn|/usr/(s)?bin/|networksetup|security |launchctl|osascript|NSAppleScript|AXUIElement|CGEvent|SecItem|SecKeychain|/Library/|NSHomeDirectory|expandingTildeInPath' --include='*.swift' --include='*.m' --include='*.rs' .
```

| Found | In the sandbox |
|---|---|
| Running system tools (`networksetup`, `security`, `launchctl`, `osascript`) | fails, so drop the feature or move it to a CLI shipped outside the store |
| Own helper binary started with `Process` | works if signed with only `app-sandbox` + `inherit` (`assets/helper.entitlements`) |
| Paths from `~` | land in `~/Library/Containers/<id>/Data/...`; data from a non-store build is not visible |
| Writing to a user-chosen folder later | needs a security-scoped bookmark held by the app |
| Legacy keychain items shared with a non-store build | name collision, prompts, a blocked helper: use a new service name |
| Helpers still running after Quit | not allowed (2.4.5): stop them in `applicationShouldTerminate` |
| `CGEvent` posting with Accessibility | works |
| AX reads of other apps | failed (-25204) when launched from a terminal; verify in a normally launched build |

## 2. Entitlements

Start from `assets/mac-app.entitlements`. Keep only what is used: `network.client`, `network.server` (listening,
Bonjour), `device.bluetooth`, `files.user-selected.read-write`, `files.bookmarks.app-scope`,
`application-groups` (team-prefixed on macOS). Purpose strings: `NSLocalNetworkUsageDescription`,
`NSBonjourServices`, `NSBluetoothAlwaysUsageDescription`. Avoid temporary exceptions: each needs a justification
form and invites rejection. `network.server` is checked automatically: if a helper listens, the review notes must
say what listens, on which port and Bonjour type, who connects and why, or the submission is stopped.

## 3. Helpers

Sign in the copy phase, then verify the export:

```bash
codesign --force --options runtime --entitlements helper.entitlements \
  --identifier "<bundle id>.<name>" --sign "${EXPANDED_CODE_SIGN_IDENTITY:--}" "$DEST/<name>"
scripts/inspect-archive.sh build/App.xcarchive      # sandbox yes, inherit yes, nothing else on helpers
```

A helper can detect the sandbox with `APP_SANDBOX_CONTAINER_ID` in its environment. Unix socket paths stay under
104 bytes.

## 4. Data and keychain

- New container: the store build starts empty. Plan a migration (sync, export/import, restore) and tell users.
- Sandboxed helper keychain: a new service name, so it never reads (or triggers prompts for) items another build
  created.
- User-chosen folder: the helper writes in the container, and the app copies to the bookmarked folder. Delete only
  files the app itself copied there.

## 5. Quit

```swift
func applicationShouldTerminate(_ s: NSApplication) -> NSApplication.TerminateReply {
    Task { await stopHelper(timeout: 2); NSApp.reply(toApplicationShouldTerminate: true) }
    return .terminateLater
}
```

Skip it for debug and scripted runs that share a helper with something else.

## 6. Test without taking the desktop

Build Debug with the sandbox. Run the binary with a flag that starts the helper and quits (nothing is shown). Drive
the helper from a terminal: networking, keychain, file writes. Use a separate port, a separate data directory, and
no shared group socket when a real copy runs on the same Mac. GUI checks (screenshots, paste into TextEdit) take
the user's focus: ask, run once, stop.

## 7. Store side

Bundle ID = the iOS app's for universal purchase. `-destination 'generic/platform=macOS'`, export as a `.pkg`.
Review notes: where the menu bar icon is, each Accessibility use, that helpers are inherit-sandboxed and stop on
quit, that there are no temporary exceptions, what uses `network.server`, and "no VPN functionality" if the text
mentions a VPN.
