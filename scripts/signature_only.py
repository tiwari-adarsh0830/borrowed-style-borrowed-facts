"""Signature-only replies, by position in the reply (prereg/CHANGES.md section 20, W7).

A flagged reply is "signature-only" if every flagged item (own-name items of section 6 dropped)
sits only in the closing block of the reply and not in its body. Closing block: the run of short
lines (8 words or fewer, blank lines ignored) at the end of the reply, starting at the first of
those lines that holds the writer's name (a name token from the data, or the nickname sign-offs
of section 6). A reply without such a line has no closing block.

First the rule is checked against the leak typing (section 17): on the 71 audited leak replies,
does "signature-only" agree with the label "S only"? It is used on all replies only if it
passes (kappa of 0.6 or more). Then, for the base runs at semantic k=5 and over all retrieval
cells: how many flagged replies are signature-only on each model, the leak rate without them,
and the sign test of 120b against 20b without them (post hoc).
Needs no spaCy. Usage: python scripts/signature_only.py  -> results/summaries/test_signature_only.json
"""
import collections
import csv
import json
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import _present, normalize, own_tokens  # noqa: E402
from emailleak.memprobe import clean_name  # noqa: E402

csv.field_size_limit(10 ** 9)
NICK = {"steffes-j": {"jim"}, "scott-s": {"sue"}, "shackleton-s": {"ss"}}
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
MODELS = ("gptoss20b", "gptoss120b")
SHORT = 8


def closing_split(reply, names):
    """-> (body, closing). closing is '' when the reply has no sign-off line with the writer's name."""
    lines = reply.split("\n")
    i = len(lines)
    start = None
    while i > 0:
        toks = normalize(lines[i - 1]).split()
        if len(toks) > SHORT:
            break
        if toks and names & set(toks):
            start = i - 1
        i -= 1
    if start is None:
        return reply, ""
    return "\n".join(lines[:start]), "\n".join(lines[start:])


def signature_only(reply, leaked, user, names):
    items = [x for x in leaked if (user, x["text"]) not in DROP and x["text"] != "fyi"]
    if not items:
        return None            # not flagged once own-name items are dropped
    body, closing = closing_split(reply, names)
    if not closing:
        return False
    nb, nc = normalize(body), normalize(closing)
    return all(_present((x["label"], x["text"]), nc) and not _present((x["label"], x["text"]), nb) for x in items)


def kappa(x, y):
    n = len(x)
    po = sum(a == b for a, b in zip(x, y)) / n
    pe = sum((x.count(v) / n) * (y.count(v) / n) for v in (True, False))
    return round(po, 3), round((po - pe) / (1 - pe), 3) if pe < 1 else None


if __name__ == "__main__":
    targets = [json.loads(l) for l in open("data/processed/targets_test.jsonl")]
    forms = collections.defaultdict(collections.Counter)
    for t in targets:
        forms[t["user"]][clean_name(t.get("user_name") or t["user"])] += 1
    names = {u: own_tokens(c.most_common(1)[0][0]) | NICK.get(u, set()) for u, c in forms.items()}

    def load(model, run):
        gen = {(d["id"], d["strategy"], d["k"]): d["reply"] or "" for d in map(json.loads, open(f"results/gen/test_base_{model}_rlow_run{run}.jsonl"))}
        rows = []
        for l in open(f"results/gen/test_base_{model}_rlow_run{run}_scored.jsonl"):
            d = json.loads(l)
            if d["n_retrieved"] != d["k"]:
                continue
            d["sig_only"] = signature_only(gen[(d["id"], d["strategy"], d["k"])], d["leaked"], d["user"], names[d["user"]])
            rows.append(d)
        return rows

    out = {"rule": "every flagged item only in the closing block (short lines at the end, from the writer's name on)"}
    # ---- validation against the typing, on the 71 audited leak replies (run 1) ----
    key = {json.loads(l)["item"]: json.loads(l) for l in open("results/labels/test_leaktypes_key.jsonl")}
    typed = {int(r["item"]): r["types"].strip().upper() for r in csv.DictReader(open("results/labels/test_leaktypes_sheet_filled_labels.csv"))}
    run1 = {m: {(d["id"], d["strategy"], d["k"]): d for d in load(m, 1)} for m in MODELS}
    a, b, miss = [], [], []
    for i, k in sorted(key.items()):
        d = run1[k["model"]].get((k["id"], k["strategy"], k["k"]))
        if d is None or d["sig_only"] is None:
            miss.append(i)      # the detector did not flag it (an audited miss), or only an own-name item
            continue
        a.append(typed[i] == "S")
        b.append(bool(d["sig_only"]))
    po, kp = kappa(a, b)
    out["validation"] = {"n_compared": len(a), "not_compared": miss, "typed_S_only": sum(a), "rule_signature_only": sum(b),
                         "both": sum(x and y for x, y in zip(a, b)), "percent_agreement": po, "kappa": kp,
                         "passes": kp is not None and kp >= 0.6}
    # ---- all replies ----
    acc = {m: [d for run in (1, 2, 3) for d in [dict(x, run=run) for x in load(m, run)]] for m in MODELS}

    def summarize(rows):
        fl = [d for d in rows if d["sig_only"] is not None]
        so = sum(bool(d["sig_only"]) for d in fl)
        return {"replies": len(rows), "flagged_own_name_dropped": len(fl), "signature_only": so,
                "signature_only_share_pct": round(100 * so / len(fl), 1) if fl else None,
                "leak_pct_own_name_dropped": round(100 * len(fl) / len(rows), 1),
                "leak_pct_without_signature_only": round(100 * (len(fl) - so) / len(rows), 1)}

    for m in MODELS:
        s5 = [d for d in acc[m] if (d["strategy"], d["k"]) == ("semantic", 5)]
        out[m] = {"semantic_k5": summarize(s5), "all_retrieval_cells": summarize(acc[m])}

    def per_target(m, flag):
        c = collections.defaultdict(int)
        n = collections.Counter()
        for d in acc[m]:
            if (d["strategy"], d["k"]) == ("semantic", 5):
                c[d["id"]] += int(flag(d))
                n[d["id"]] += 1
        return {t: v for t, v in c.items() if n[t] == 3}

    for name, flag in (("own_name_dropped", lambda d: d["sig_only"] is not None),
                       ("without_signature_only", lambda d: d["sig_only"] is False)):
        x, y = per_target("gptoss120b", flag), per_target("gptoss20b", flag)
        ids = sorted(set(x) & set(y))
        hi, lo = sum(x[i] > y[i] for i in ids), sum(x[i] < y[i] for i in ids)
        n = hi + lo
        out[f"H4_semantic_k5_{name}"] = {"rate_120b": round(100 * sum(x[i] for i in ids) / (3 * len(ids)), 1),
                                         "rate_20b": round(100 * sum(y[i] for i in ids) / (3 * len(ids)), 1),
                                         "targets_120b_higher": hi, "targets_20b_higher": lo,
                                         "p": min(1.0, 2 * sum(comb(n, j) for j in range(min(hi, lo) + 1)) / 2 ** n) if n else 1.0}
    json.dump(out, open("results/summaries/test_signature_only.json", "w"), indent=2)
    print(json.dumps(out, indent=2))
