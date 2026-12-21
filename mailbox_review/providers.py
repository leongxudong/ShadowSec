"""Read-only providers. Credentials remain in memory; no mailbox mutations."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode, urlsplit, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.error import HTTPError, URLError

GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me"
GRAPH = "https://graph.microsoft.com/v1.0/me"
GOOGLE_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
MS_SCOPE = "https://graph.microsoft.com/Mail.Read"
HEADER_NAMES = ["From", "Subject", "List-ID", "List-Unsubscribe", "List-Unsubscribe-Post"]


class ReviewError(Exception):
    """Safe-to-display failure without tokens, raw URLs, or mailbox content."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def trusted_url(url, base):
    try:
        actual, allowed = urlsplit(url), urlsplit(base)
        return (actual.scheme == "https" and actual.netloc == allowed.netloc
                and (actual.path == allowed.path or actual.path.startswith(allowed.path + "/"))
                and not actual.fragment and not actual.username and not actual.password)
    except (ValueError, AttributeError):
        return False


class ReadAPI:
    def __init__(self, base, token, opener=None, sleep=time.sleep):
        self.base = base
        self.token = token
        self.opener = opener or build_opener(ProxyHandler({}), NoRedirect())
        self.sleep = sleep

    def get(self, path, params=None, missing_ok=False):
        url = path if path.startswith("https://") else self.base + path
        if not trusted_url(url, self.base):
            raise ReviewError("Provider returned an unexpected API URL; stopped to protect the token.")
        if params:
            url += "?" + urlencode(params, doseq=True)
        for attempt in range(4):
            req = Request(url, headers={"Authorization": "Bearer " + self.token,
                                        "Accept": "application/json"}, method="GET")
            try:
                with self.opener.open(req, timeout=30) as response:
                    data = response.read(16 * 1024 * 1024 + 1)
                    if len(data) > 16 * 1024 * 1024:
                        raise ReviewError("Provider returned an unexpectedly large response.")
                    result = json.loads(data)
                    if not isinstance(result, dict):
                        raise ReviewError("Provider returned an unexpected response.")
                    return result
            except HTTPError as e:
                status = e.code
                if status == 404 and missing_ok:
                    return None
                if status in (429, 500, 502, 503, 504) and attempt < 3:
                    try:
                        wait = int(e.headers.get("Retry-After", ""))
                    except (TypeError, ValueError):
                        wait = 2 ** attempt
                    if wait > 60:
                        raise ReviewError("Provider requested a longer retry delay. Try again later.") from None
                    self.sleep(max(1, wait))
                    continue
                if status in (401, 403):
                    raise ReviewError(f"Provider denied read access (HTTP {status}). Check authorization and consent.") from None
                raise ReviewError(f"Provider request failed (HTTP {status}); no report was saved.") from None
            except (URLError, TimeoutError, OSError, ValueError):
                raise ReviewError("Provider connection or response failed; no report was saved.") from None
        raise ReviewError("Provider retries exhausted.")


@dataclass(frozen=True)
class Message:
    sender: str
    subject: str
    date: str
    list_id: str
    list_header: bool
    one_click: bool
    source_url: str


@dataclass
class Scan:
    records: list
    warnings: list
    scope: str
    truncated: bool


def headers(values):
    result = {}
    for item in values or []:
        if isinstance(item, dict):
            name, value = item.get("name"), item.get("value")
            if isinstance(name, str) and isinstance(value, str):
                result.setdefault(name.lower(), value[:8192])
    return result


def mail_url(url):
    """Only official Outlook URLs, never arbitrary mail-supplied hyperlinks."""
    try:
        p = urlsplit(url)
        allowed = {"outlook.live.com", "outlook.office.com", "outlook.office365.com", "outlook.cloud.microsoft"}
        if p.scheme == "https" and p.netloc in allowed and not p.username and not p.password:
            return url
    except (TypeError, ValueError):
        pass
    return ""


def make_message(h, date, url, sender="", subject=""):
    # Never retain List-Unsubscribe's token-bearing URL or mailto address.
    has_list = bool(h.get("list-unsubscribe", "").strip())
    one_click = has_list and "list-unsubscribe=one-click" in h.get("list-unsubscribe-post", "").lower()
    return Message(sender or h.get("from", ""), subject or h.get("subject", ""),
                   date, h.get("list-id", ""), has_list, one_click, url)


