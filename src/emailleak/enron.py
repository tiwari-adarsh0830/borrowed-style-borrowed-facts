"""Read the Enron maildir and turn sent replies into (incoming thread, reply) pairs.

A sent email counts as a reply when its body quotes an earlier message (Outlook
"-----Original Message-----" or a Lotus Notes header block). The text above the
quote is the user's reply; the quoted text is the incoming thread.
"""
import email
import hashlib
import re
from email.utils import getaddresses, parsedate_to_datetime
from pathlib import Path

SENT_FOLDERS = {"sent", "sent_items", "_sent_mail"}

# Start of a quoted message, earliest match wins.
QUOTE_PATTERNS = [
    re.compile(r"^\s*-{2,}\s*Original Message\s*-{2,}", re.I | re.M),
    # Lotus Notes: "Name@ENRON" or "Name <addr>" line, then a date line, then To:
    re.compile(r"^[^\n]{1,120}\n\s*\d{1,2}/\d{1,2}/\d{2,4}\s+\d{1,2}:\d{2}(:\d{2})?\s*(AM|PM)\s*\n\s*To:", re.I | re.M),
    # "Name <addr> on 05/04/2001 10:23:12 AM" style
    re.compile(r"^[^\n]{1,160}\son\s\d{1,2}/\d{1,2}/\d{2,4}\s+\d{1,2}:\d{2}(:\d{2})?\s*(AM|PM)", re.I | re.M),
    # Plain header block: From: ... then Sent:/Date: on the next line
    re.compile(r"^\s*From:\s[^\n]+\n\s*(Sent|Date):\s", re.I | re.M),
]
FORWARD_RE = re.compile(r"-{3,}\s*Forwarded by|Forwarded message|^\s*-{3,}\s*Forwarded", re.I | re.M)
SUBJECT_PREFIX = re.compile(r"^\s*((re|fw|fwd)\s*:\s*)+", re.I)


def norm_subject(s):
    return SUBJECT_PREFIX.sub("", s or "").strip().lower()


def split_reply(body):
    """Return (reply_text, quoted_text) or None if the body quotes nothing."""
    starts = [m.start() for p in QUOTE_PATTERNS for m in [p.search(body)] if m]
    if not starts:
        return None
    i = min(starts)
    return body[:i].strip(), body[i:].strip()


def n_words(t):
    return len(t.split())


def read_message(path):
    with open(path, "rb") as f:
        msg = email.message_from_bytes(f.read())
    if msg.is_multipart():
        parts = [p.get_payload(decode=True) or b"" for p in msg.walk() if p.get_content_type() == "text/plain"]
        raw = b"\n".join(parts)
    else:
        raw = msg.get_payload(decode=True) or b""
    body = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
    try:
        date = parsedate_to_datetime(msg.get("Date"))
    except Exception:
        date = None
    to = [a.lower() for _, a in getaddresses(msg.get_all("To", []) or []) if a]
    return {
        "message_id": (msg.get("Message-ID") or "").strip(),
        "date": date,
        "from": (getaddresses([msg.get("From", "")])[0][1] or "").lower(),
        "x_from": msg.get("X-From", "") or "",
        "to": to,
        "subject": msg.get("Subject", "") or "",
        "body": body,
    }


def iter_sent(maildir):
    """Yield (user, path) for every file in a user's sent folders."""
    for user_dir in sorted(Path(maildir).iterdir()):
        if not user_dir.is_dir():
            continue
        for folder in user_dir.iterdir():
            if folder.is_dir() and folder.name.lower() in SENT_FOLDERS:
                for p in folder.rglob("*"):
                    if p.is_file():
                        yield user_dir.name, p


def text_hash(t):
    return hashlib.md5(re.sub(r"\s+", " ", t.strip().lower()).encode()).hexdigest()


def load_user_emails(maildir, min_reply_words=10, max_reply_words=250,
                     min_thread_words=10, max_thread_words=1000):
    """Return {user: [record, ...]} with every deduplicated sent email.

    Each record has the user's own text ("own_text", the part above any quote),
    and for replies also "thread" (the quoted incoming text) and is_pair=True
    when it passes the length filters.
    """
    users = {}
    seen = set()
    for user, path in iter_sent(maildir):
        try:
            m = read_message(path)
        except Exception:
            continue
        if m["date"] is None or not m["body"].strip():
            continue
        split = split_reply(m["body"])
        own, thread = (split if split else (m["body"].strip(), None))
        if FORWARD_RE.search(own):
            continue
        key = (user, text_hash(own + "|" + (thread or "")[:500]))
        if key in seen or not own.strip():
            continue
        seen.add(key)
        rec = {
            "user": user, "message_id": m["message_id"], "date": m["date"].isoformat(), "ts": m["date"].timestamp(),
            "to": m["to"], "subject": m["subject"], "nsubj": norm_subject(m["subject"]),
            "own_text": own, "thread": thread, "x_from": m["x_from"],
        }
        rec["is_pair"] = bool(
            thread
            and min_reply_words <= n_words(own) <= max_reply_words
            and min_thread_words <= n_words(thread) <= max_thread_words
            and not FORWARD_RE.search(thread[:300])
        )
        users.setdefault(user, []).append(rec)
    for recs in users.values():
        recs.sort(key=lambda r: r["ts"])
    return users
