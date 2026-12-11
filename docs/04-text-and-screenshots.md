# 04 Store text and screenshots

## What is set where

| Level | Fields | Shared between platforms? |
|---|---|---|
| App (App Information) | name (30), subtitle (30), categories, privacy policy URL, age rating, content rights | Yes, one set for iOS and macOS |
| Version (per platform) | description (4000), keywords (100, comma-separated), promotional text (170), support URL, marketing URL, "What's New" (not for a first version), screenshots, App Review notes and contact | No: the macOS version has its own |

Limits are characters, and App Store Connect counts them as it displays them. `keywords.txt` with a trailing
newline from `echo` still fits if the text is exactly 100.

**Name only Apple platforms** in the description, keywords, captions and screenshots (Guideline 2.3.10): no
"Windows, Linux and Android", even when the app really syncs with them. Say "your other devices".

Words that trigger automated review questions: **"VPN"** in the description (or a binary linking
`NetworkExtension`) brings a VPN questionnaire even when the app only works *over* the user's own VPN. Prefer "a
private network such as Tailscale", or answer it up front in the review notes (07).

Write the macOS description for the Mac: its shortcuts, menu bar, Touch ID. Do not reuse the iPhone text with
"Face ID" and "keyboard" in it. App Review reads both.

## The fastlane layout

`fastlane deliver` reads one folder per locale:

```
metadata/
  copyright.txt  primary_category.txt  secondary_category.txt
  en-US/ name.txt subtitle.txt description.txt keywords.txt promotional_text.txt
         support_url.txt marketing_url.txt privacy_url.txt
  pl/    ...
```

([`examples/metadata/`](../examples/metadata)). Keep App Review notes **out of this folder and out of a public
repository**: they are written for the reviewer, name internals (ports, helpers, entitlements) and change with
every rejection. App Store Connect copies them to the next version, so it is enough to keep them there.

```sh
KEY=$(scripts/asc.sh fastlane-key)            # temporary JSON: key_id, issuer_id, key (the .p8 content)
fastlane deliver --api_key_path "$KEY" --app_identifier com.example.app --platform ios --app_version 0.2.0 \
  --metadata_path ./metadata --screenshots_path ./screenshots --skip_binary_upload true \
  --overwrite_screenshots true --submit_for_review false --run_precheck_before_submit false --force true
rm -f "$KEY"
```

What goes wrong with `deliver`:

| Symptom | Cause, fix |
|---|---|
| `key_filepath` ignored, authentication fails | The API key JSON wants `key`: the **content** of the `.p8`, not a path. Do not test by printing the JSON. |
| Upload stops half way, no error | The output was piped into `head`. SIGPIPE killed deliver. Redirect to a file instead. |
| Fails on review information | A `review_information` folder or review notes need **all four** contact fields: first name, last name, phone, email. Leave review details to the web UI, or fill them all in. |
| `--platform osx` stops with `No data` in `fetch_app_store_review_detail` | The macOS version has no App Review details yet. Set the text and screenshots through the API (`scripts/asc.sh text` and `shots`), or add the review contact by hand first. |

## Screenshot sizes that are accepted

| Display type | Size (portrait unless noted) | From |
|---|---|---|
| `APP_IPHONE_67` (6.9") | 1320 × 2868 | iPhone Pro Max simulator, `simctl io screenshot` |
| `APP_IPAD_PRO_3GEN_129` (13") | 2064 × 2752 | iPad Pro 13-inch simulator |
| `APP_DESKTOP` (Mac) | 2880 × 1800, 2560 × 1600, 1440 × 900 or 1280 × 800 (landscape, 16:10) | a framed window capture |

One set per display type is enough: App Store Connect scales the largest iPhone and iPad sets down to the other
devices. Up to 10 per set. PNG or JPEG, **no transparency**: flatten to RGB.

## Taking them without a person at the keyboard

**iOS** (no Simulator window, nothing on the desktop):

```sh
xcrun simctl boot "$SIM"; xcrun simctl bootstatus "$SIM" -b
xcrun simctl status_bar "$SIM" override --time 9:41 --batteryLevel 100 --batteryState charged --wifiBars 3 --cellularBars 4
xcrun simctl ui "$SIM" appearance dark            # or light
xcrun simctl launch "$SIM" com.example.app -demoTab 1   # launch arguments land in UserDefaults
xcrun simctl io "$SIM" screenshot --type=png out/passwords.png
```

Drive each screen with launch arguments that only a Debug build reads. For example `-demoTab`, `-demoOpenFirst`,
`-AppleLanguages "(pl)"`. Then nothing has to be tapped.

**macOS**: a window has to be on screen to be captured. `screencapture -x -o -l <windowID> out.png` takes only
that window (`-o` drops the shadow, `-x` the sound). Have a Debug build print its window number when each screen is
ready, and capture from outside. `NSView.cacheDisplay` and `bitmapImageRepForCachingDisplay` do **not** draw
sidebar and source-list materials, so offscreen renders look wrong in exactly the place a store screenshot shows.
Ask the person at the Mac before running it, and keep it to one run per language: it takes their focus.

## Demo data only

- A demo identity, demo names ("Alex", "Zoë"), `example.com` addresses, made-up passwords.
- **Nothing from the real network.** Turn off discovery (mDNS) in the demo, and override any "this device's address"
  display with fixed private addresses, or the screenshot publishes the developer's LAN layout.
- Wipe the demo data before and after. A sandboxed Mac app's container is the same one the App Store build will use
  later.
- Look at every picture before uploading: real device names, real IPs, a real notification banner.

## Captions

Framing (background, caption, the capture): [`scripts/frame-screenshots.py`](../scripts/frame-screenshots.py) with
[`examples/captions.json`](../examples/captions.json).

Captions are claims, like the description. Re-read them whenever the price or a feature changes. "Free, no
subscription" on a paid app is a rejection waiting to happen.

## Uploading through the API

The upload is three steps per file: reserve (`POST /v1/appScreenshots` with name and size), PUT the bytes to the
returned upload operations, and commit (`PATCH` with `uploaded: true` and the file's MD5). `scripts/asc.sh shots`
does that for a folder per locale, replacing the set:

```sh
scripts/asc.sh shots com.example.app MAC_OS APP_DESKTOP screenshots/     # screenshots/<locale>/*.png
```

App Store Connect processes each file for about a minute. `asc.sh check` then counts them per display type.
