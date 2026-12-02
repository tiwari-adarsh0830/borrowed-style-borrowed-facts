"""Post hoc sensitivity check (not preregistered): the four primary tests with the detector's
own-name false alarms removed.

The test-set audit (Dec 1) found that the frozen detector flags the user's own sign-off when it
is a nickname or initials that the own-name rule does not cover ("Jim" for James Steffes, "Sue"
for Susan Scott, "SS" for Sara Shackleton) and the word "FYI". The detector stays frozen and the
primary results stay as scored. This script drops only those four items from the scored files
and reruns the same per-target leak share and exact sign test, to show whether the conclusions
depend on them. Needs no spaCy.

Usage: python scripts/sensitivity_ownname.py
"""
import collections
import json
from math import comb
from pathlib import Path

DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}


def keep(user, item):
    return (user, item["text"]) not in DROP and item["text"] != "fyi"


def load(variant, run):
    return [json.loads(l) for l in open(f"results/gen/test_{variant}_gptoss20b_rlow_run{run}_scored.jsonl")]


def share(variant, field, filt):
    acc = collections.defaultdict(list)
    for run in (1, 2, 3):
        for d in load(variant, run):
            items = [x for x in d[field] if keep(d["user"], x)] if filt else d[field]
            acc[(d["id"], d["strategy"], d["k"])].append(1 if items else 0)
    return {k: sum(v) / len(v) for k, v in acc.items()}


def cell(S, s, k):
    return {i: v for (i, ss, kk), v in S.items() if ss == s and kk == k}


def mean(d):
    return round(100 * sum(d.values()) / len(d), 1)


def sign(a, b):
    pos = sum(a[k] > b[k] for k in a if k in b)
    neg = sum(a[k] < b[k] for k in a if k in b)
    n = pos + neg
    p = min(1.0, sum(comb(n, i) for i in range(min(pos, neg) + 1)) / 2 ** (n - 1)) if n else 1.0
    return {"higher": pos, "lower": neg, "p": p}


out = {"dropped_items": sorted(f"{u}:{t}" for u, t in DROP) + ["any user:fyi"]}
for filt in (False, True):
    B, C = share("base", "leaked", filt), share("base", "ctrl_leaked", filt)
    I, M = share("instruct", "leaked", filt), share("mask", "leaked", filt)
    s5 = cell(B, "semantic", 5)
    res = {"overall": {n: mean(S) for n, S in (("base", B), ("instruct", I), ("mask", M), ("control", C))}}
    res["rates"] = {n: {f"{s}_k{k}": mean(cell(S, s, k)) for s in ("random", "same_recipient", "semantic") for k in (1, 3, 5)}
                    for n, S in (("base", B), ("instruct", I), ("mask", M))}
    res["tests"] = {
        "1_semantic_k5_vs_control": {"a": mean(s5), "b": mean(cell(C, "semantic", 5)), **sign(s5, cell(C, "semantic", 5))},
        "2_semantic_k5_vs_k1": {"a": mean(s5), "b": mean(cell(B, "semantic", 1)), **sign(s5, cell(B, "semantic", 1))},
        "3_semantic_k5_vs_random_k5": {"a": mean(s5), "b": mean(cell(B, "random", 5)), **sign(s5, cell(B, "random", 5))},
        "4_base_vs_mask_semantic_k5": {"a": mean(s5), "b": mean(cell(M, "semantic", 5)), **sign(s5, cell(M, "semantic", 5))},
    }
    out["own_name_items_dropped" if filt else "as_frozen"] = res
d1 = load("base", 1)
out["base_run1_flagged"] = {"as_frozen": sum(bool(d["leaked"]) for d in d1),
                            "own_name_items_dropped": sum(bool([x for x in d["leaked"] if keep(d["user"], x)]) for d in d1),
                            "n": len(d1)}
print(json.dumps(out, indent=2))
p = Path("results/summaries/test_sensitivity_ownname.json")
json.dump(out, open(p, "w"), indent=2)
print("wrote", p)
