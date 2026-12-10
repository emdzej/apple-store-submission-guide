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
