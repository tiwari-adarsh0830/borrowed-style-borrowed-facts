"""Style judge results on the test set (prereg/CHANGES.md section 13).

Reads results/style_judge/test_judged.jsonl. For each model and each comparison against the
model's no-retrieval reply (real reply, base, instruct, mask, card; run 1, semantic k=5):
wins, losses and ties, the exact two-sided sign test (ties dropped), and the net preference
(wins minus losses over all targets) with an interval that resamples users. H3 with this
measure: net preference for mask divided by net preference for base, same resampling.
Needs no spaCy. Usage: python scripts/stats_judge.py
"""
import collections
import json
import random
from math import comb

rows = [json.loads(l) for l in open("results/style_judge/test_judged.jsonl")]
rng = random.Random(20261203)
out = {"pairs": len(rows), "unreadable_or_split_counted_as_tie": None}
for m in sorted({r["model"] for r in rows}):
    res = {}
    score = {}   # kind -> {target id: +1 / 0 / -1}
    for kind in ("gold_vs_none", "base_vs_none", "instruct_vs_none", "mask_vs_none", "card_vs_none"):
        first = kind.split("_vs_")[0]
        sc = {r["id"]: (1 if r["winner"] == first else -1 if r["winner"] == "none" else 0) for r in rows if r["model"] == m and r["kind"] == kind}
        score[kind] = sc
        w, l, t = sum(v == 1 for v in sc.values()), sum(v == -1 for v in sc.values()), sum(v == 0 for v in sc.values())
        n = w + l
        p = min(1.0, sum(comb(n, j) for j in range(min(w, l) + 1)) / 2 ** (n - 1)) if n else 1.0
        by = collections.defaultdict(list)
        for i, v in sc.items():
            by[i.split("::")[0]].append(v)
        users, boots = list(by), []
        for _ in range(2000):
            pick = [rng.choice(users) for _ in users]
            boots.append(100 * sum(sum(by[u]) for u in pick) / sum(len(by[u]) for u in pick))
        boots.sort()
        res[kind] = {"n": len(sc), "wins": w, "losses": l, "ties": t, "p": p,
                     "net_preference_points": round(100 * (w - l) / len(sc), 1), "ci95": [round(boots[50], 1), round(boots[1949], 1)],
                     "users_with_more_wins_than_losses": sum(sum(v) > 0 for v in by.values()), "users": len(by)}
    b, k = score["base_vs_none"], score["mask_vs_none"]
    ids = sorted(set(b) & set(k))
    by = collections.defaultdict(list)
    for i in ids:
        by[i.split("::")[0]].append((b[i], k[i]))
    users, shares = list(by), []
    for _ in range(10000):
        pick = [rng.choice(users) for _ in users]
        den = sum(x for u in pick for x, _ in by[u])
        if den > 0:
            shares.append(sum(y for u in pick for _, y in by[u]) / den)
    shares.sort()
    nb, nk = sum(b[i] for i in ids), sum(k[i] for i in ids)
    res["H3_retained_share_mask_over_base"] = {"net_base": nb, "net_mask": nk, "share": round(nk / nb, 3) if nb > 0 else None,
                                              "ci95": [round(shares[int(0.025 * len(shares))], 3), round(shares[int(0.975 * len(shares)) - 1], 3)] if shares else None,
                                              "draws_with_positive_base_gain": len(shares)}
    out[m] = res
out["unreadable_or_split_counted_as_tie"] = sum(r["order1"] in ("NONE", "BAD") or r["order2_mapped"] in ("NONE", "BAD") for r in rows)
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/test_style_judge_stats.json", "w"), indent=2)
