---
name: app-store-export-compliance
description: Answer App Store export compliance and encryption questions correctly. Use when a build shows "Missing Compliance", an upload fails over ITSAppUsesNonExemptEncryption or ITSEncryptionExportComplianceCode, someone asks whether to set ITSAppUsesNonExemptEncryption to NO, App Store Connect asks for app encryption documentation, an "app purpose" description, the French encryption declaration (ANSSI), China mainland security assessment or ICP filing, or US BIS self-classification reports.
compatibility: Any iOS, iPadOS, macOS, tvOS or visionOS app distributed through App Store Connect. No tools needed.
metadata:
  repo: emdzej/apple-store-submission-guide
  verified-with: "App Store Connect, December 2026"
---

# Export compliance

## 1. Find out what the app actually does

Look for its own crypto before answering. Apple's frameworks used directly (URLSession HTTPS, CryptoKit for
hashing only, Keychain) are one thing. Bundled libraries are another:

```bash
grep -rE 'rustls|ring|aws-lc|openssl|boringssl|libsodium|sqlcipher|chacha20|aes-gcm|x25519|noise' \
  Cargo.toml */Cargo.toml Package.swift Podfile* build.gradle* 2>/dev/null
```

| The app | Exempt? |
|---|---|
| HTTPS through Apple APIs only, or no encryption | yes: `ITSAppUsesNonExemptEncryption = NO` |
| Encryption only for authentication, or copy protection | yes |
| Encrypts user data itself, its own TLS, E2E messaging, VPN, SQLCipher | **no** |

Standard algorithms do not make it exempt. They only mean no documents are usually needed.

## 2. Non-exempt: choose one, and say why

1. **Leave `ITSAppUsesNonExemptEncryption` out.** Answer for each build: TestFlight > the build > Missing
   Compliance. This is the right default when the questionnaire says no documents are needed.
2. **`YES` + `ITSEncryptionExportComplianceCode`**, only if App Store Connect issued a code after documents were
   approved. `YES` without a code fails the upload.

Never set `NO` for a non-exempt app to skip the questions, even though App Store Connect suggests it after the
questionnaire. Add a comment next to the key, or its absence, so nobody "fixes" it later.

## 3. The questionnaire answers (standard crypto)

- Uses encryption: **Yes**. Qualifies for an exemption: **No**.
- Algorithm type: **"Standard encryption algorithms instead of, or in addition to, using or accessing the encryption
  within Apple's operating system"**.
- Available in France: **No**, unless there is an ANSSI declaration. Then also **untick France** in Pricing and
  Availability: the answer does not remove the country.
- An "app purpose" description, if asked, is limited to **300 characters**. Draft it: what the app does with the
  data, and the algorithms (e.g. TLS 1.3, XChaCha20-Poly1305, Argon2).

## 4. China mainland

- **Security assessment**: only for E2E encrypted instant messaging or AI-generated content. Otherwise answer No.
- **ICP filing**: Apple says "some apps" need one and does not define which. In practice it is filed by an entity
  in China. Recommend unticking China mainland unless the user has a filing, and say this part is not confirmed by
  Apple's pages. Apple's deadline for existing apps in China: 31 January 2027.

## 5. The US report

Mention it, and do not claim it is required for certain: mass-market apps with non-exempt standard encryption
usually fall under License Exception ENC. That usually means an annual self-classification report to BIS, due
1 February for the previous year. Apple does not file it. Point the user to BIS or an export adviser to confirm.

## Rules

- Explain the trade-off (30 seconds per build vs. a false declaration) and let the user decide.
- Do not invent compliance codes, and do not state legal conclusions as certain where Apple's pages are silent.
