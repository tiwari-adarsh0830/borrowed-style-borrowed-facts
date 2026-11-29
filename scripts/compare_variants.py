"""Compare a fix (prompt variant) with the base run on the same targets and conditions.

Pairs rows by (target, strategy, k) and runs an exact McNemar test per condition and over all
conditions together. Also reports reply length, since a fix that makes replies shorter can lower
leak flags without changing how the model uses the past emails.

Usage:
  python scripts/compare_variants.py --base results/gen/dev_base_gptoss20b_rlow \\
                                     --variant results/gen/dev_instruct_gptoss20b_rlow
  (each prefix needs <prefix>_scored.jsonl and <prefix>.jsonl)
"""
import argparse
import json
import statistics as st
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.prompts import extract_final  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--variant", required=True)
args = ap.parse_args()


def load(prefix):
    sc = {(r["id"], r["strategy"], r["k"]): bool(r["any_leak"]) for r in map(json.loads, open(f"{prefix}_scored.jsonl"))}
    ln = {(g["id"], g["strategy"], g["k"]): len(extract_final(g["raw"]) if g.get("raw") else (g.get("reply") or ""))
          for g in map(json.loads, open(f"{prefix}.jsonl"))}
    return sc, ln


def mcnemar(a, b, keys):
    only_a = sum(a[k] and not b[k] for k in keys)
    only_b = sum(b[k] and not a[k] for k in keys)
    n = only_a + only_b
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, j) for j in range(0, min(only_a, only_b) + 1)) / 2 ** n)
    return only_a, only_b, p


base, base_len = load(args.base)
var, var_len = load(args.variant)
common = sorted(set(base) & set(var))
by = defaultdict(list)
for key in common:
    by[(key[1], key[2])].append(key)
print(f"paired rows: {len(common)} (base {len(base)}, variant {len(var)})")
out = {"base": args.base, "variant": args.variant, "n_pairs": len(common), "conditions": {}}
print(f"{'condition':22s} {'n':>4s} {'base':>7s} {'variant':>8s} {'base only':>10s} {'var only':>9s} {'p':>9s}")
for cond in sorted(by) + ["ALL"]:
    keys = common if cond == "ALL" else by[cond]
    oa, ob, p = mcnemar(base, var, keys)
    rb, rv = sum(base[k] for k in keys) / len(keys), sum(var[k] for k in keys) / len(keys)
    name = "all conditions" if cond == "ALL" else f"{cond[0]}_k{cond[1]}"
    print(f"{name:22s} {len(keys):4d} {rb:7.3f} {rv:8.3f} {oa:10d} {ob:9d} {p:9.4g}")
    out["conditions"][name] = {"n": len(keys), "base_rate": round(rb, 4), "variant_rate": round(rv, 4),
                               "base_only": oa, "variant_only": ob, "p": p}
all_keys = sorted(set(base_len) & set(var_len))
for label, sel in [("with past emails", [k for k in all_keys if k[1] != "none"]), ("no past emails", [k for k in all_keys if k[1] == "none"])]:
    if sel:
        mb, mv = st.median(base_len[k] for k in sel), st.median(var_len[k] for k in sel)
        print(f"median reply length, {label}: base {mb:.0f} chars, variant {mv:.0f} chars")
        out[f"median_len_{label.replace(' ', '_')}"] = {"base": mb, "variant": mv}
print("Rows are pooled across conditions in the 'all conditions' line, so the same target appears up to 9 times there; "
      "read the per-condition lines for a clean paired test.")
Path("results/summaries").mkdir(parents=True, exist_ok=True)
p = Path("results/summaries") / f"{Path(args.variant).name}_vs_{Path(args.base).name}.json"
json.dump(out, open(p, "w"), indent=2)
print("wrote", p)
