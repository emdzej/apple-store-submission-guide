#!/usr/bin/env bash
# Read-only check of what is about to be (or was) uploaded: every bundle and helper executable, its version, its
# signature and the entitlements that matter to App Review.
#
#   scripts/inspect-archive.sh PATH     PATH: an .xcarchive, .app, .ipa or .pkg
#
# Flags: bundles whose CFBundleShortVersionString differs from the app's (extensions left at 1.0 are rejected),
# a Mac app or helper that is not sandboxed, a helper in a sandboxed Mac app without com.apple.security.inherit,
# get-task-allow in a distribution signature, and the ITSAppUsesNonExemptEncryption choice.
set -euo pipefail
src=${1:?usage: inspect-archive.sh PATH}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
case $src in
  *.xcarchive) app=$(find "$src/Products/Applications" -maxdepth 1 -name '*.app' | head -1);;
  *.app) app=$src;;
  *.ipa) unzip -q "$src" -d "$tmp"; app=$(find "$tmp/Payload" -maxdepth 1 -name '*.app' | head -1);;
  *.pkg) pkgutil --expand-full "$src" "$tmp/pkg" >/dev/null; app=$(find "$tmp/pkg" -maxdepth 4 -name '*.app' | head -1);;
  *) echo "not an .xcarchive, .app, .ipa or .pkg: $src" >&2; exit 2;;
esac
[ -d "${app:-}" ] && echo "app: $app" || { echo "no .app found in $src" >&2; exit 1; }
plist() { /usr/libexec/PlistBuddy -c "Print :$2" "$1" 2>/dev/null || true; }
info() { [ -f "$1/Contents/Info.plist" ] && echo "$1/Contents/Info.plist" || echo "$1/Info.plist"; }
ent() { codesign -d --entitlements - --xml "$1" 2>/dev/null | plutil -convert json -o - - 2>/dev/null || echo '{}'; }
has() { python3 -c 'import json,sys; d=json.load(sys.stdin); print("yes" if d.get(sys.argv[1]) is True else "no")' "$2" <<<"$1"; }
mac=no; [ -d "$app/Contents" ] && mac=yes
main_ver=$(plist "$(info "$app")" CFBundleShortVersionString)
problems=0
warn() { echo "  ! $*"; problems=$((problems + 1)); }

report() { # $1 = path, $2 = kind
  local p=$1 e auth id ver build
  e=$(ent "$p")
  auth=$(codesign -dvv "$p" 2>&1 | sed -n 's/^Authority=//p' | head -1)
  id=$(codesign -dvv "$p" 2>&1 | sed -n 's/^Identifier=//p')
  if [ "$2" = exe ]; then ver=''; build=''; else ver=$(plist "$(info "$p")" CFBundleShortVersionString); build=$(plist "$(info "$p")" CFBundleVersion); fi
  local rel=${p#"$app"}; rel=${rel#/}
  printf '%s  %s\n' "${rel:-$(basename "$app")}" "$id${ver:+  $ver ($build)}"
  printf '    signed by: %s\n' "${auth:-ad hoc or unsigned}"
  if [ "$2" != exe ] && [ -n "$ver" ] && [ "$ver" != "$main_ver" ]; then warn "version $ver, the app is $main_ver"; fi
  if [ "$(has "$e" com.apple.security.get-task-allow)" = yes ]; then
    case $auth in Apple\ Distribution*|3rd\ Party*) warn "get-task-allow in a distribution signature";; esac
  fi
  if [ $mac = yes ]; then
    local sb inh
    sb=$(has "$e" com.apple.security.app-sandbox); inh=$(has "$e" com.apple.security.inherit)
    printf '    sandbox: %s%s\n' "$sb" "$([ "$2" = exe ] && echo ", inherit: $inh")"
    if [ "$sb" = no ]; then warn "not sandboxed (required on the Mac App Store)"; fi
    if [ "$2" = exe ] && [ "$inh" = no ]; then warn "helper without com.apple.security.inherit: it would get its own (empty) sandbox or fail to launch"; fi
    if [ "$2" = exe ] && [ "$(echo "$e" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))')" -gt 2 ]; then
      warn "a helper with inherit may carry only app-sandbox and inherit"
    fi
  fi
}

report "$app" app
while IFS= read -r x; do report "$x" appex; done < <(find "$app" -maxdepth 4 -name '*.appex')
if [ $mac = yes ]; then
  exe=$(plist "$app/Contents/Info.plist" CFBundleExecutable)
  for f in "$app"/Contents/MacOS/* "$app"/Contents/Helpers/* ; do
    if [ -f "$f" ] && [ -x "$f" ] && [ "$(basename "$f")" != "$exe" ]; then report "$f" exe; fi
  done
fi
enc=$(plist "$(info "$app")" ITSAppUsesNonExemptEncryption)
echo "ITSAppUsesNonExemptEncryption: ${enc:-not set (export compliance is asked for each build in App Store Connect)}"
if [ "$enc" = true ] && [ -z "$(plist "$(info "$app")" ITSEncryptionExportComplianceCode)" ]; then warn "true without ITSEncryptionExportComplianceCode: the upload is rejected"; fi
echo; [ $problems -eq 0 ] && echo "no problems found" || { echo "$problems problem(s)"; exit 1; }
