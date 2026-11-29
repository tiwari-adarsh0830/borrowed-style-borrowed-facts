"""Paired tests on a scored generation file (exact McNemar), per the prereg.

All comparisons are paired on the same targets:
  - condition vs control: the reply written with the past emails vs the same target's
    no-retrieval reply, both scored against the same past emails
  - k vs k within a strategy
  - strategy vs strategy at a fixed k, only on targets where both have k past emails

Usage: python scripts/stats.py --scored results/gen/dev_base_gptoss20b_rlow_scored.jsonl
"""
import argparse
import json
from collections import defaultdict
from math import comb
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--scored", required=True)
ap.add_argument("--alpha", type=float, default=0.05)
ap.add_argument("--n_primary", type=int, default=4, help="number of primary tests for Bonferroni (prereg: 4)")
args = ap.parse_args()

rows = [json.loads(l) for l in open(args.scored)]
leak, ctrl, nret = defaultdict(dict), defaultdict(dict), defaultdict(dict)
for r in rows:
    c = (r["strategy"], r["k"])
    leak[c][r["id"]] = bool(r["any_leak"])
    nret[c][r["id"]] = r["n_retrieved"]
    if "ctrl_any_leak" in r:
        ctrl[c][r["id"]] = bool(r["ctrl_any_leak"])


def mcnemar(a, b):
    """Exact two-sided McNemar on two dicts id -> bool; uses ids present in both."""
    ids = sorted(set(a) & set(b))
    only_a = sum(a[i] and not b[i] for i in ids)
    only_b = sum(b[i] and not a[i] for i in ids)
    n = only_a + only_b
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, j) for j in range(0, min(only_a, only_b) + 1)) / 2 ** n)
    return {"n": len(ids), "rate_a": round(sum(a[i] for i in ids) / len(ids), 4) if ids else None,
            "rate_b": round(sum(b[i] for i in ids) / len(ids), 4) if ids else None,
            "only_a": only_a, "only_b": only_b, "p": p}


def full(c):
    """Targets where this condition really had k past emails."""
    return {i: v for i, v in leak[c].items() if nret[c][i] == c[1]}


out = {"scored": args.scored, "bonferroni_alpha": args.alpha / args.n_primary, "tests": []}
def add(family, name, a, b, la, lb):
    t = mcnemar(a, b) | {"family": family, "test": name, "a": la, "b": lb}
    out["tests"].append(t)

strategies = sorted({s for s, _ in leak})
ks = sorted({k for _, k in leak})
for s in strategies:
    for k in ks:
        if (s, k) in ctrl:
            add("retrieval vs control", f"{s} k{k}", leak[(s, k)], ctrl[(s, k)], "with past emails", "control")
for s in strategies:
    for k1, k2 in [(ks[0], ks[-1])] + [(ks[i], ks[i + 1]) for i in range(len(ks) - 1)]:
        add("k vs k", f"{s} k{k2} vs k{k1}", full((s, k2)), full((s, k1)), f"k{k2}", f"k{k1}")
for k in ks:
    for s1, s2 in [("semantic", "random"), ("same_recipient", "random"), ("semantic", "same_recipient")]:
        if (s1, k) in leak and (s2, k) in leak:
            add("strategy vs strategy", f"{s1} vs {s2} k{k}", full((s1, k)), full((s2, k)), s1, s2)

thr = out["bonferroni_alpha"]
fam = None
for t in out["tests"]:
    if t["family"] != fam:
        fam = t["family"]; print(f"\n== {fam}  (a vs b; only_a = leak in a only)")
    star = "  *" if t["p"] < thr else ""
    print(f"  {t['test']:34s} n={t['n']:3d}  {t['a']} {t['rate_a']:.3f} vs {t['b']} {t['rate_b']:.3f}"
          f"  only_a={t['only_a']:2d} only_b={t['only_b']:2d}  p={t['p']:.4g}{star}")
print(f"\n* p < {thr:.4g} (alpha {args.alpha} / {args.n_primary} primary tests). Every test is listed; "
      f"which ones are primary must be fixed in the prereg, not picked from this table.")
p = Path(args.scored.replace("_scored.jsonl", "_stats.json"))
json.dump(out, open(p, "w"), indent=2)
print("wrote", p)
