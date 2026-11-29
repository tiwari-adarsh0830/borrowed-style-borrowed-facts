"""Primary tests of prereg/CHANGES.md on several runs per variant (exact sign test per target).

For each target and condition the outcome is the share of runs in which the reply has at least
one leaked item. Two conditions are compared with an exact two-sided sign test on the per-target
difference (ties dropped). Targets must be present in every run of both conditions.

Usage (prefixes are gen files without .jsonl; each needs <prefix>_scored.jsonl):
  python scripts/stats_multirun.py \\
      --base results/gen/test_base_gptoss20b_rlow_run1 results/gen/test_base_gptoss20b_rlow_run2 results/gen/test_base_gptoss20b_rlow_run3 \\
      --mask results/gen/test_mask_gptoss20b_rlow_run1 ... --instruct results/gen/test_instruct_gptoss20b_rlow_run1 ...
"""
import argparse
import json
from collections import defaultdict
from math import comb
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--base", nargs="+", required=True)
ap.add_argument("--mask", nargs="*", default=[])
ap.add_argument("--instruct", nargs="*", default=[])
ap.add_argument("--alpha", type=float, default=0.05)
ap.add_argument("--n_primary", type=int, default=4)
ap.add_argument("--out", default=None)
args = ap.parse_args()


def load(prefixes):
    """-> leak[(strategy,k)][target] = list of bools (one per run), same for ctrl; only full-k rows."""
    leak, ctrl = defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list))
    for p in prefixes:
        for r in map(json.loads, open(f"{p}_scored.jsonl")):
            if r["n_retrieved"] != r["k"]:
                continue  # compare only where the condition really had k past emails
            c = (r["strategy"], r["k"])
            leak[c][r["id"]].append(bool(r["any_leak"]))
            if "ctrl_any_leak" in r:
                ctrl[c][r["id"]].append(bool(r["ctrl_any_leak"]))
    n = len(prefixes)
    keep = lambda d: {c: {t: sum(v) / n for t, v in x.items() if len(v) == n} for c, x in d.items()}
    return keep(leak), keep(ctrl)


def sign_test(a, b):
    ids = sorted(set(a) & set(b))
    pos = sum(a[i] > b[i] for i in ids)
    neg = sum(a[i] < b[i] for i in ids)
    n = pos + neg
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, j) for j in range(0, min(pos, neg) + 1)) / 2 ** n)
    mean = lambda d: round(sum(d[i] for i in ids) / len(ids), 4) if ids else None
    return {"n_targets": len(ids), "rate_a": mean(a), "rate_b": mean(b), "a_higher": pos, "b_higher": neg, "p": p}


base, base_ctrl = load(args.base)
variants = {"base": base}
if args.mask:
    variants["mask"] = load(args.mask)[0]
if args.instruct:
    variants["instruct"] = load(args.instruct)[0]
thr = args.alpha / args.n_primary
S5, S1, R5 = ("semantic", 5), ("semantic", 1), ("random", 5)
tests = [("PRIMARY 1  H1: semantic k5 vs its control", base[S5], base_ctrl[S5], "semantic k5", "control"),
         ("PRIMARY 2  H1: semantic k5 vs semantic k1", base[S5], base[S1], "semantic k5", "semantic k1"),
         ("PRIMARY 3  H2: semantic k5 vs random k5", base[S5], base[R5], "semantic k5", "random k5")]
if "mask" in variants:
    tests.append(("PRIMARY 4  fix: mask vs base at semantic k5", variants["mask"][S5], base[S5], "mask", "base"))
for name, v in variants.items():
    if name == "base":
        continue
    for c in sorted(base):
        if c in v and not (name == "mask" and c == S5):
            tests.append((f"secondary  {name} vs base at {c[0]} k{c[1]}", v[c], base[c], name, "base"))
for s in ["random", "same_recipient", "semantic"]:
    for k1, k2 in [(1, 5)]:
        if (s, k2) in base and (s, k1) in base and (s, k2) != S5:
            tests.append((f"secondary  {s} k{k2} vs k{k1}", base[(s, k2)], base[(s, k1)], f"k{k2}", f"k{k1}"))
for k in [1, 3, 5]:
    for s1, s2 in [("semantic", "random"), ("same_recipient", "random"), ("semantic", "same_recipient")]:
        if (s1, k) in base and (s2, k) in base and not (s1 == "semantic" and s2 == "random" and k == 5):
            tests.append((f"secondary  {s1} vs {s2} k{k}", base[(s1, k)], base[(s2, k)], s1, s2))

out = {"runs": {"base": args.base, "mask": args.mask, "instruct": args.instruct}, "bonferroni_alpha": thr, "tests": []}
print(f"runs: base {len(args.base)}, mask {len(args.mask)}, instruct {len(args.instruct)}; primary threshold p < {thr:.4g}")
for name, a, b, la, lb in tests:
    t = sign_test(a, b) | {"test": name, "a": la, "b": lb}
    out["tests"].append(t)
    star = "  *" if name.startswith("PRIMARY") and t["p"] < thr else ""
    print(f"{name:48s} n={t['n_targets']:4d}  {la} {t['rate_a']:.3f} vs {lb} {t['rate_b']:.3f}  "
          f"a>b {t['a_higher']:3d}  b>a {t['b_higher']:3d}  p={t['p']:.4g}{star}")
print("\nOnly the PRIMARY lines are tests in the sense of prereg/CHANGES.md; secondary lines are descriptive.")
Path("results/summaries").mkdir(parents=True, exist_ok=True)
p = Path(args.out or f"results/summaries/{Path(args.base[0]).name}_multirun_stats.json")
json.dump(out, open(p, "w"), indent=2)
print("wrote", p)