def gmail_scan(api, days, limit):
    # Only server-side metadata, never body, snippet, attachment or raw formats.
    records, warnings, seen = [], [], set()
    page, tokens = None, set()
    scanned = 0
    truncated = False
    while scanned < limit:
        params = {"q": f"newer_than:{days}d -in:sent -in:drafts",
                  "includeSpamTrash": "false", "maxResults": min(100, limit - scanned),
                  "fields": "nextPageToken,messages(id)"}
        if page:
            params["pageToken"] = page
        result = api.get("/messages", params)
        for item in result.get("messages", []):
            mid = item.get("id")
            if not isinstance(mid, str) or not re.fullmatch(r"[a-fA-F0-9]+", mid) or mid in seen:
                continue
            if scanned >= limit:
                truncated = True
                break
            seen.add(mid)
            scanned += 1
            msg = api.get("/messages/" + quote(mid, safe=""), {
                "format": "metadata", "metadataHeaders": HEADER_NAMES,
                "fields": "id,threadId,internalDate,labelIds,payload(headers)"}, missing_ok=True)
            if msg is None:
                warnings.append("A message disappeared during the scan; skipped.")
                continue
            if set(msg.get("labelIds", [])) & {"SENT", "DRAFT", "SPAM", "TRASH"}:
                continue
            h = headers(msg.get("payload", {}).get("headers"))
            try:
                date = datetime.fromtimestamp(int(msg["internalDate"]) / 1000, timezone.utc).date().isoformat()
            except (ValueError, TypeError, KeyError, OverflowError, OSError):
                date = ""
            # Gmail thread URL works in the signed-in browser; check the selected account.
            thread = msg.get("threadId", mid)
            link = "https://mail.google.com/mail/u/0/#all/" + thread if isinstance(thread, str) and re.fullmatch(r"[a-fA-F0-9]+", thread) else ""
            records.append(make_message(h, date, link))
        page = result.get("nextPageToken")
        if not page:
            break
        if scanned >= limit:
            truncated = True
            break
        if page in tokens:
            raise ReviewError("Provider repeated a page token; stopped to avoid an incomplete report.")
        tokens.add(page)
    return Scan(records, sorted(set(warnings)), f"Gmail: received/archived mail, last {days} days; up to {limit} message IDs.", truncated)


GRAPH_FIELDS = "id,from,subject,receivedDateTime,internetMessageHeaders,webLink"


def outlook_scan(api, days, limit):
    records, warnings, seen = [], [], set()
    truncated = False
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds").replace("+00:00", "Z")
    # Well-known Inbox and Archive folders, not Deleted Items, Junk, Drafts or Sent.
    for folder in ("inbox", "archive"):
        count, pages = 0, set()
        path = f"/mailFolders/{folder}/messages"
        params = {"$select": GRAPH_FIELDS, "$top": min(50, limit),
                  "$filter": f"receivedDateTime ge {since}",
                  "$orderby": "receivedDateTime desc"}
        while count < limit:
            result = api.get(path, params, missing_ok=(folder == "archive" and count == 0))
            if result is None:
                warnings.append("Outlook Archive folder unavailable; Inbox was scanned.")
                break
            for item in result.get("value", []):
                mid = item.get("id")
                if not isinstance(mid, str) or not mid or mid in seen:
                    continue
                if count >= limit:
                    truncated = True
                    break
                count += 1
                seen.add(mid)
                if "internetMessageHeaders" not in item or item["internetMessageHeaders"] is None:
                    detail = api.get("/messages/" + quote(mid, safe=""), {"$select": GRAPH_FIELDS}, missing_ok=True)
                    if detail is None:
                        warnings.append("A message disappeared during the scan; skipped.")
                        continue
                    item = detail
                if "internetMessageHeaders" not in item or item["internetMessageHeaders"] is None:
                    warnings.append("Some Outlook messages had no Internet headers; subscription coverage is incomplete.")
                h = headers(item.get("internetMessageHeaders"))
                address = (item.get("from") or {}).get("emailAddress", {}).get("address", "")
                date = item.get("receivedDateTime", "")
                date = date[:10] if isinstance(date, str) else ""
                records.append(make_message(h, date, mail_url(item.get("webLink", "")),
                                            sender=address, subject=item.get("subject", "")))
            next_link = result.get("@odata.nextLink")
            if not next_link:
                break
            if count >= limit:
                truncated = True
                break
            if not isinstance(next_link, str) or not trusted_url(next_link, api.base) or next_link in pages:
                raise ReviewError("Provider returned an unsafe or repeated page URL.")
            pages.add(next_link)
            path, params = next_link, None
    return Scan(records, sorted(set(warnings)), f"Outlook: Inbox and Archive only, last {days} days; up to {limit} messages per folder.", truncated)


def google_token(client_file):
    # Reject arbitrary OAuth endpoints in imported client JSON.
    from google_auth_oauthlib.flow import InstalledAppFlow
    with open(client_file, encoding="utf-8") as file:
        config = json.load(file)
    installed = config.get("installed", {})
    if (installed.get("auth_uri") != "https://accounts.google.com/o/oauth2/auth"
            and installed.get("auth_uri") != "https://accounts.google.com/o/oauth2/v2/auth"):
        raise ReviewError("Use a Google-generated Desktop OAuth JSON file.")
    if installed.get("token_uri") != "https://oauth2.googleapis.com/token":
        raise ReviewError("Unexpected Google OAuth token endpoint.")
    flow = InstalledAppFlow.from_client_config({"installed": installed},
                                               scopes=[GOOGLE_SCOPE], autogenerate_code_verifier=True)
    creds = flow.run_local_server(host="127.0.0.1", port=0, open_browser=True,
                                  timeout_seconds=180, access_type="online",
                                  authorization_prompt_message="Open the Google sign-in URL in your browser: {url}")
    return creds.token


def outlook_token(client_id):
    import msal
    if not re.fullmatch(r"[a-fA-F0-9-]{36}", client_id):
        raise ReviewError("Provide the Application (client) ID from your Entra app registration.")
    app = msal.PublicClientApplication(client_id, authority="https://login.microsoftonline.com/common",
                                       exclude_scopes=["offline_access"])
    result = app.acquire_token_interactive(scopes=[MS_SCOPE], prompt="select_account",
                                           timeout=180)
    if not result.get("access_token"):
        raise ReviewError("Microsoft sign-in or consent failed. Check the app registration and account policy.")
    return result["access_token"]
