# 07 Review, release, and the next version

## States after Submit

| State | Meaning | What you can do |
|---|---|---|
| Waiting for Review | In the queue | Remove from review (the version becomes editable again) |
| In Review | A reviewer has it | Wait. Answer messages in App Review (Resolution Center) |
| Rejected / Metadata Rejected | See the message | Metadata-only problems need no new build: edit and resubmit |
| Pending Developer Release | Approved, manual release chosen | **Release** when ready (agreements Active, site and links updated) |
| Ready for Distribution | Live, or going live in the next hours | |

Review usually takes one to two days. iOS and macOS versions in the same submission are reviewed together and may
come back separately.

## Automated messages before review

Some submissions come back within hours with "This is an automated message", before a reviewer opens the app. Two
came back for the Mac app in this submission (iOS passed):

| Message | Trigger | Answer |
|---|---|---|
| "includes the com.apple.security.network.server entitlement but does not appear to have matching functionality" | `network.server` in the entitlements, listening done by a bundled helper | Keep it if something really listens. Reply with what listens (process, protocol, port, Bonjour type), who connects and why the app must accept as well as connect, how connections are authenticated, and where the reviewer can see it. Otherwise remove the entitlement and upload a new build. |
| "the app contains VPN functionality": what user information is collected using VPN, for what purposes, shared with third parties? | "VPN" in the description, or `NetworkExtension` linked (even only for `NEHotspotConfiguration`) | If there is no VPN: say so, say what NetworkExtension is used for, what "VPN" in the text refers to, then answer the three questions (no data, no purpose, no sharing). |

Each message asks for two things: **reply** to it in App Store Connect, **and** add the same explanation to App
Review Information > Notes. Then resubmit. No new build is needed when the answer is text. Put both answers in the
notes before the first submission and the messages should not come at all.

## Guideline 2.3.10: other platforms

"The app or metadata includes information about third-party platforms ... Revise the app's screenshots to remove
Android references." This came back for an iOS app whose screenshots showed no Android at all: the description
listed "Linux, Windows and Android". The message names screenshots, but the description counts too.

What was removed, as an example:

| | Before | After |
|---|---|---|
| Description | "keeps your clipboard history and your passwords on your own devices — iPhone, iPad, Mac, Linux, Windows and Android — and syncs them directly between them. On your Wi-Fi, over a VPN such as a tailnet, or over Bluetooth" | "... on your own devices — iPhone, iPad and Mac — and syncs them directly between them. On your Wi-Fi, over your own private network, or over Bluetooth" |
| Description, last lines | "Hush is free software under the GNU GPL. The code is on GitHub, so you don't have to take my word for any of this." and the author credit | removed |
| Screenshot 6 caption | "Buy once. No subscription." / "Free software under the GNU GPL" | screenshot deleted |

The app itself still syncs with Android, Windows and Linux, and its in-app text mentioning them was not flagged. Store text and images
may not.

- Name only Apple platforms in the description, keywords, promotional text, captions and screenshots. "Your other
  devices" is fine; "Windows" or "Android" is not.
- Check the screenshots for device names (a "Pixel" or "Galaxy" in a device list) and captions, not only the UI.
- Fix it in App Store Connect (text, delete or replace screenshots), reply that you did, and resubmit. No new build.
- Remove from the same text anything else that reads as off-store: licence and source-code lines ("free software
  under the GPL, the code is on GitHub") were dropped from the description and the screenshot captions in the
  same pass, so that "free" could not be read as the price of a paid app.

## Questions reviewers ask often

- **"We could not find the app."** A menu bar app with no Dock icon, or a keyboard or AutoFill extension. Say where
  it is in the notes.
- **"The app requires an account."** Give a demo account, or the steps that create a local identity.
- **"Please explain why the app uses <entitlement or permission>."** One sentence per permission in the notes
  prevents most of these.
- **On the Mac: Accessibility, background processes, and running after quit** (2.4.5). State that helpers stop on
  quit and what Accessibility is used for.
- **Price and claims.** The description, captions and site must agree with the price: "free" on a paid app gets
  flagged. "Free software under the GPL" is about the licence and is fine.

## Releasing

1. Paid app: the Paid Apps Agreement is **Active**.
2. Press **Release** on each version. iOS and macOS can be released separately.
3. The store link `https://apps.apple.com/app/id<apple id>` works within an hour or so. Publish site changes that
   link to it **after** this, or say "coming soon" until then.
4. Tell users of an earlier non-store build what changes: a new bundle ID or container means new data, a new
   device in a sync network, a new Accessibility grant.

## The next version

- App Store Connect > "+" next to the platform > the new version number. Text, screenshots and review notes are
  copied from the previous version: edit only what changed. Add "What's New".
- Raise `MARKETING_VERSION`, reset or raise `CURRENT_PROJECT_VERSION`, archive, upload, and answer export
  compliance for the new build.
- Promotional text can change at any time without a new version.
- Re-run `scripts/asc.sh check` before submitting.
