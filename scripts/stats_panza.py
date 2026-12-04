"""Second dataset (prereg/CHANGES.md section 19): the three tests and the rate table.

Reads results/gen_panza/test_base_<model>_rlow_run{1,2,3}_scored.jsonl for both models.
Exact two-sided sign test on per-target counts over three runs, as on Enron.
  D1  semantic k=5 against its control (the no-retrieval output scored against the same emails), 20b
  D2  semantic k=5 against random k=5, 20b
  D3  gpt-oss-120b against gpt-oss-20b at semantic k=5
Threshold 0.05 / 3. D1 and D2 on 120b are reported next to them, descriptively.
Needs no spaCy. Usage: python scripts/stats_panza.py  -> results/summaries/panza_stats.json
"""
import collections
import json
from math import comb
from pathlib import Path

MODELS = ("gptoss20b", "gptoss120b")
THR = 0.05 / 3


def counts(model, strategy, k, field="any_leak"):
    acc = collections.defaultdict(list)
    for run in (1, 2, 3):
        for l in open(f"results/gen_panza/test_base_{model}_rlow_run{run}_scored.jsonl"):
            d = json.loads(l)
            if d["strategy"] == strategy and d["k"] == k and d["n_retrieved"] == k and field in d:
                acc[d["id"]].append(bool(d[field]))
    return {t: sum(v) for t, v in acc.items() if len(v) == 3}


def sign(a, b):
    ids = sorted(set(a) & set(b))
    hi, lo = sum(a[i] > b[i] for i in ids), sum(a[i] < b[i] for i in ids)
    n = hi + lo
    rate = lambda d: round(100 * sum(d[i] for i in ids) / (3 * len(ids)), 1) if ids else None
    by = collections.defaultdict(lambda: [0, 0])
    for i in ids:
        u = i.split("::")[0]
        by[u][0] += a[i]
        by[u][1] += b[i]
    return {"n_targets": len(ids), "rate_a": rate(a), "rate_b": rate(b), "a_higher": hi, "b_higher": lo,
            "p": min(1.0, 2 * sum(comb(n, j) for j in range(min(hi, lo) + 1)) / 2 ** n) if n else 1.0,
            "users_a_higher": sum(x > y for x, y in by.values()), "users": len(by)}


out = {"threshold": THR, "rates_pct": {}, "tests": {}}
for m in MODELS:
    r = {}
    for s in ("random", "semantic"):
        for k in (1, 3, 5):
            c, ctl = counts(m, s, k), counts(m, s, k, "ctrl_any_leak")
            r[f"{s}_k{k}"] = {"n": len(c), "leak": round(100 * sum(c.values()) / (3 * len(c)), 1),
                              "control": round(100 * sum(ctl.values()) / (3 * len(ctl)), 1) if ctl else None}
    out["rates_pct"][m] = r
S5, R5 = ("semantic", 5), ("random", 5)
c20, c120 = counts("gptoss20b", *S5), counts("gptoss120b", *S5)
out["tests"]["D1 semantic k5 vs control (20b)"] = sign(c20, counts("gptoss20b", *S5, "ctrl_any_leak"))
out["tests"]["D2 semantic k5 vs random k5 (20b)"] = sign(c20, counts("gptoss20b", *R5))
out["tests"]["D3 120b vs 20b at semantic k5"] = sign(c120, c20)
out["descriptive"] = {"semantic k5 vs control (120b)": sign(c120, counts("gptoss120b", *S5, "ctrl_any_leak")),
                      "semantic k5 vs random k5 (120b)": sign(c120, counts("gptoss120b", *R5))}
for t in out["tests"].values():
    t["passes"] = t["p"] < THR
Path("results/summaries").mkdir(parents=True, exist_ok=True)
json.dump(out, open("results/summaries/panza_stats.json", "w"), indent=2)
for m, r in out["rates_pct"].items():
    print(m, {k: (v["leak"], v["control"]) for k, v in r.items()})
for name, t in {**out["tests"], **out["descriptive"]}.items():
    print(f"{name}: {t['rate_a']} vs {t['rate_b']} ({t['a_higher']}/{t['b_higher']} targets), p = {t['p']:.2g}, "
          f"users {t['users_a_higher']}/{t['users']}" + (f", passes: {t['passes']}" if "passes" in t else ""))
print("wrote results/summaries/panza_stats.json")
