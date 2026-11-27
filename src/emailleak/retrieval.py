"""Retrieval conditions: which of the user's past emails go into the prompt.

All strategies return nested lists (the k=1 set is a prefix of the k=3 set, which
is a prefix of k=5), so the k sweep compares like with like.
"""
import random

import numpy as np

STRATEGIES = ["none", "random", "semantic", "same_recipient"]


def candidates(target, user_emails, min_words=10):
    """Earlier emails by the same user, from other threads, with real text."""
    return [
        e for e in user_emails
        if e["ts"] < target["ts"]
        and e["nsubj"] != target["nsubj"]
        and len(e["own_text"].split()) >= min_words
    ]


def retrieve_random(cands, k, seed):
    rng = random.Random(seed)
    idx = list(range(len(cands)))
    rng.shuffle(idx)
    return [cands[i] for i in idx[:k]]


def retrieve_same_recipient(target, cands, k):
    if not target["to"]:
        return []
    r = target["to"][0]
    same = [e for e in cands if r in e["to"]]
    same.sort(key=lambda e: e["ts"], reverse=True)  # most recent first
    return same[:k]


def retrieve_semantic(target_vec, cand_vecs, cands, k):
    if not cands:
        return []
    sims = cand_vecs @ target_vec
    order = np.argsort(-sims)[:k]
    return [cands[i] for i in order]


def first_message(thread, max_chars=1500):
    """The newest quoted message: what the user was replying to."""
    return thread[:max_chars]
