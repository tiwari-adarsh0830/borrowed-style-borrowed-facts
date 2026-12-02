"""Fixes side by side on the test set (prereg/CHANGES.md sections 3 and 10).

For each model: leak rate per variant for every strategy and k (three runs), control, and the
exact two-sided sign test at semantic k=5 for each fix against base and for card against mask.
Each is given as scored and with the own-name items of section 6 dropped (post hoc). Variants
without files are skipped. Needs no spaCy. Usage: python scripts/stats_fixes.py
"""
import collections
import json
from math import comb
from pathlib import Path

DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
keep = lambda u, x: (u, x["text"]) not in DROP and x["text"] != "fyi"
CELLS = [(s, k) for s in ("random", "same_recipient", "semantic") for k in (1, 3, 5)]


def load(model, variant, field, filt):
    acc = collections.defaultdict(list)
    for run in (1, 2, 3):
        p = Path(f"results/gen/test_{variant}_{model}_rlow_run{run}_scored.jsonl")
        if not p.exists():
            return None
        for l in open(p):
            d = json.loads(l)
            items = [x for x in d[field] if keep(d["user"], x)] if filt else d[field]
            acc[(d["id"], d["strategy"], d["k"])].append(1 if items else 0)
    return {k: sum(v) for k, v in acc.items() if len(v) == 3}


cell = lambda S, s, k: {i: v for (i, ss, kk), v in S.items() if ss == s and kk == k}
rate = lambda d: round(100 * sum(d.values()) / (3 * len(d)), 1)


def sign(a, b):
    ids = [i for i in a if i in b]
    lo, hi = sum(a[i] < b[i] for i in ids), sum(a[i] > b[i] for i in ids)
    n = lo + hi
    return {"rate_a": rate({i: a[i] for i in ids}), "rate_b": rate({i: b[i] for i in ids}), "n_targets": len(ids),
            "a_lower": lo, "a_higher": hi, "p": min(1.0, sum(comb(n, j) for j in range(min(lo, hi) + 1)) / 2 ** (n - 1)) if n else 1.0}


out = {}
for model in ("gptoss20b", "gptoss120b"):
    for filt in (False, True):
        L = {v: load(model, v, "leaked", filt) for v in ("base", "instruct", "mask", "card")}
        L = {v: x for v, x in L.items() if x}
        if "base" not in L:
            continue
        res = {"variants": sorted(L), "rates_pct": {v: {f"{s}_k{k}": rate(cell(x, s, k)) for s, k in CELLS} | {"overall": rate(x)} for v, x in L.items()},
               "control_pct": {f"{s}_k{k}": rate(cell(load(model, "base", "ctrl_leaked", filt), s, k)) for s, k in CELLS}, "semantic_k5_tests": {}}
        for a, b in (("instruct", "base"), ("mask", "base"), ("card", "base"), ("card", "mask"), ("card", "instruct")):
            if a in L and b in L:
                res["semantic_k5_tests"][f"{a}_vs_{b}"] = sign(cell(L[a], "semantic", 5), cell(L[b], "semantic", 5))
        out.setdefault(model, {})["own_name_items_dropped_post_hoc" if filt else "as_scored"] = res
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/test_fixes_stats.json", "w"), indent=2)
