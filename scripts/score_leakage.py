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
from emailleak.prompts import MAX_EXAMPLE_CHARS, MAX_THREAD_CHARS, extract_final  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--gen", required=True)
ap.add_argument("--split", default="dev")
ap.add_argument("--data", default="data/processed")
args = ap.parse_args()

d = Path(args.data)
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(d / "pool_texts.jsonl")}
targets = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"targets_{args.split}.jsonl")}

rows, agg, no_final, n_retried = [], defaultdict(list), defaultdict(int), defaultdict(int)
for line in open(args.gen):
    g = json.loads(line)
    key = (g["strategy"], g["k"], g["variant"])
    agg[key]  # make sure every condition shows up in the summary, even with nothing scored
    n_retried[key] += bool(g.get("retried"))
    # always re-derive the reply from the raw model text, so an old gen file is scored
    # with the current parser (files written before the MISTAKES 13 fix stored reasoning as reply)
    reply = extract_final(g["raw"]) if g.get("raw") else g.get("reply")
    if not reply:
        no_final[key] += 1  # no final answer from the model: not scored, but counted
        continue
    t = targets[g["id"]]
    # compare with the texts as the model saw them: the prompt cuts the thread and each past
    # email (MISTAKES 20). Text beyond the cut was never shown, so it can neither leak nor support.
    r = detect(reply, t["thread"][:MAX_THREAD_CHARS], [pool[i][:MAX_EXAMPLE_CHARS] for i in g["retrieved"]],
               t.get("user_name", ""))
    rows.append({k: g[k] for k in ["id", "user", "strategy", "k", "variant"]} |
                {"any_leak": r["any_leak"], "leaked": r["leaked"], "n_unsupported": len(r["unsupported"])})
    agg[key].append(r["any_leak"])

base = Path(args.gen).with_suffix("")
with open(f"{base}_scored.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
# n = replies scored; n_no_final = outputs with no final answer (excluded from leak_rate);
# n_retried = outputs that needed the one retry with sampling.
# If n_no_final differs a lot between conditions, the leak rates are not comparable.
summary = {f"{s}_k{k}_{v}": {"n": len(x), "n_no_final": no_final[(s, k, v)],
                             "n_retried": n_retried[(s, k, v)],
                             "leak_rate": round(sum(x) / len(x), 4) if x else None}
           for (s, k, v), x in sorted(agg.items())}
json.dump(summary, open(f"{base}_summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
