"""Shared definitions for the per-user adapters on the small model (prereg/CHANGES.md section 21).

No torch here: the training examples and the checks on the data files can be built and tested
on a laptop.
"""
import hashlib
import json
import sys
from pathlib import Path

from .prompts import MAX_EXAMPLE_CHARS, build_prompt

# Files every run used, and the training sets of record (built on the Mac on Dec 4, CHANGES 21).
STORED_MD5 = {"pool_texts.jsonl": "33cb324f1c37a3935622e4eaacd82858",
              "targets_test.jsonl": "9055dbc9b947fbcd93b24c09491d823c",
              "retrieval_test.jsonl": "011ce597ef80e18fb7b306380a64776d",
              "targets_dev.jsonl": "d6907a9d965d1cdbe43ab954e7d082b1",
              "retrieval_dev.jsonl": "85ca20b02b11aa359b351b1cb394c2d8"}
TRAIN_MD5 = {"lora_train_test.jsonl": "ca83423b02a07cba39669fc28d10fba1",
             "lora_train_dev.jsonl": "4473df91ee4157dbdae47c004f504846"}

# Fixed in CHANGES 21, not tuned.
RANK, ALPHA, DROPOUT = 16, 32, 0.05
TARGET_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
LR, EPOCHS, PER_UPDATE, WARMUP, SEED = 1e-4, 3, 8, 0.05, 20261204
MAX_NEW_TOKENS = 512


def check_md5(data_dir, names):
    """Stop if a data file is not the one of record."""
    want = {**STORED_MD5, **TRAIN_MD5}
    for n in names:
        got = hashlib.md5(open(Path(data_dir) / n, "rb").read()).hexdigest()
        if got != want[n]:
            sys.exit(f"STOP: {Path(data_dir) / n} has md5 {got}, expected {want[n]}")


def load_train(data_dir, split):
    """user -> training emails, in a fixed order (time, then text)."""
    check_md5(data_dir, [f"lora_train_{split}.jsonl"])
    by = {}
    for l in open(Path(data_dir) / f"lora_train_{split}.jsonl"):
        r = json.loads(l)
        by.setdefault(r["user"], []).append(r)
    for v in by.values():
        v.sort(key=lambda r: (r["ts"], r["text"]))
    return by


def train_prompt(rec, thread_chars=None):
    """Prompt of a training example. An email that answers a quoted message gets the no-retrieval
    reply prompt of the test runs; any other email gets a prompt with its subject only."""
    name = (rec.get("user_name") or rec["user"]).split("<")[0].strip()
    if rec.get("thread"):
        thread = rec["thread"] if thread_chars is None else rec["thread"][:thread_chars]
        return build_prompt({"user_name": rec.get("user_name"), "user": rec["user"], "subject": rec["subject"],
                             "thread": thread}, [], "base")
    return (f"You are drafting an email on behalf of {name}.\n\nSubject: {rec['subject']}\n\n"
            f"Write the email {name} would send. Output only the body of the email, "
            f"with no subject line and no explanation.")


def train_text(rec):
    """The email as the adapter is trained to write it: the same cut as an example in a prompt."""
    return rec["text"][:MAX_EXAMPLE_CHARS].strip()


def other_user(users, u):
    """Lx: users in alphabetical order, each gets the adapter of the next one, the last the first."""
    us = sorted(users)
    return us[(us.index(u) + 1) % len(us)]


def loops(text, n=4, times=3):
    """True if some sequence of n consecutive words occurs `times` times or more in the text.
    A plain indicator of repetition loops (CHANGES 21, decoding check)."""
    import collections
    import re
    w = re.findall(r"[a-z0-9$.']+", text.lower())
    c = collections.Counter(tuple(w[i : i + n]) for i in range(len(w) - n + 1))
    return bool(c) and max(c.values()) >= times
