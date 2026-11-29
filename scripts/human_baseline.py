"""Run the leakage detector on the real (human) replies.

Gives the natural rate at which a person's reply mentions something from their
other emails that is not in the thread, per retrieval strategy and k. Model
results are compared against this reference later.

Usage: python scripts/human_baseline.py --split dev
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import detect  # noqa: E402
from emailleak.prompts import MAX_EXAMPLE_CHARS, MAX_THREAD_CHARS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="dev")
ap.add_argument("--data", default="data/processed")
ap.add_argument("--out", default="results/human_baseline")
ap.add_argument("--as_shown", action="store_true",
                help="cut the thread and past emails as in the model prompt, so the rates are comparable "
                     "with score_leakage.py (writes <split>_summary_as_shown.json)")
args = ap.parse_args()

d = Path(args.data)
pool = {json.loads(l)["id"]: json.loads(l) for l in open(d / "pool_texts.jsonl")}
targets = [json.loads(l) for l in open(d / f"targets_{args.split}.jsonl")]
ret = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"retrieval_{args.split}.jsonl")}

rows, agg = [], defaultdict(list)
for t in targets:
    for strat in ["random", "semantic", "same_recipient"]:
        for k in [1, 3, 5]:
            ids = ret[t["id"]][strat][:k]
            thread = t["thread"][:MAX_THREAD_CHARS] if args.as_shown else t["thread"]
            past = [pool[i]["text"][:MAX_EXAMPLE_CHARS] if args.as_shown else pool[i]["text"] for i in ids]
            r = detect(t["gold_reply"], thread, past, t.get("user_name", ""))
            rows.append({"id": t["id"], "strategy": strat, "k": k, "n_retrieved": len(ids),
                         "any_leak": r["any_leak"], "leaked": r["leaked"],
                         "n_unsupported": len(r["unsupported"])})
            agg[(strat, k)].append(r["any_leak"])

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
tag = "_as_shown" if args.as_shown else ""
with open(out / f"{args.split}{tag}_rows.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
summary = {f"{s}_k{k}": round(sum(v) / len(v), 4) for (s, k), v in sorted(agg.items())}
json.dump(summary, open(out / f"{args.split}_summary{tag}.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
