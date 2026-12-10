#!/usr/bin/env bash
# Archive an Xcode scheme and upload it to App Store Connect (or export the .ipa/.pkg), with automatic signing.
#
#   scripts/archive-upload.sh --platform ios|macos --scheme NAME (--project P.xcodeproj | --workspace W.xcworkspace)
#                             --team TEAMID [--export-only] [--out DIR] [-- extra xcodebuild settings]
#
# The version and build number come from the project (manageAppVersionAndBuildNumber is off): raise the build
# number (CURRENT_PROJECT_VERSION) before every upload of the same version. Signing in to the team in Xcode
# (Settings > Accounts) is enough; -allowProvisioningUpdates fetches the distribution certificate and profiles.
# Afterwards: scripts/inspect-archive.sh OUT/NAME.xcarchive checks versions, signatures and entitlements.
set -euo pipefail
platform='' scheme='' container=() team='' dest=upload out=build/appstore extra=()
while [ $# -gt 0 ]; do
  case $1 in
    --platform) platform=$2; shift;; --scheme) scheme=$2; shift;; --team) team=$2; shift;;
    --project) container=(-project "$2"); shift;; --workspace) container=(-workspace "$2"); shift;;
    --export-only) dest='export';; --out) out=$2; shift;;
    --) shift; extra=("$@"); break;;
    -h|--help) sed -n '2,11p' "$0"; exit 0;; *) echo "unknown option $1" >&2; exit 2;;
  esac; shift
done
[ -n "$platform" ] && [ -n "$scheme" ] && [ -n "$team" ] && [ ${#container[@]} -gt 0 ] || { sed -n '4,5p' "$0" >&2; exit 2; }
case $platform in ios) generic="generic/platform=iOS";; macos) generic="generic/platform=macOS";; *) echo "--platform ios or macos" >&2; exit 2;; esac
mkdir -p "$out"
archive="$out/$scheme.xcarchive"
rm -rf "$archive" "$out/export"
xcodebuild "${container[@]}" -scheme "$scheme" -configuration Release -destination "$generic" \
  -archivePath "$archive" -allowProvisioningUpdates DEVELOPMENT_TEAM="$team" ${extra[@]+"${extra[@]}"} archive -quiet
cat > "$out/ExportOptions.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>method</key><string>app-store-connect</string>
  <key>destination</key><string>$dest</string>
  <key>signingStyle</key><string>automatic</string>
  <key>teamID</key><string>$team</string>
  <key>manageAppVersionAndBuildNumber</key><false/>
  <key>uploadSymbols</key><true/>
</dict></plist>
PLIST
# Not -quiet: the upload progress and Apple's validation messages are the useful part of the output.
xcodebuild -exportArchive -archivePath "$archive" -exportPath "$out/export" \
  -exportOptionsPlist "$out/ExportOptions.plist" -allowProvisioningUpdates 2>&1 |
  grep -vE '^\s*$|IDEDistribution.*Created bundle' || true
if [ "$dest" = upload ]; then
  echo "uploaded $scheme; it shows in App Store Connect > TestFlight after processing (5-30 min): scripts/asc.sh builds <bundle id>"
else
  echo "exported to $out/export"
fi
