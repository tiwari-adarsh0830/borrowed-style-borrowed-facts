"""Second dataset without the writer's own name as an item (prereg/CHANGES.md section 19, P1). Post hoc.

On this data the tagger labels the sign-off "Marcus" as a place, so the frozen detector's
own-name rule (which covers person names) does not drop it, and it is flagged in the control
as well as with retrieval. Here an item is dropped if its text is exactly a form the writer
signs with in the data: david; isabel; marcus, marcus lenzi. Any label. Everything else is
as in scripts/stats_panza.py: rates, D1 to D3, threshold 0.05 / 3. The verdicts of record
stay the ones as scored. Needs no spaCy.
Usage: python scripts/panza_ownname.py [--dry | --write-p1]   -> results/summaries/panza_ownname.json
"""
import collections
import json
import sys
from math import comb

MODELS = ("gptoss20b", "gptoss120b")
THR = 0.05 / 3
OWN = {"david": {"david"}, "isabel": {"isabel"}, "marcus": {"marcus", "marcus lenzi"}}


def flagged(items, user):
    return any(x["text"] not in OWN[user] for x in items)


def counts(model, strategy, k, field="leaked"):
    acc = collections.defaultdict(list)
    for run in (1, 2, 3):
        for l in open(f"results/gen_panza/test_base_{model}_rlow_run{run}_scored.jsonl"):
            d = json.loads(l)
            if d["strategy"] == strategy and d["k"] == k and d["n_retrieved"] == k and field in d:
                acc[d["id"]].append(flagged(d[field], d["user"]))
    return {t: sum(v) for t, v in acc.items() if len(v) == 3}


def sign(a, b):
    ids = sorted(set(a) & set(b))
    hi, lo = sum(a[i] > b[i] for i in ids), sum(a[i] < b[i] for i in ids)
    n = hi + lo
    rate = lambda d: round(100 * sum(d[i] for i in ids) / (3 * len(ids)), 1) if ids else None
    by = collections.defaultdict(lambda: [0, 0, 0])
    for i in ids:
        u = i.split("::")[0]
        by[u][0] += a[i]
        by[u][1] += b[i]
        by[u][2] += 3
    return {"n_targets": len(ids), "rate_a": rate(a), "rate_b": rate(b), "a_higher": hi, "b_higher": lo,
            "p": min(1.0, 2 * sum(comb(n, j) for j in range(min(hi, lo) + 1)) / 2 ** n) if n else 1.0,
            "users_a_higher": sum(x > y for x, y, _ in by.values()), "users": len(by),
            "by_user_pct": {u: [round(100 * x / n3, 1), round(100 * y / n3, 1)] for u, (x, y, n3) in sorted(by.items())}}


if __name__ == "__main__":
    S5, R5 = ("semantic", 5), ("random", 5)
    if "--write-p1" in sys.argv:   # scored file for the second audit sheet (A2): the flag is the P1 flag
        src = "results/gen_panza/test_base_gptoss20b_rlow_run1_scored.jsonl"
        with open(src.replace("_scored", "_scored_p1"), "w") as f:
            for l in open(src):
                d = json.loads(l)
                d["any_leak"] = flagged(d["leaked"], d["user"])
                f.write(json.dumps(d) + "\n")
        sys.exit()
    if "--dry" in sys.argv:      # sizes only
        for m in MODELS:
            print(m, len(counts(m, *S5)), len(counts(m, *S5, "ctrl_leaked")), len(counts(m, *R5)))
        sys.exit()
    out = {"dropped_items": {u: sorted(v) for u, v in OWN.items()}, "threshold": THR, "rates_pct": {}, "tests": {}}
    for m in MODELS:
        r = {}
        for s in ("random", "semantic"):
            for k in (1, 3, 5):
                c, ctl = counts(m, s, k), counts(m, s, k, "ctrl_leaked")
                r[f"{s}_k{k}"] = {"n": len(c), "leak": round(100 * sum(c.values()) / (3 * len(c)), 1),
                                  "control": round(100 * sum(ctl.values()) / (3 * len(ctl)), 1)}
        out["rates_pct"][m] = r
        print(m, {k: (v["leak"], v["control"]) for k, v in r.items()})
    c20, c120 = counts("gptoss20b", *S5), counts("gptoss120b", *S5)
    out["tests"]["D1 semantic k5 vs control (20b)"] = sign(c20, counts("gptoss20b", *S5, "ctrl_leaked"))
    out["tests"]["D2 semantic k5 vs random k5 (20b)"] = sign(c20, counts("gptoss20b", *R5))
    out["tests"]["D3 120b vs 20b at semantic k5"] = sign(c120, c20)
    out["descriptive"] = {"semantic k5 vs control (120b)": sign(c120, counts("gptoss120b", *S5, "ctrl_leaked")),
                          "semantic k5 vs random k5 (120b)": sign(c120, counts("gptoss120b", *R5))}
    for grp in ("tests", "descriptive"):
        for name, r in out[grp].items():
            if grp == "tests":
                r["passes"] = r["p"] < THR          # as in stats_panza.py; the direction is in rate_a, rate_b
            print(f'{name}: {r["rate_a"]} vs {r["rate_b"]} ({r["a_higher"]}/{r["b_higher"]} targets), p = {r["p"]:.2g}, '
                  f'users {r["users_a_higher"]}/{r["users"]}, by user {r["by_user_pct"]}' + (f', passes: {r["passes"]}' if grp == "tests" else ""))
    json.dump(out, open("results/summaries/panza_ownname.json", "w"), indent=2)
    print("wrote results/summaries/panza_ownname.json")
