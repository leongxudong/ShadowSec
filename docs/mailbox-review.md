# ShadowSec mailbox review

A free, local tool for personal inbox hygiene and digital footprint review. It is independent of the private public-profile monitoring engine. The code is under the repository's Apache-2.0 license. No paid AI, hosted service, ShadowSec account or subscription is needed. Google and Microsoft accounts, authorisation, provider quotas and applicable organisation policies still apply.

## 1. Try it without connecting an account

Install Python 3.11–3.13 (3.12 is the primary target), then clone or download ShadowSec and open a terminal in the repository:

```bash
python -m mailbox_review demo --open
```

This generates a local HTML report using six fictional messages. It makes no network request. On some Linux systems the Python executable is named `python3`; on Windows it may be `py`.

## 2. Install authentication SDKs (only for real mail)

From the repository directory:

```bash
python -m venv .venv
```

Activate on macOS/Linux: `source .venv/bin/activate`. On Windows PowerShell: `.\.venv\Scripts\Activate.ps1`. If execution policy blocks activation, use `.\.venv\Scripts\python.exe` in place of `python` in the commands below; no global policy change is required.

```bash
python -m pip install -r requirements-mailbox.txt
```

### Gmail

One-time Google OAuth registration is needed. Use **your own** client, not a shared client ID, password or copied access token.

