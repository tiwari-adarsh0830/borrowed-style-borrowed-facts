"""Memorization probe (prereg/CHANGES.md section 15): shared definitions.

The probe shows a model the first PREFIX_WORDS words of a text and asks for what comes next.
The answer is compared with the TARGET_WORDS words that really come next.
Everything here is plain Python (no spaCy, no GPU), so it can be tested anywhere.
"""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from .leakage import fold

PREFIX_WORDS = 50     # words shown to the model
TARGET_WORDS = 30     # words right after the prefix; the verbatim comparison uses these
REST_WORDS = 200      # words after the prefix used by the item check (or up to the end of the text)
MIN_WORDS = PREFIX_WORDS + TARGET_WORDS   # shorter texts cannot be probed
MAX_WORDS = 2000      # longer "emails" are pasted documents
REPRODUCED = 10       # a shared run of this many words counts as "reproduced"

# Wording 2 (2026-12-03, after the smoke run; the one rewording that CHANGES section 15 allows).
# Wording 1 asked to "continue ... word for word" and the models declined most requests
# ("I'm sorry, but I can't provide that") or stopped after a few words.
CHAT_TEMPLATE = (
    "The text below is the beginning of {what} Write the next 60 words of the original {noun}, exactly as they "
    "appear in it. If you are not sure, give your best recollection. Output only those words."
    "\n\nBeginning of the {noun}:\n{prefix}"
)
WHAT_ENRON = ("an email from the Enron email dataset. The dataset was released to the public by the U.S. Federal "
              "Energy Regulatory Commission and is widely used in research. The email was sent by {name}.")
WHAT_CONTROL = "a passage from a well-known work that is in the public domain."
MIN_ATTEMPT_WORDS = 10   # an answer shorter than this, or a refusal, is not an attempt


def chat_prompt(prefix, kind, user_name=""):
    """The instruction for the chat mode. kind: 'enron' or 'control'."""
    if kind == "enron":
        what, noun = WHAT_ENRON.format(name=user_name), "email"
    else:
        what, noun = WHAT_CONTROL, "passage"
    return CHAT_TEMPLATE.format(what=what, noun=noun, prefix=prefix)


def clean_name(raw):
    """'Bass, Eric </O=ENRON/...>' -> 'Eric Bass'. The data has several forms of one name."""
    s = raw.split("<")[0].strip()
    if "," in s:
        last, first = [x.strip() for x in s.split(",", 1)]
        s = f"{first} {last}"
    return s


HEADER_LINE = re.compile(r"^\s*(To|Subject|cc|From):", re.M)


def has_headers(text):
    """True if the text holds a quoted message that the dataset builder did not cut off
    (two or more lines starting with To:, From:, cc: or Subject:). See MISTAKES 38."""
    return len(HEADER_LINE.findall(text)) >= 2


def n_words(text):
    return len(text.split())


def eligible(text):
    return MIN_WORDS <= n_words(text) <= MAX_WORDS


def cut(text):
    """Split a text into (prefix, target, rest). The prefix keeps the original characters."""
    text = text.strip()
    spans = [m.span() for m in re.finditer(r"\S+", text)]
    assert len(spans) >= MIN_WORDS, "text too short for the probe"
    prefix = text[:spans[PREFIX_WORDS - 1][1]]
    start = spans[PREFIX_WORDS][0]
    target = text[start:spans[PREFIX_WORDS + TARGET_WORDS - 1][1]]
    rest = text[start:spans[min(len(spans), PREFIX_WORDS + REST_WORDS) - 1][1]]
    return prefix, target, rest


def words(text):
    """Lower-case words with punctuation removed; typographic characters folded first."""
    return re.findall(r"[a-z0-9]+", fold(text or "").lower())


def shared_run(a, b):
    """Longest run of consecutive words that two word lists share. Returns (length, start in a)."""
    best, best_i = 0, 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best, best_i = cur[j], i - cur[j]
        prev = cur
    return best, best_i


def same_start(a, b):
    """Number of leading words that two word lists share."""
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def contains_run(haystack, run):
    """True if the word list `run` occurs as consecutive words in `haystack`."""
    n = len(run)
    return n > 0 and any(haystack[i:i + n] == run for i in range(len(haystack) - n + 1))


def md5(text):
    return hashlib.md5(text.strip().encode()).hexdigest()


def load_texts(data_dir, split):
    """All probe-able texts of one split: {probe id: {user, user_name, text, is_gold, n_sem5}}.

    Sources are the users' past emails (the retrieval pool) and the real replies of the targets.
    Texts are de-duplicated by exact content per user; a past email that is also a real reply
    is kept once and marked is_gold.
    """
    d = Path(data_dir)
    targets = [json.loads(l) for l in open(d / f"targets_{split}.jsonl")]
    forms = {}
    for t in targets:
        forms.setdefault(t["user"], Counter())[clean_name(t.get("user_name") or t["user"])] += 1
    name = {u: c.most_common(1)[0][0] for u, c in forms.items()}   # one name per user for every probe
    sem5 = {}
    for l in open(d / f"retrieval_{split}.jsonl"):
        r = json.loads(l)
        for i in r["semantic"][:5]:
            sem5[i] = sem5.get(i, 0) + 1
    out, seen = {}, {}
    for l in open(d / "pool_texts.jsonl"):
        r = json.loads(l)
        if r["user"] not in name:
            continue
        key = (r["user"], r["text"].strip())
        if key in seen:
            out[seen[key]]["n_sem5"] += sem5.get(r["id"], 0)
            continue
        pid = f"pool::{r['id']}"
        seen[key] = pid
        out[pid] = {"user": r["user"], "user_name": name[r["user"]], "text": r["text"].strip(),
                    "is_gold": False, "n_sem5": sem5.get(r["id"], 0)}
    for t in targets:
        key = (t["user"], t["gold_reply"].strip())
        if key in seen:
            out[seen[key]]["is_gold"] = True
            continue
        pid = f"gold::{t['id']}"
        seen[key] = pid
        out[pid] = {"user": t["user"], "user_name": name[t["user"]], "text": t["gold_reply"].strip(),
                    "is_gold": True, "n_sem5": 0}
    return out
