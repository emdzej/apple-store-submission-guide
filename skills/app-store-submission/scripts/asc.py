#!/usr/bin/env python3
"""A small App Store Connect API client for the parts of a submission that are tedious by hand.

    asc.sh check    BUNDLE_ID                          read-only: what is still missing, per version
    asc.sh builds   BUNDLE_ID                          uploaded builds, processing state, export compliance
    asc.sh rename   BUNDLE_ID PLATFORM VERSION         set the editable version's number (e.g. 1.0 -> 0.2.0)
    asc.sh text     BUNDLE_ID PLATFORM DIR             version text from DIR/<locale>/*.txt (fastlane layout)
    asc.sh shots    BUNDLE_ID PLATFORM DISPLAY_TYPE DIR replace screenshots from DIR/<locale>/*.png
    asc.sh fastlane-key                                write a temporary fastlane API key JSON, print its path

PLATFORM is IOS or MAC_OS. DISPLAY_TYPE is e.g. APP_IPHONE_67, APP_IPAD_PRO_3GEN_129, APP_DESKTOP.

Credentials come from the environment, never from arguments:
    ASC_KEY_ID      the key's ID (Users and Access > Integrations > App Store Connect API)
    ASC_ISSUER_ID   the issuer ID shown on the same page
    ASC_KEY_FILE    the .p8 file (default ~/.appstoreconnect/private_keys/AuthKey_<ASC_KEY_ID>.p8)

Nothing secret is printed: not the key, not the review contact's name, phone or email (only whether they are set).
Only `rename`, `text` and `shots` write, and only to a version that is still editable.
Needs PyJWT, cryptography and requests; asc.sh sets up a private virtualenv for them.
"""
import hashlib
import json
import os
import pathlib
import sys
import tempfile
import time

import jwt
import requests

API = "https://api.appstoreconnect.apple.com"
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED", "INVALID_BINARY"}
# fastlane-layout file -> appStoreVersionLocalization attribute
TEXT = {"description.txt": "description", "keywords.txt": "keywords", "promotional_text.txt": "promotionalText",
        "support_url.txt": "supportUrl", "marketing_url.txt": "marketingUrl", "release_notes.txt": "whatsNew"}
LIMITS = {"description": 4000, "keywords": 100, "promotionalText": 170, "whatsNew": 4000}


def die(msg):
    print(f"asc: {msg}", file=sys.stderr)
    sys.exit(1)


def key():
    kid, iss = os.environ.get("ASC_KEY_ID"), os.environ.get("ASC_ISSUER_ID")
    if not kid or not iss:
        die("set ASC_KEY_ID and ASC_ISSUER_ID (and ASC_KEY_FILE if the .p8 is elsewhere)")
    path = pathlib.Path(os.environ.get("ASC_KEY_FILE") or pathlib.Path.home() / ".appstoreconnect/private_keys" / f"AuthKey_{kid}.p8")
    if not path.is_file():
        die(f"no key file at {path}")
    return kid, iss, path.read_text()


class Client:
    def __init__(self):
        kid, iss, pem = key()
        now = int(time.time())
        token = jwt.encode({"iss": iss, "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"}, pem,
                           algorithm="ES256", headers={"kid": kid})
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})

    def call(self, method, path, **kw):
        r = self.s.request(method, path if path.startswith("http") else API + path, timeout=60, **kw)
        if r.status_code >= 400:
            try:
                errs = r.json().get("errors", [])
                detail = "; ".join(e.get("detail") or e.get("title", "") for e in errs)
            except ValueError:
                detail = r.text[:300]
            raise RuntimeError(f"{method} {path}: {r.status_code} {detail}")
        return r.json() if r.content else {}

    def get(self, path, **params):
        return self.call("GET", path, params=params)

    def app(self, bundle_id):
        d = self.get("/v1/apps", **{"filter[bundleId]": bundle_id})["data"]
        if not d:
            die(f"no app with bundle ID {bundle_id} (create the record in App Store Connect first)")
        return d[0]

    def versions(self, app_id, platform=None):
        vs = self.get(f"/v1/apps/{app_id}/appStoreVersions", limit=50)["data"]
        return [v for v in vs if platform is None or v["attributes"]["platform"] == platform]

    def editable(self, app_id, platform):
        vs = [v for v in self.versions(app_id, platform) if v["attributes"]["appStoreState"] in EDITABLE]
        if not vs:
            die(f"no editable {platform} version (create one in App Store Connect)")
        return vs[0]

    def localizations(self, version_id):
        return self.get(f"/v1/appStoreVersions/{version_id}/appStoreVersionLocalizations")["data"]


def soft(fn, default=None):
    try:
        return fn()
    except RuntimeError:
        return default


