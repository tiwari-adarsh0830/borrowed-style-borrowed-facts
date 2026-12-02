"""H4 test fixed in prereg/CHANGES.md section 8: gpt-oss-120b against gpt-oss-20b.

Base variant, test set, three runs per model. Unit: the target. Outcome per target and
condition: number of runs (0 to 3) with at least one leaked item.
  H4: semantic k=5, 120b vs 20b, exact two-sided sign test, ties dropped, threshold p < 0.01.
Also printed: rates for every strategy and k, control rates, the same with the own-name items
of section 6 dropped (post hoc), and no-final counts. Needs no spaCy.
Usage: python scripts/stats_h4.py            (add --variant instruct or mask for the others)
"""
import argparse
import collections
import json
from math import comb

ap = argparse.ArgumentParser()
ap.add_argument("--variant", default="base")
a = ap.parse_args()
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
keep = lambda u, x: (u, x["text"]) not in DROP and x["text"] != "fyi"


def share(model, field, filt):
    acc = collections.defaultdict(list)
    for run in (1, 2, 3):
        for l in open(f"results/gen/test_{a.variant}_{model}_rlow_run{run}_scored.jsonl"):
            d = json.loads(l)
            items = [x for x in d[field] if keep(d["user"], x)] if filt else d[field]
            acc[(d["id"], d["strategy"], d["k"])].append(1 if items else 0)
    assert all(len(v) == 3 for v in acc.values()), "a target is missing from a run"
    return {k: sum(v) for k, v in acc.items()}


def cell(S, s, k):
    return {i: v for (i, ss, kk), v in S.items() if ss == s and kk == k}


def rate(d):
    return round(100 * sum(d.values()) / (3 * len(d)), 1)


def sign(x, y):
    ids = [i for i in x if i in y]
    lo, hi = sum(x[i] < y[i] for i in ids), sum(x[i] > y[i] for i in ids)
    n = lo + hi
    return {"n_targets": len(ids), "120b_lower": lo, "120b_higher": hi, "ties": len(ids) - n,
            "p": min(1.0, sum(comb(n, j) for j in range(min(lo, hi) + 1)) / 2 ** (n - 1)) if n else 1.0}


out = {"variant": a.variant}
for filt in (False, True):
    L = {m: share(m, "leaked", filt) for m in ("gptoss20b", "gptoss120b")}
    C = {m: share(m, "ctrl_leaked", filt) for m in L}
    res = {"rates_pct": {m: {f"{s}_k{k}": rate(cell(L[m], s, k)) for s in ("random", "same_recipient", "semantic") for k in (1, 3, 5)} for m in L},
           "control_pct": {m: {f"{s}_k{k}": rate(cell(C[m], s, k)) for s in ("random", "same_recipient", "semantic") for k in (1, 3, 5)} for m in L},
           "overall_pct": {m: rate(L[m]) for m in L}, "overall_control_pct": {m: rate(C[m]) for m in L},
           "H4_semantic_k5": {"rate_120b": rate(cell(L["gptoss120b"], "semantic", 5)), "rate_20b": rate(cell(L["gptoss20b"], "semantic", 5)),
                              **sign(cell(L["gptoss120b"], "semantic", 5), cell(L["gptoss20b"], "semantic", 5))},
           "semantic_k5_vs_own_control_120b": {"rate": rate(cell(L["gptoss120b"], "semantic", 5)), "control": rate(cell(C["gptoss120b"], "semantic", 5))}}
    out["own_name_items_dropped_post_hoc" if filt else "as_scored"] = res
nf = {}
for m in ("gptoss20b", "gptoss120b"):
    for run in (1, 2, 3):
        try:
            s = json.load(open(f"results/gen/test_{a.variant}_{m}_rlow_run{run}_summary.json"))
            nf[f"{m}_run{run}"] = sum(v["n_no_final"] for v in s.values())
        except FileNotFoundError:
            nf[f"{m}_run{run}"] = "summary file not found"
out["n_no_final"] = nf
print(json.dumps(out, indent=2))
json.dump(out, open(f"results/summaries/test_h4_{a.variant}_stats.json", "w"), indent=2)
