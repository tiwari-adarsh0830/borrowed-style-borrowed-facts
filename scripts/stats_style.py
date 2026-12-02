"""Style tests fixed in prereg/CHANGES.md section 7. Run after `style_metric.py --score test`.

Unit: one target. Its distance for a condition is the mean over the three runs.
Gain of a condition = distance of the base no-retrieval reply minus distance of the condition
(positive = closer to the user's own emails).
  S1: base semantic k5 vs base none, exact sign test.
  S2: retained share = mean gain(mask, semantic k5) / mean gain(base, semantic k5),
      bootstrap over targets (10,000 draws, seed 20261201); plus sign test mask vs none.
Usage: python scripts/stats_style.py --split test
"""
import argparse
import collections
import glob
import json
import random
from math import comb

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="test")
a = ap.parse_args()
D = collections.defaultdict(lambda: collections.defaultdict(list))  # (variant,strategy,k) -> id -> [dist per run]
for p in sorted(glob.glob(f"results/style/{a.split}_*_style.jsonl")):
    for l in open(p):
        d = json.loads(l)
        D[(d["variant"], d["strategy"], int(d["k"]))][d["id"]].append(d["distance"])
M = {c: {i: sum(v) / len(v) for i, v in t.items()} for c, t in D.items()}
gold = json.load(open(f"results/style/{a.split}_gold.json"))
none = M[("base", "none", 0)]
mean = lambda xs: sum(xs) / len(xs)


def sign(x, y):
    ids = [i for i in x if i in y]
    pos, neg = sum(x[i] < y[i] for i in ids), sum(x[i] > y[i] for i in ids)
    n = pos + neg
    return {"n": len(ids), "closer": pos, "farther": neg, "p": min(1.0, sum(comb(n, j) for j in range(min(pos, neg) + 1)) / 2 ** (n - 1)) if n else 1.0}


out = {"n_runs_per_condition": {"/".join(map(str, c)): sorted({len(v) for v in t.values()}) for c, t in sorted(D.items())},
       "gold_reply_mean_distance": round(mean(list(gold.values())), 4),
       "mean_distance": {"/".join(map(str, c)): round(mean(list(m.values())), 4) for c, m in sorted(M.items())},
       "mean_gain_vs_base_none": {"/".join(map(str, c)): round(mean([none[i] - m[i] for i in m if i in none]), 4) for c, m in sorted(M.items())}}
b5, m5 = M[("base", "semantic", 5)], M[("mask", "semantic", 5)]
out["S1_base_semantic_k5_vs_none"] = sign(b5, none)
out["S2_mask_semantic_k5_vs_none"] = sign(m5, none)
ids = sorted(i for i in b5 if i in m5 and i in none)
gb, gm = [none[i] - b5[i] for i in ids], [none[i] - m5[i] for i in ids]
rng = random.Random(20261201)
shares = []
for _ in range(10000):
    s = [rng.randrange(len(ids)) for _ in ids]
    den = sum(gb[j] for j in s)
    if den > 0:
        shares.append(sum(gm[j] for j in s) / den)
shares.sort()
out["S2_retained_share"] = {"n": len(ids), "gain_base": round(mean(gb), 4), "gain_mask": round(mean(gm), 4),
                            "share": round(mean(gm) / mean(gb), 3) if mean(gb) > 0 else None,
                            "ci95": [round(shares[int(0.025 * len(shares))], 3), round(shares[int(0.975 * len(shares)) - 1], 3)] if shares else None,
                            "draws_with_positive_base_gain": len(shares)}
users = sorted({i.split("::")[0] for i in ids})
out["by_user_gain_base_semantic_k5"] = {u: round(mean([none[i] - b5[i] for i in ids if i.startswith(u + "::")]), 4) for u in users}
print(json.dumps(out, indent=2))
json.dump(out, open(f"results/summaries/{a.split}_style_stats.json", "w"), indent=2)