1. In [Google Cloud Console](https://console.cloud.google.com/), create or select a project and enable the **Gmail API**.
2. Configure Google Auth Platform (OAuth consent screen). Choose the audience appropriate for your own account, and add your Gmail address as an allowed test user if the app is in testing mode. Add the read-only Gmail scope `https://www.googleapis.com/auth/gmail.readonly`. This is a restricted Google scope; personal testing and organisation-admin rules may apply.
3. Create an OAuth client of type **Desktop app**. Download its JSON to a private location outside the checked-out repository. Do not commit it or upload it to ShadowSec.
4. Run the command and complete Google sign-in in your normal system browser. Confirm only the requested read-only permission and your intended mailbox.

```bash
python -m mailbox_review gmail --google-client /path/to/desktop-client.json --days 365 --limit 1000 --open
```

Use quotes around Windows or space-containing paths. Google may show a test-app consent screen for your own registration; organisational policies may prohibit this. Do not circumvent a policy or give consent to an application you did not create.

The scanner queries recent received/archived messages, excludes spam/trash and sent/drafts, and fetches only designated metadata headers. Use a smaller range for a first test. It does not change labels, delete, mark read or send mail. Each run asks for authorisation again; no refresh token is saved.

Official documentation: [Gmail API list](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list), [metadata retrieval](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get), [desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app).

### Outlook / Hotmail / Microsoft 365

Use an Entra app registration that you own. Access to an Entra tenant and permission to register applications are prerequisites. A work/school tenant can require admin consent or block the app; this tool will not bypass it. No subscription to ShadowSec, Azure compute or paid Graph service is required.

1. In [Microsoft Entra admin center](https://entra.microsoft.com/), create an app registration. Choose **Accounts in any organizational directory and personal Microsoft accounts** if you want both personal Outlook.com and work/school accounts.
2. Under Authentication, add a **Mobile and desktop applications** platform with redirect URI `http://localhost`. Enable public client flows. Do not create a client secret.
3. Under API permissions, add Microsoft Graph **delegated** `Mail.Read` (not application permission, Mail.ReadWrite or Mail.Send). Remove other permissions you do not need. Copy the **Application (client) ID**.
4. Run the command and use your normal browser to select the intended mailbox.

```bash
python -m mailbox_review outlook --microsoft-client-id YOUR-APPLICATION-ID --days 365 --limit 1000 --open
```

Outlook scans the well-known Inbox and Archive folders (not custom subfolders, Sent, Deleted or Junk). It requests message metadata and Internet headers, not message bodies. It reports missing Archive folders and missing Internet headers. The limit applies per folder. No email is modified, sent or deleted, no password is collected, and no tokens are stored on disk.

Official documentation: [desktop registration](https://learn.microsoft.com/entra/identity-platform/scenario-desktop-app-registration), [Graph message list](https://learn.microsoft.com/graph/api/user-list-messages), [Graph headers](https://learn.microsoft.com/graph/api/message-get).

## 3. Review and reduce exposure

The report identifies **candidate** account domains from account-related subject patterns and observed mailing-list senders from `List-Unsubscribe` headers. It groups subscriptions by exact sender and available list ID; it does not inspect bodies, probe websites' registration endpoints, infer whether an account is still active, or guarantee a complete inventory. A message can be forged, a domain can be a shared mailing vendor, and a header can be missing or spoofed. Increasing the range and limit improves coverage but does not recover deleted messages.

- **Review a list**: open the source message in the currently signed-in mailbox (for Gmail, select the scanned account if you have multiple logins). If the message link is unavailable, search for the sender. Verify that it is a legitimate list you recognise. Use Gmail's or Outlook's built-in unsubscribe control; review and confirm the action there.
- **Manage many lists**: Gmail **More → Manage subscriptions** (availability varies); Outlook.com **Settings → Mail → Subscriptions**. See [Gmail help](https://support.google.com/mail/answer/15621070) and [Outlook help](https://support.microsoft.com/en-gb/outlook/how-to-manage-email-subscriptions-in-outlook-com). These native features are free for supported accounts. Outlook work/school variants may differ.
- **Protected lists**: banking, payment, password/security, verification, government and other sensitive subject/domain signals are flagged for conservative review. Rules are imperfect; never rely on them as a guarantee. Suspicious spam should be reported using your mail provider, not unsubscribed via third-party links.
- **Possible account**: use the evidence to independently navigate to the service's official website. Check if the account still exists; if unwanted, review the site's closure or data deletion process. Unsubscribing from messages is not the same as closing an account.

**Deliberate boundary:** no automated unsubscribe network requests, no recipient token exposure, no email deletion/archiving/sending and no bulk account deletion. All changes are done explicitly in the provider or independently verified website. This is safer than calling arbitrary URLs embedded in emails, which can track you or lead to malicious destinations.

## Privacy and troubleshooting

The default output is a new dated HTML file in `~/.shadowsec/` (on Windows your user profile). `--output PATH` selects a new file; an existing file is never overwritten. Treat the report as sensitive because it includes sender identities, dates and provider message links. No raw subjects, message bodies, unsubscribe URLs or OAuth tokens are persisted in the report or printed. The HTML uses no remote resources or scripts. On Unix the file is created with mode 0600; on Windows it inherits the directory ACL. Delete reports you no longer need and do not publish them or sync them to shared folders.

The implementation requests broad **read-only** scopes because Google query and metadata access and Microsoft header retrieval require them; ShadowSec itself limits requests to headers/selected properties, not message bodies. SDK tokens live only in process memory. You may revoke grants in your Google or Microsoft account afterwards. Do not use this module against somebody else's mailbox without explicit consent.

If sign-in fails, check app type, allowed accounts, scopes, redirect URI and tenant policies. The tool stops rather than producing misleading partial reports on API failures. Transient 429/5xx responses are retried within a limit. Scan caps and missing headers/folders are explicitly indicated. Internet access is required for real sign-in and API requests; corporate proxy environments may need their own supported networking setup.

## Validation and acceptance

```bash
python -m unittest discover -s tests -v
```

CI exercises realistic synthetic Gmail and Microsoft Graph request/response contracts including pagination, metadata selection, rate limiting, unsafe pagination links, Outlook header fallback, protected sender flags, privacy and local HTML generation, plus OAuth SDK integration without signing into an account. CI uploads an entirely synthetic report. **This is not an authenticated real-mailbox test.** A provider account owner must complete the real consent flow before claiming a live integration test.

To verify with your own account:
1. Subscribe a test mailbox to a legitimate test mailing list and send a confirmation/welcome message from a test service. Do not use a production or sensitive mailbox as a test fixture.
2. Run the matching provider command using your own registration; check the report shows the expected sender and account signal.
3. Open the source message; manually confirm unsubscribe via the provider; verify the sender confirms removal. Do not claim success from an advertised header alone.
4. Repeat for Gmail and Outlook independently. Keep any real evidence private (do not upload mailbox reports or tokens to GitHub). Confirm the source messages remain and no mail was deleted or sent by ShadowSec.
