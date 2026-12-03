"""The one nucleus-sampling run per model (prereg/CHANGES.md section 11), against the greedy runs.

Reads results/gen_sample/test_base_<model>_rlow_sample_scored.jsonl (temperature 0.7, top-p 0.95)
and the three greedy base runs. Reports leak and control rates per cell for both, and within
the sampling run the exact McNemar test for semantic k=5 against its control and against random
k=5. Descriptive: one run, no threshold. Needs no spaCy. Usage: python scripts/stats_sampling.py
"""
import collections
import json
from math import comb
from pathlib import Path

CELLS = [(s, k) for s in ("random", "same_recipient", "semantic") for k in (1, 3, 5)]
out = {}
for m in ("gptoss20b", "gptoss120b"):
    p = Path(f"results/gen_sample/test_base_{m}_rlow_sample_scored.jsonl")
    if not p.exists():
        continue
    S = {(d["id"], d["strategy"], d["k"]): d for d in map(json.loads, open(p))}
    G = collections.defaultdict(list)
    for r in (1, 2, 3):
        for l in open(f"results/gen/test_base_{m}_rlow_run{r}_scored.jsonl"):
            d = json.loads(l)
            G[(d["id"], d["strategy"], d["k"])].append(d)
    rate = lambda rows, f: round(100 * sum(bool(d[f]) for d in rows) / len(rows), 1)
    res = {"n_rows_sampling": len(S), "leak_pct": {}, "control_pct": {}}
    for s, k in CELLS:
        a = [d for (i, ss, kk), d in S.items() if ss == s and kk == k]
        g = [d for (i, ss, kk), v in G.items() if ss == s and kk == k for d in v]
        res["leak_pct"][f"{s}_k{k}"] = {"sampling": rate(a, "leaked"), "greedy_3_runs": rate(g, "leaked")}
        res["control_pct"][f"{s}_k{k}"] = {"sampling": rate(a, "ctrl_leaked"), "greedy_3_runs": rate(g, "ctrl_leaked")}

    def mcnemar(x, y):
        b = sum(x[i] and not y[i] for i in x if i in y)
        c = sum(y[i] and not x[i] for i in x if i in y)
        n = b + c
        return {"first_only": b, "second_only": c, "p": min(1.0, sum(comb(n, j) for j in range(min(b, c) + 1)) / 2 ** (n - 1)) if n else 1.0}

    s5 = {i: bool(d["leaked"]) for (i, s, k), d in S.items() if s == "semantic" and k == 5}
    c5 = {i: bool(d["ctrl_leaked"]) for (i, s, k), d in S.items() if s == "semantic" and k == 5}
    r5 = {i: bool(d["leaked"]) for (i, s, k), d in S.items() if s == "random" and k == 5}
    res["within_sampling_run"] = {"semantic_k5_vs_control": mcnemar(s5, c5), "semantic_k5_vs_random_k5": mcnemar(s5, r5)}
    out[m] = res
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/test_sampling_stats.json", "w"), indent=2)
