---
name: app-store-screenshots
description: Make and upload App Store screenshots for iPhone, iPad and Mac. Use when someone needs store screenshots, asks which sizes App Store Connect accepts, wants captions or framed screenshots, needs to capture a simulator or a Mac window without touching the desktop, has a screenshot rejected for size or transparency, or wants to upload screenshots with fastlane or the App Store Connect API.
compatibility: macOS with Xcode simulators (27.2 verified); Python 3 with Pillow for framing; an App Store Connect API key for uploading (scripts/asc.sh).
metadata:
  repo: emdzej/apple-store-submission-guide
  verified-with: "Xcode 27.2 simulators, macOS 27 screencapture, App Store Connect API v1"
---

# App Store screenshots

Script paths are relative to this skill's folder.

## 1. Sizes (one set per display type is enough; up to 10 each)

| Display type | Pixels |
|---|---|
| `APP_IPHONE_67` (6.9") | 1320 × 2868, the iPhone Pro Max simulator |
| `APP_IPAD_PRO_3GEN_129` (13") | 2064 × 2752, the iPad Pro 13-inch simulator |
| `APP_DESKTOP` (Mac) | 2880 × 1800, 2560 × 1600, 1440 × 900 or 1280 × 800 |

PNG or JPEG, no alpha channel.

## 2. Demo data, never real data

Build a demo setup: invented names, `example.com`, made-up passwords, no discovery of the real network, fixed
private addresses wherever the app shows "this device's address". Wipe it before and after. Look at every image
for real device names, IPs, notification banners or account names before uploading.

## 3. Capture

**iPhone / iPad**, headless:

```bash
xcrun simctl boot "$SIM"; xcrun simctl bootstatus "$SIM" -b
xcrun simctl status_bar "$SIM" override --time 9:41 --batteryLevel 100 --batteryState charged --wifiBars 3 --cellularBars 4
xcrun simctl ui "$SIM" appearance light
xcrun simctl launch "$SIM" <bundle id> -demoTab 1 -AppleLanguages "(pl)"
xcrun simctl io "$SIM" screenshot --type=png raw/pl/passwords.png
```

Add Debug-only launch arguments that open each screen, so nothing has to be tapped.

**Mac**: a window must be on screen. The app (Debug) prints `SHOT <name> <windowNumber>` when a screen is ready,
and a script outside captures `screencapture -x -o -l <windowNumber> raw/en/<name>.png`. `cacheDisplay` misses
sidebar materials, so do not use it for store images. **This takes the user's focus: ask first, run once per
language, then stop.** Never call `activate` on other apps without saying so.

## 4. Frame and caption

```bash
python3 -m venv /tmp/v && /tmp/v/bin/pip -q install pillow
/tmp/v/bin/python scripts/frame-screenshots.py assets/captions.json raw/ screenshots/   # copy and edit the captions first
```

`"size": "capture"` keeps simulator sizes, `"size": [2880, 1800]` is for Mac windows. Captions name only Apple platforms (Guideline 2.3.10). Captions are store claims:
they must agree with the price ("Buy once", not "Free" on a paid app) and with features in this build.

## 5. Upload

```bash
scripts/asc.sh shots <bundle id> IOS APP_IPHONE_67 screenshots/iphone/      # <dir>/<locale>/*.png, replaces the set
scripts/asc.sh shots <bundle id> MAC_OS APP_DESKTOP screenshots/mac/
```

Or `fastlane deliver --skip_metadata true --overwrite_screenshots true` with
`screenshots/<locale>/*.png`. deliver works out the display type from the size. Never pipe deliver into `head`.
Ask before uploading: it replaces what is there.
