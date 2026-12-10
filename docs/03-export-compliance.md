# 03 Export compliance: encryption, France, China

Every build answers one question: does the app use encryption that is not exempt under US export rules? The answer
is either set in `Info.plist` or given in App Store Connect for each build.

## Pick the right answer first

| The app uses... | Exempt? | `ITSAppUsesNonExemptEncryption` |
|---|---|---|
| Only HTTPS through Apple's APIs (URLSession, WebKit), or no encryption at all | Yes | `NO`: no questions per build |
| Encryption only for authentication, or only to protect copyright | Yes | `NO` |
| Its own encryption of user data, its own TLS stack (rustls, OpenSSL, BoringSSL), end-to-end messaging, a VPN, SQLCipher or libsodium | **No** | leave it out, or `YES` with a code (below) |

An app that bundles its own crypto library to protect user data is **not** exempt, even with standard algorithms
(AES, ChaCha20-Poly1305, X25519, TLS 1.3). Setting `NO` for such an app states something untrue on every build. The
honest options are:

1. **Leave the key out** and answer the questionnaire for each build. It takes about 30 seconds per build:
   TestFlight > the build > Missing Compliance > Manage. Nothing else is needed for most countries.
2. **`YES` together with `ITSEncryptionExportComplianceCode`.** The code exists only after documents were uploaded
   and approved in App Store Connect (App Information > App Encryption Documentation). **`YES` without a code makes
   the upload fail.** If the questionnaire ends with "you don't need to upload any documents", there is no code,
   and option 1 is the only honest one.

App Store Connect itself suggests marking the app as "not using encryption" in `Info.plist` once the questionnaire
says no documents are needed. That suggestion is about convenience, not accuracy. It does not make the encryption
exempt.

## The questionnaire, for standard algorithms

| Question | Answer for an app with its own standard crypto |
|---|---|
| Does your app use encryption? | Yes |
| Does it qualify for any of the exemptions (Category 5, Part 2)? | No |
| What type of encryption algorithms does your app implement? | **Standard encryption algorithms instead of, or in addition to, using or accessing the encryption within Apple's operating system** |
| Is your app going to be available on the App Store in France? | No, unless you have the French declaration (below) |

App Store Connect may ask for a short **description of the app's purpose** before documents can be uploaded. It is
limited to **300 characters**. Name the purpose and the algorithms:

> Syncs a user's clipboard and passwords between the user's own devices, peer to peer. Data is encrypted at rest
> and in transit with standard algorithms (TLS 1.3, XChaCha20-Poly1305, Argon2).

## France

France requires a declaration to ANSSI for software with non-exempt encryption. If you answer "available in
France: Yes", App Store Connect asks for the **French encryption declaration approval form**. Without one:

- answer "No";
- **untick France** in Pricing and Availability > Availability. The answer and the country list are separate
  settings. Answering "No" alone does not remove France.

## China mainland

There are two separate requirements. Both show up under App Information > China mainland compliance:

1. **Security assessment** (National Internet Security Management Service Platform). It is for apps that offer
   end-to-end encrypted **instant messaging** or **AI-generated content**. A sync tool or password manager has
   neither, so the answer is No.
2. **ICP filing number** from MIIT. Apple's pages say only that "some apps" need one and do not define which. In
   practice a filing is made by a company in China or through a local agent, which is not realistic for an
   individual developer abroad. That part comes from general knowledge, not from Apple's pages: confirm it with
   Apple Developer Support if the China storefront matters.

According to Apple's compliance page, an app that fails China verification is still released everywhere else and
simply stays off the China storefront. Unticking China mainland in Availability skips the step altogether. Apple
also states that existing apps in China must complete these declarations by **31 January 2027** to stay
available there.

## The US side

Apple does not file anything with the US government for you. Under the US Export Administration Regulations, a
mass-market app with non-exempt standard encryption is usually covered by License Exception ENC. That usually
means an **annual self-classification report** to BIS (and the ENC encryption request coordinator), due by
1 February for the previous calendar year. It is a one-line CSV per product. Whether it applies depends on the
classification, so confirm it with BIS or an export adviser. This guide did not file one.

## Record the decision

Write the choice down next to the code: which key is set, why, and which countries are excluded. The next person to
touch `Info.plist` will otherwise "fix" it to `NO`. A one-line comment in `project.yml` or `Info.plist` and an entry
in the security notes are enough.
