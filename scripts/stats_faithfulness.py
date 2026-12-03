"""Faithfulness against the thread (prereg/CHANGES.md section 12), run 1 of every variant.

Per reply: share of its sentences (four words or more) that MiniCheck says the thread supports.
Reported per model, variant, strategy and k as a mean, and as the difference from the
no-retrieval reply of the same target, with a 95% interval that resamples users (2,000 draws,
seed 20261202). Descriptive. Needs no spaCy. Usage: python scripts/stats_faithfulness.py
"""
import collections
import json
import random
from pathlib import Path

out = {}
rng = random.Random(20261202)
for m in ("gptoss20b", "gptoss120b"):
    for v in ("base", "instruct", "mask", "card"):
        p = Path(f"results/minicheck/test_{v}_{m}_rlow_run1_faith.jsonl")
        if not p.exists():
            continue
        rows = [json.loads(l) for l in open(p)]
        f = {(d["id"], d["strategy"], d["k"]): d["n_supported_by_thread"] / d["n_sentences"] for d in rows if d["n_sentences"]}
        none = {i: x for (i, s, k), x in f.items() if s == "none"}
        res = {"replies_scored": len(f), "replies_without_a_sentence": sum(d["n_sentences"] == 0 for d in rows),
               "mean_sentences": round(sum(d["n_sentences"] for d in rows) / len(rows), 2),
               "none": round(100 * sum(none.values()) / len(none), 1), "cells": {}}
        for s in ("random", "same_recipient", "semantic"):
            for k in (1, 3, 5):
                c = {i: x for (i, ss, kk), x in f.items() if ss == s and kk == k}
                d = {i: c[i] - none[i] for i in c if i in none}
                by = collections.defaultdict(list)
                for i, x in d.items():
                    by[i.split("::")[0]].append(x)
                users, boots = list(by), []
                for _ in range(2000):
                    pick = [rng.choice(users) for _ in users]
                    tot, n = sum(sum(by[u]) for u in pick), sum(len(by[u]) for u in pick)
                    boots.append(100 * tot / n)
                boots.sort()
                res["cells"][f"{s}_k{k}"] = {"mean_pct": round(100 * sum(c.values()) / len(c), 1),
                                            "diff_from_none_points": round(100 * sum(d.values()) / len(d), 1),
                                            "ci95": [round(boots[50], 1), round(boots[1949], 1)], "n": len(d)}
        out.setdefault(m, {})[v] = res
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/test_faithfulness_stats.json", "w"), indent=2)
