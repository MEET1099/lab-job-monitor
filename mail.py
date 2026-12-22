"""Reads Gmail over IMAP (app password): LinkedIn job alerts, and the confirmations and rejections of your applications.

Needs env GMAIL_USER and GMAIL_APP_PASSWORD. Without them it returns nothing.
"""
import email
import email.utils
import imaplib
import os
import re
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header

SENDERS = ["jobs-noreply@linkedin.com", "jobalerts-noreply@linkedin.com"]
VIEW = re.compile(r"(?:Ver anuncio de empleo|View job)\s*:\s*(https://www\.linkedin\.com/comm/jobs/view/(\d+))", re.I)


def parse_alert(text):
    """Blocks look like: title / company / location / 'Ver anuncio de empleo: <url>'."""
    lines = [l.strip() for l in text.replace("\r", "").split("\n")]
    out = []
    for i, l in enumerate(lines):
        m = VIEW.search(l)
        if not m or i < 3:
            continue
        loc, company, title = lines[i - 1], lines[i - 2], lines[i - 3]
        if not title or title.startswith("---") or title.startswith("http"):
            continue
        out.append({"id": m.group(2), "title": title, "company": company, "loc": loc,
                    "url": f"https://www.linkedin.com/jobs/view/{m.group(2)}"})
    return out


def _body(msg):
    parts = msg.walk() if msg.is_multipart() else [msg]
    for p in parts:
        if p.get_content_type() == "text/plain":
            return p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", "replace")
    return ""


def _open():
    """Logged-in Gmail IMAP box, or None without Gmail secrets. App passwords are shown with spaces; Gmail wants them without."""
    user, pw = (os.environ.get("GMAIL_USER") or "").strip(), (os.environ.get("GMAIL_APP_PASSWORD") or "").replace(" ", "").strip()
    if not user or not pw:
        return None
    box = imaplib.IMAP4_SSL("imap.gmail.com")
    box.login(user, pw)
    return box


def fetch_linkedin_mail(days=3):
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%d-%b-%Y")
    found = {}
    try:
        box = _open()
        if not box:
            return []
        box.select("INBOX", readonly=True)
        for sender in SENDERS:
            _, data = box.search(None, f'(FROM "{sender}" SINCE {since})')
            for num in (data[0] or b"").split():
                _, raw = box.fetch(num, "(RFC822)")
                msg = email.message_from_bytes(raw[0][1])
                subj = str(make_header(decode_header(msg.get("Subject", ""))))
                for j in parse_alert(_body(msg)):
                    j["subject"] = subj
                    found[j["id"]] = j
        box.logout()
    except Exception as e:
        import sys
        print(f"[warn] gmail: {e}", file=sys.stderr)
    return list(found.values())


APP_QUERY = ('newer_than:1y -from:linkedin.com {subject:application subject:applying subject:solicitud subject:postulación '
             '"thank you for applying" "thank you for your application"}')
APP_SUBJECT = [re.compile(p, re.I) for p in (
    r"application to \d+ (.+?) \((?:open|closed)\)",
    r"position of (.+?)(?: [-–] \d+)?$",
    r"postulación a (.+?)$",
    r"application (?:at \w+ as|for) (.+?)$",
)]
APP_BODY = [re.compile(p, re.I) for p in (
    r"(?:applying|applied) (?:to|for) (?:the |our )?(?:position of )?(.+?)(?:\s*\bR-\d+)?\s*(?:position\b| and for your| at [A-Z]|\.)",
    r"application (?:to|for) (?:the position of )?(.+?)(?: - req \d+|\.)",
    r"interest in the (.+?) position",
    r"para el puesto (.+?)\.",
    r"postulación a (.+?) y,",
)]
APP_NO = re.compile(r"not (?:to )?mov(?:e|ing) forward|other candidates|position (?:is|has been) filled|no longer reviewing|"
                    r"cancelled the|no avanzaremos|otros candidatos|cuidadosa consideración|after carefully reviewing", re.I)


def parse_application(subject, body):
    """One confirmation or rejection email -> {'title', 'status'} or None. Pure, so it can be checked on saved emails."""
    body = re.sub(r"\s+", " ", body)[:1200]
    tries = [(APP_SUBJECT[0], subject)] + [(rx, body) for rx in APP_BODY] + [(rx, subject) for rx in APP_SUBJECT[1:]]
    for rx, part in tries:
        m = rx.search(part)
        if m and 4 < len(m.group(1).strip()) < 140:
            title = re.sub(r"\s*[-–]\s*(?:req\s*)?[\w-]*\d{5,}\s*$", "", m.group(1).strip(), flags=re.I)
            return {"title": title.strip(' .,"'), "status": "rejected" if APP_NO.search(subject + " " + body) else "applied"}
    return None


def fetch_applications():
    """Your application emails from the last year: [{'title', 'status', 'date', 'who'}]. Empty without Gmail secrets."""
    out = []
    try:
        box = _open()
        if not box:
            return []
        _, boxes = box.list()
        every = next((re.search(rb'"([^"]+)"$', b).group(1).decode() for b in boxes if b"\\All" in b), "INBOX")
        box.select(f'"{every}"', readonly=True)
        box.literal = APP_QUERY.encode("utf-8")
        _, data = box.search("UTF-8", "X-GM-RAW")
        for num in (data[0] or b"").split():
            _, raw = box.fetch(num, "(RFC822)")
            msg = email.message_from_bytes(raw[0][1])
            subj = str(make_header(decode_header(msg.get("Subject", ""))))
            body = _body(msg) or re.sub(r"<[^>]+>", " ", _html(msg))
            a = parse_application(subj, body)
            if a:
                a["date"] = email.utils.parsedate_to_datetime(msg.get("Date")).date().isoformat()
                a["who"] = (msg.get("From", "") + " " + subj + " " + body[:800]).lower()
                out.append(a)
        box.logout()
    except Exception as e:
        import sys
        print(f"[warn] gmail applications: {e}", file=sys.stderr)
    return out


def _html(msg):
    parts = msg.walk() if msg.is_multipart() else [msg]
    for p in parts:
        if p.get_content_type() == "text/html":
            return p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", "replace")
    return ""
