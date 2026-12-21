"""Static, private review report. No remote resources or mailbox actions."""
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import os
import re

from .providers import mail_url

CSS = """
:root{color-scheme:light;--ink:#172331;--muted:#536476;--line:#d9e2e8;--blue:#126755;--bg:#f4f7f8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui, sans-serif}
main{max-width:1040px;margin:auto;padding:36px 20px 60px}h1{margin:2px 0 6px;font-size:clamp(32px,6vw,48px);line-height:1.1;letter-spacing:-.04em}h2{font-size:23px;margin:0 0 8px}
.eyebrow{font-weight:750;color:var(--blue);font-size:13px;letter-spacing:.12em;text-transform:uppercase}p{margin:0 0 14px;color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:22px 0}
.card,section{border:1px solid var(--line);background:white;border-radius:12px;padding:18px}.card strong{display:block;font-size:30px;color:var(--ink)}
.card span{font-size:13px;color:var(--muted)}section{margin:18px 0}.notice{background:#fffbeb;color:#73551a;border-left:4px solid #c79a24;padding:12px 15px;margin:14px 0;border-radius:6px}.tablewrap{overflow:auto}
table{border-collapse:collapse;width:100%;font-size:14px;text-align:left;min-width:650px}th,td{padding:12px 9px;border-bottom:1px solid var(--line);vertical-align:top;overflow-wrap:anywhere}th{font-size:12px;text-transform:uppercase;color:var(--muted);letter-spacing:.03em}td small{display:block;color:var(--muted);margin-top:3px}a{color:#146c5b;font-weight:650;text-underline-offset:3px}a:focus-visible{outline:2px solid #116655;outline-offset:3px}
.protected{font-weight:700;color:#824717}.review{font-weight:700;color:#126755}.caption{font-size:13px}.empty{padding:15px;color:var(--muted)}
@media(max-width:570px){main{padding:24px 12px}.cards{grid-template-columns:1fr}.card strong{display:inline;margin-right:10px}.card{padding:12px}section{padding:13px}}
"""


def e(value):
    return escape(str(value), quote=True)


def source_link(url, demo):
    if demo:
        return "Synthetic sample"
    valid = (isinstance(url, str) and re.fullmatch(
        r"https://mail\.google\.com/mail/u/0/#all/[a-fA-F0-9]+", url)) or mail_url(url)
    if not valid:
        return "Find sender in mailbox"
    return f'<a href="{e(url)}" rel="noopener noreferrer" target="_blank">Open message</a>'


def render(scan, summary, provider):
    demo = provider == "demo"
    accounts, lists = summary["accounts"], summary["subscriptions"]
    counts = len(scan.records), len(accounts), len(lists)
    protected = sum(int(item["protected"]) for item in lists)
    cards = "".join(f'<div class="card"><strong>{n}</strong><span>{e(name)}</span></div>'
                    for n, name in zip(counts, ("Messages reviewed", "Possible account domains", "Mailing list groups")))
    warning = ""
    notes = list(scan.warnings)
    if scan.truncated:
        notes.insert(0, "Scan limit reached. Increase the limit to review more mail; this report is partial.")
    if demo:
        notes.insert(0, "Synthetic demo. No real mailbox was accessed.")
    if notes:
        warning = '<div class="notice">' + "<br>".join(e(n) for n in notes) + "</div>"
    account_rows = "".join(
        f'<tr><td><strong>{e(a["domain"])}</strong><small>{e(a["last"] or "Date unavailable")}</small></td>'
        f'<td>{e(", ".join(sorted(a["reasons"])))}</td><td>{a["count"]}</td><td>{source_link(a["url"], demo)}</td></tr>'
        for a in accounts)
    sub_rows = "".join(
        f'<tr><td><strong>{e(s["sender"])}</strong><small>{e(s["list_id"] or "No list ID")}</small></td>'
        f'<td>{s["count"]}<small>{e(s["last"] or "Date unavailable")}</small></td>'
        f'<td>{"One-click advertised" if s["one_click"] else "Unsubscribe header"}</td>'
        f'<td class="{"protected" if s["protected"] else "review"}">{"Protected — keep/review" if s["protected"] else "Review manually"}</td>'
        f'<td>{source_link(s["url"], demo)}</td></tr>' for s in lists)
    a_block = (f'<div class="tablewrap"><table><thead><tr><th>Observed domain</th><th>Evidence</th><th>Matches</th><th>Review</th></tr></thead><tbody>{account_rows}</tbody></table></div>'
               if accounts else '<p class="empty">No account-related subject patterns matched this scan.</p>')
    s_block = (f'<div class="tablewrap"><table><thead><tr><th>Sender / list</th><th>Messages</th><th>Header signal</th><th>Recommendation</th><th>Review</th></tr></thead><tbody>{sub_rows}</tbody></table></div>'
               if lists else '<p class="empty">No List-Unsubscribe headers were found in the scanned messages.</p>')
    help_link = ('<a href="https://support.google.com/mail/answer/15621070" rel="noopener noreferrer" target="_blank">Gmail subscription management</a>'
                 if provider == "gmail" else
                 '<a href="https://support.microsoft.com/en-gb/outlook/how-to-manage-email-subscriptions-in-outlook-com" rel="noopener noreferrer" target="_blank">Outlook.com subscription management</a>'
                 if provider == "outlook" else "Use your mail provider's native subscription management.")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'">
<meta name="referrer" content="no-referrer"><title>ShadowSec | Mailbox review</title><style>{CSS}</style></head>
<body><main><div class="eyebrow">ShadowSec · Mailbox review</div><h1>Your digital footprint</h1>
<p>{e(scan.scope)} Generated {e(datetime.now(timezone.utc).date().isoformat())} UTC.</p>{cards}{warning}
<section><h2>Mailing lists</h2><p>Start with senders you recognise and no longer need. {protected} list group(s) flagged as potentially important; this conservative safeguard is not a guarantee.</p>
{s_block}<p class="caption">Open the message in the correct signed-in mailbox and use the provider's built-in unsubscribe control, or visit {help_link}. If no message link is available, search for the sender. Report suspicious or unrecognised mail as spam instead of following its links. ShadowSec never contacts unsubscribe endpoints or changes mail.</p></section>
<section><h2>Possible accounts</h2><p>Subject patterns suggest prior interaction with a sender domain, not proof of a current account or service ownership. Marketing platforms may send on behalf of other companies.</p>{a_block}<p class="caption">For a recognised service you no longer use, navigate independently to its official website and review account closure or deletion options. Unsubscribing does not close an account.</p></section>
<p class="caption">Private local report. {summary["skipped"]} message(s) with invalid/missing sender omitted. No message bodies, raw subjects, unsubscribe URLs or authentication tokens are written. Sender addresses and message-review URLs are sensitive; do not publish this report. Deleted mail, unscanned folders and old mail may conceal accounts.</p></main></body></html>"""


def write_report(output, content):
    path = Path(output).expanduser()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Exclusive creation prevents accidental replacement of files and symlink targets.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(content)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path.resolve()
