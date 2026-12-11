# 05 Everything else App Store Connect asks for

`scripts/asc.sh check <bundle id>` lists what the API can see as missing. This page covers each item, plus the two
the API cannot see.

## App Privacy (the "nutrition label")

App Store Connect > the app > **App Privacy** (in the sidebar, under General). The page shows the privacy policy
URL, an optional User Privacy Choices URL, and a **Get Started** button in a grey box. That button is easy to miss.

- **Get Started** > "Do you or your third-party partners collect data from this app?"
- Apple counts data as **collected** when it leaves the device in a way that lets you or a partner access it
  beyond servicing the request in real time. Data that goes only to the user's own devices, or to a server you
  cannot read (end-to-end encrypted), is not collected. Crash reports that Apple gathers from users who opt in do
  not count. A third-party analytics or crash SDK does.
- Then **Publish** (top right). An unpublished answer blocks submission, and the API cannot tell whether it is
  published.
- Leave User Privacy Choices URL empty unless there is a page where users opt out of collection.

The privacy policy URL is required even for "Data Not Collected". A short page saying what the app stores,
where, and which permissions it asks for is enough.

## Age rating

App Information > Age Rating > Edit. A utility with no user-generated content, no web browsing, and no
gambling-like features answers None or No to everything. That gives 4+.

## Content rights

App Information > "Does your app contain, show, or access third-party content?" Answer **No** when the app shows
only the user's own data. It is a separate field from the age rating, and submission is blocked without it.

## Pricing and Availability

### Paid apps: agreements first

Business > Agreements > **Paid Apps Agreement**: accept it (Account Holder or Admin), then:

- **Bank account.** An IBAN works for European accounts. Payouts come in the account's currency.
- **Tax forms.** A non-US individual files **W-8BEN**. A tax treaty (for example Poland-US) reduces US withholding
  if a foreign tax ID is entered. Each country's own tax forms may follow.

The agreement is "Pending" until Apple checks the bank details: hours to a few days. A version can be submitted and
approved meanwhile, but a paid app cannot go on sale until the agreement is **Active**. Choose
**Manually release this version** on the version page so an approved build waits for you.

### Price

Add Pricing > base country (United States is usual) > a price point. Apple's list has both `$4.99` and `$5.00`.
Other storefronts follow automatically, with tax included where the storefront includes it. Universal purchase:
one price for the iOS and macOS app together.

### Availability

**Set Up Availability** (or Edit) > select all > untick what you must > **Save**. Until it is saved, the app has
**no** availability record and is sold nowhere: the API returns 404 for it. Typical exclusions for an app with
non-exempt encryption: **France** (no ANSSI declaration) and **China mainland** (no ICP filing). See 03.

Untick "Make this app available on Mac (Apple silicon)" and "Apple Vision Pro" for an iPad app when a native Mac app
exists, or when the iPad app has not been tried there.

"Make available in new countries automatically" is on by default. Keep it in mind if a new country turns out to need
a declaration.

## App Review information

On each version (iOS and macOS separately):

- **Sign-in required.** Untick it if there is no account. If there is one, give a working demo account.
- **Contact.** First name, last name, phone, email. All four are required. `asc.sh check` reports whether they are
  set without printing them.
- **Notes.** Up to 4000 characters. They are read before the first tap. Use them for:
  - the first-run steps with the exact button names;
  - where the app is when it has no Dock icon (menu bar apps), or no icon at all (extensions);
  - every permission and the one thing it is used for;
  - what needs a second device, and that it is optional for review;
  - on the Mac: Accessibility use, helpers, and that quitting stops them (06);
  - on the Mac: why `network.server` is needed (what listens, on which port, who connects), if it is in the
    entitlements: automated review asks otherwise;
  - "no VPN functionality" if the text says VPN or the binary links `NetworkExtension` (07).

  Templates: [`examples/review-notes-ios.txt`](../examples/review-notes-ios.txt),
  [`examples/review-notes-mac.txt`](../examples/review-notes-mac.txt). Keep the real notes in App Store Connect,
  not in a public repository (04).

A Mac app with only standard entitlements has no "App Sandbox information" to fill in. That form is for
**temporary exception** entitlements.

## The build

The build section of a version is filled from TestFlight builds that are `VALID` and have export compliance
answered (03). Choose **"+"** next to Build.

## Submit

**Add for Review** on each version. An iOS and a macOS version of the same record go into one submission. Then
**Submit**. The state moves through "Waiting for Review", "In Review", and then "Pending Developer Release" (manual
release) or "Ready for Distribution".

## The two things to check by eye

1. App Privacy is **published**.
2. For a paid app, the Paid Apps Agreement is **Active** before you press Release.
