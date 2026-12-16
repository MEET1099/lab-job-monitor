"""Reads LinkedIn job-alert emails over IMAP (Gmail app password) and returns vacancies.

Needs env GMAIL_USER and GMAIL_APP_PASSWORD. Without them it returns nothing.
"""
import email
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


def fetch_linkedin_mail(days=3):
    user, pw = os.environ.get("GMAIL_USER"), os.environ.get("GMAIL_APP_PASSWORD")
    if not user or not pw:
        return []
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%d-%b-%Y")
    found = {}
    try:
        box = imaplib.IMAP4_SSL("imap.gmail.com")
        box.login(user, pw)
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
