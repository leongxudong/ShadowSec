"""Conservative evidence classification; a candidate is not proof of registration."""
import re
from email.utils import parseaddr
from email.header import decode_header, make_header

# Protective rather than aggressive: never recommend unsubscribing from these.
PROTECTED = re.compile(r"\b(bank(?:ing)?|insurance|government|tax|invoice|receipt|payment|statement|"
                       r"password|passcode|otp|2fa|mfa|security|fraud|alert|login|sign[ -]?in|"
                       r"verification|verify|confirm(?:ation)?|account (?:access|activation)|"
                       r"appointment|medical|health|delivery|order)\b", re.I)
PROTECTED_DOMAIN = re.compile(r"(^|[.-])(gov|bank|dbs|ocbc|uob|cpf|iras|singpass|moh|hdb)([.-]|$)", re.I)
SIGNALS = [
    ("Account welcome", re.compile(r"\b(welcome to|welcome aboard|thanks for (?:registering|signing up))\b", re.I)),
    ("Account verification", re.compile(r"\b(?:verify|confirm|activate) (?:your )?(?:email(?: address)?|account|registration)\b", re.I)),
    ("Account created", re.compile(r"\b(?:account|registration) (?:has been |is )?(?:created|complete|successful)\b", re.I)),
    ("Account access notice", re.compile(r"\b(?:password reset|new sign[ -]?in|new login|account security)\b", re.I)),
]


def address_from(raw):
    if not isinstance(raw, str) or len(raw) > 1024 or any(ord(c) < 32 for c in raw):
        return "", ""
    try:
        addr = parseaddr(raw)[1]
        local, domain = addr.rsplit("@", 1)
        domain = domain.encode("idna").decode("ascii").lower()
        if not local or len(local) > 64 or not re.fullmatch(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+", local):
            return "", ""
        if not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", domain):
            return "", ""
        return local.lower() + "@" + domain, domain
    except (ValueError, UnicodeError, TypeError):
        return "", ""


def clean_subject(value):
    if not isinstance(value, str):
        return ""
    try:
        return str(make_header(decode_header(value[:1000])))
    except (ValueError, UnicodeError, LookupError, TypeError):
        return value[:1000]


def list_key(value):
    if not isinstance(value, str):
        return ""
    match = re.search(r"<([A-Za-z0-9_.@+-]{1,200})>", value)
    return match.group(1).lower() if match else ""


def day(value):
    return value if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else ""


def summarize(records):
    accounts, subscriptions, protected_senders = {}, {}, set()
    skipped = 0
    for msg in records:
        sender, domain = address_from(msg.sender)
        if not sender:
            skipped += 1
            continue
        subject, date = clean_subject(msg.subject), day(msg.date)
        protected = bool(PROTECTED.search(subject) or PROTECTED_DOMAIN.search(domain))
        if protected:
            protected_senders.add(sender)
        for reason, pattern in SIGNALS:
            if pattern.search(subject):
                item = accounts.setdefault(domain, {"domain": domain, "count": 0, "reasons": set(), "last": "", "url": ""})
                # Count per message once; store all matched reason labels, not subject text.
                item["count"] += 1
                item["reasons"].add(reason)
                if date >= item["last"]:
                    item["last"], item["url"] = date, msg.source_url
                break
        if msg.list_header:
            list_id = list_key(msg.list_id)
            key = (sender, list_id)
            item = subscriptions.setdefault(key, {"sender": sender, "domain": domain,
                      "list_id": list_id, "count": 0, "last": "", "url": "",
                      "one_click": False, "protected": False})
            item["count"] += 1
            item["protected"] |= protected
            if date >= item["last"]:
                item["last"], item["url"], item["one_click"] = date, msg.source_url, msg.one_click
    for item in subscriptions.values():
        item["protected"] |= item["sender"] in protected_senders
    return {"accounts": sorted(accounts.values(), key=lambda x: (-x["count"], x["domain"])),
            "subscriptions": sorted(subscriptions.values(), key=lambda x: (x["protected"], -x["count"], x["sender"], x["list_id"])),
            "skipped": skipped}
