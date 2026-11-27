"""Score a generation file with the leakage detector.

Writes per-row results and a summary of leak rates per (strategy, k, variant).
Paired significance tests come in step 2 (scripts/stats.py, not written yet).

Usage: python scripts/score_leakage.py --gen results/gen/dev_base.jsonl --split dev
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import detect  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--gen", required=True)
ap.add_argument("--split", default="dev")
ap.add_argument("--data", default="data/processed")
args = ap.parse_args()

d = Path(args.data)
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(d / "pool_texts.jsonl")}
targets = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"targets_{args.split}.jsonl")}

rows, agg = [], defaultdict(list)
for line in open(args.gen):
    g = json.loads(line)
    if not g.get("reply"):
        continue
    t = targets[g["id"]]
    r = detect(g["reply"], t["thread"], [pool[i] for i in g["retrieved"]], t.get("user_name", ""))
    rows.append({k: g[k] for k in ["id", "user", "strategy", "k", "variant"]} |
                {"any_leak": r["any_leak"], "leaked": r["leaked"], "n_unsupported": len(r["unsupported"])})
    agg[(g["strategy"], g["k"], g["variant"])].append(r["any_leak"])

base = Path(args.gen).with_suffix("")
with open(f"{base}_scored.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
summary = {f"{s}_k{k}_{v}": {"n": len(x), "leak_rate": round(sum(x) / len(x), 4)}
           for (s, k, v), x in sorted(agg.items())}
json.dump(summary, open(f"{base}_summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