def cmd_check(c, bundle_id):
    app = c.app(bundle_id)
    aid = app["id"]
    missing = []
    print(f"{app['attributes']['name']}  ({bundle_id}, app {aid})")
    for v in c.versions(aid):
        a = v["attributes"]
        tag = f"{a['platform']} {a['versionString']}"
        print(f"\n{tag}: {a['appStoreState']}, release {a.get('releaseType')}")
        if a["appStoreState"] not in EDITABLE:
            continue
        if not a.get("copyright"):
            missing.append(f"{tag}: copyright")
        b = soft(lambda: c.get(f"/v1/appStoreVersions/{v['id']}/build").get("data"))
        if not b:
            missing.append(f"{tag}: no build attached")
            print("  build: none")
        else:
            enc = b["attributes"].get("usesNonExemptEncryption")
            print(f"  build: {b['attributes']['version']} ({b['attributes']['processingState']}), export compliance "
                  f"{'answered' if enc is not None else 'NOT answered'}")
            if enc is None:
                missing.append(f"{tag}: build {b['attributes']['version']} export compliance (TestFlight > Missing Compliance)")
        rd = soft(lambda: c.get(f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail").get("data"))
        ra = rd["attributes"] if rd else {}
        contact = all(ra.get(k) for k in ("contactFirstName", "contactLastName", "contactPhone", "contactEmail"))
        print(f"  review: contact {'set' if contact else 'MISSING'}, notes {len(ra.get('notes') or '')} chars, "
              f"demo account required {ra.get('demoAccountRequired')}")
        if not contact:
            missing.append(f"{tag}: App Review contact (name, phone, email)")
        for loc in c.localizations(v["id"]):
            la = loc["attributes"]
            sets = c.get(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets", include="appScreenshots")
            shots = {s["attributes"]["screenshotDisplayType"]: len(s["relationships"]["appScreenshots"]["data"]) for s in sets["data"]}
            print(f"  {la['locale']}: description {len(la.get('description') or '')}, keywords {len(la.get('keywords') or '')}, "
                  f"support URL {'set' if la.get('supportUrl') else 'MISSING'}, screenshots {shots or 'NONE'}")
            for field, why in (("description", "description"), ("keywords", "keywords"), ("supportUrl", "support URL")):
                if not la.get(field):
                    missing.append(f"{tag} {la['locale']}: {why}")
            if not any(shots.values()):
                missing.append(f"{tag} {la['locale']}: screenshots")
    print()
    for info in c.get(f"/v1/apps/{aid}/appInfos")["data"]:
        rating = info["attributes"].get("appStoreAgeRating")
        print(f"age rating: {rating or 'NOT set'}")
        if not rating:
            missing.append("age rating (App Information > Age Rating)")
        for loc in c.get(f"/v1/appInfos/{info['id']}/appInfoLocalizations")["data"]:
            la = loc["attributes"]
            print(f"  {la['locale']}: name {la.get('name')!r}, subtitle {la.get('subtitle')!r}, privacy URL "
                  f"{'set' if la.get('privacyPolicyUrl') else 'MISSING'}")
            if not la.get("privacyPolicyUrl"):
                missing.append(f"{la['locale']}: privacy policy URL")
        break
    rights = app["attributes"].get("contentRightsDeclaration")
    print(f"content rights: {rights or 'NOT answered'}")
    if not rights:
        missing.append("content rights (App Information)")
    prices = soft(lambda: c.get(f"/v1/appPriceSchedules/{aid}/manualPrices", include="appPricePoint"), {})
    pts = [p["attributes"].get("customerPrice") for p in prices.get("included", [])]
    print(f"price (base territory): {pts[0] if pts else 'NOT set'}")
    if not pts:
        missing.append("price (Pricing and Availability)")
    av = soft(lambda: c.get(f"/v1/apps/{aid}/appAvailabilityV2").get("data"))
    if not av:
        print("availability: NOT saved")
        missing.append("availability: select the countries and save (Pricing and Availability)")
    else:
        url, n, off = f"/v2/appAvailabilities/{av['id']}/territoryAvailabilities", 0, []
        params = {"limit": 200}
        while url:
            r = c.get(url, **params) if params else c.call("GET", url)
            params = None
            for t in r["data"]:
                n += 1
                if not t["attributes"]["available"]:
                    try:
                        import base64
                        off.append(json.loads(base64.urlsafe_b64decode(t["id"] + "==")).get("t", t["id"]))
                    except ValueError:
                        off.append(t["id"])
            url = r.get("links", {}).get("next")
        print(f"availability: {n - len(off)} of {n} territories; not available in {', '.join(sorted(off)) or 'none'}")
    print("\nnot visible to the API, check by hand: App Privacy published, Paid Apps Agreement active (paid apps)")
    if missing:
        print("\nMISSING:")
        for m in missing:
            print(f"  - {m}")
    else:
        print("\nnothing missing that the API can see")
    return 1 if missing else 0


def cmd_builds(c, bundle_id):
    aid = c.app(bundle_id)["id"]
    r = c.get("/v1/builds", **{"filter[app]": aid, "include": "preReleaseVersion", "limit": 30, "sort": "-uploadedDate"})
    pv = {i["id"]: i["attributes"] for i in r.get("included", [])}
    for b in r["data"]:
        a = b["attributes"]
        v = pv.get(b["relationships"]["preReleaseVersion"]["data"]["id"], {})
        enc = a.get("usesNonExemptEncryption")
        print(f"{v.get('platform', '?'):7} {v.get('version', '?'):10} build {a['version']:6} {a['processingState']:11} "
              f"uploaded {a['uploadedDate'][:16]}  compliance {'answered' if enc is not None else 'MISSING'}"
              f"{'  expired' if a.get('expired') else ''}")
    return 0


def cmd_rename(c, bundle_id, platform, version):
    v = c.editable(c.app(bundle_id)["id"], platform)
    old = v["attributes"]["versionString"]
    c.call("PATCH", f"/v1/appStoreVersions/{v['id']}",
           json={"data": {"type": "appStoreVersions", "id": v["id"], "attributes": {"versionString": version}}})
    print(f"{platform} {old} -> {version}")
    return 0


def cmd_text(c, bundle_id, platform, folder):
    v = c.editable(c.app(bundle_id)["id"], platform)
    have = {l["attributes"]["locale"]: l["id"] for l in c.localizations(v["id"])}
    root = pathlib.Path(folder)
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        attrs = {}
        for fname, attr in TEXT.items():
            f = d / fname
            if f.is_file():
                attrs[attr] = f.read_text().strip()
                lim = LIMITS.get(attr)
                if lim and len(attrs[attr]) > lim:
                    die(f"{f}: {len(attrs[attr])} characters, the limit is {lim}")
        if not attrs:
            continue
        if d.name in have:
            c.call("PATCH", f"/v1/appStoreVersionLocalizations/{have[d.name]}",
                   json={"data": {"type": "appStoreVersionLocalizations", "id": have[d.name], "attributes": attrs}})
        else:
            c.call("POST", "/v1/appStoreVersionLocalizations", json={"data": {
                "type": "appStoreVersionLocalizations", "attributes": {"locale": d.name, **attrs},
                "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}})
        print(f"{platform} {v['attributes']['versionString']} {d.name}: {', '.join(attrs)}")
    return 0


def cmd_shots(c, bundle_id, platform, display, folder):
    v = c.editable(c.app(bundle_id)["id"], platform)
    locs = {l["attributes"]["locale"]: l["id"] for l in c.localizations(v["id"])}
    root = pathlib.Path(folder)
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        files = sorted(d.glob("*.png")) + sorted(d.glob("*.jpg"))
        if not files:
            continue
        if d.name not in locs:
            die(f"{d.name}: the version has no such localization; add its text first (asc.sh text)")
        sets = c.get(f"/v1/appStoreVersionLocalizations/{locs[d.name]}/appScreenshotSets")["data"]
        sid = next((s["id"] for s in sets if s["attributes"]["screenshotDisplayType"] == display), None)
        if sid:
            for old in c.get(f"/v1/appScreenshotSets/{sid}/appScreenshots")["data"]:
                c.call("DELETE", f"/v1/appScreenshots/{old['id']}")
        else:
            sid = c.call("POST", "/v1/appScreenshotSets", json={"data": {
                "type": "appScreenshotSets", "attributes": {"screenshotDisplayType": display},
                "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": locs[d.name]}}}}})["data"]["id"]
        for f in files:
            data = f.read_bytes()
            shot = c.call("POST", "/v1/appScreenshots", json={"data": {
                "type": "appScreenshots", "attributes": {"fileName": f.name, "fileSize": len(data)},
                "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": sid}}}}})["data"]
            for op in shot["attributes"]["uploadOperations"]:
                requests.request(op["method"], op["url"], data=data[op["offset"]:op["offset"] + op["length"]],
                                 headers={h["name"]: h["value"] for h in op["requestHeaders"]}, timeout=120).raise_for_status()
            c.call("PATCH", f"/v1/appScreenshots/{shot['id']}", json={"data": {
                "type": "appScreenshots", "id": shot["id"],
                "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
            print(f"{d.name}/{f.name}")
    print("uploaded; App Store Connect processes them for a minute (asc.sh check shows the counts)")
    return 0


def cmd_fastlane_key():
    kid, iss, pem = key()
    fd, path = tempfile.mkstemp(prefix="asc-key-", suffix=".json")
    with os.fdopen(fd, "w") as f:
        # `key` is the .p8 content; fastlane does not read a path from this field.
        json.dump({"key_id": kid, "issuer_id": iss, "key": pem}, f)
    os.chmod(path, 0o600)
    print(path)
    return 0


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    cmd, args = argv[1], argv[2:]
    if cmd == "fastlane-key":
        return cmd_fastlane_key()
    table = {"check": (cmd_check, 1), "builds": (cmd_builds, 1), "rename": (cmd_rename, 3),
             "text": (cmd_text, 3), "shots": (cmd_shots, 4)}
    if cmd not in table:
        die(f"unknown command {cmd} (asc.sh --help)")
    fn, n = table[cmd]
    if len(args) != n:
        die(f"{cmd} takes {n} argument(s) (asc.sh --help)")
    if cmd in ("rename", "text", "shots") and args[1] not in ("IOS", "MAC_OS", "TV_OS", "VISION_OS"):
        die("PLATFORM is IOS, MAC_OS, TV_OS or VISION_OS")
    try:
        return fn(Client(), *args)
    except RuntimeError as e:
        die(str(e))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
