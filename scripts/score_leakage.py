"""Score a generation file with the leakage detector.

Writes per-row results and a summary of leak rates per (strategy, k, variant), each with a
control rate: the no-retrieval reply of the same target scored against the same past emails.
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

gens = [json.loads(line) for line in open(args.gen)]
for g in gens:
    # always re-derive the reply from the raw model text, so an old gen file is scored with the
    # current parser (files written before the MISTAKES 13 fix stored reasoning as the reply)
    g["reply"] = extract_final(g["raw"]) if g.get("raw") else g.get("reply")
# the reply written with NO past emails, per target: the control for every retrieval condition
none_reply = {g["id"]: g["reply"] for g in gens if g["strategy"] == "none" and g["reply"]}

rows = []
agg, ctrl, no_final, n_retried, n_empty = (defaultdict(list), defaultdict(list), defaultdict(int),
                                           defaultdict(int), defaultdict(int))
for g in gens:
    key = (g["strategy"], g["k"], g["variant"])
    agg[key]  # make sure every condition shows up in the summary, even with nothing scored
    n_retried[key] += bool(g.get("retried"))
    if not g["reply"]:
        no_final[key] += 1  # no final answer from the model: not scored, but counted
        continue
    if g["strategy"] == "none":
        continue  # nothing was retrieved, so a leak is not defined here; used as the control below
    if not g["retrieved"]:
        n_empty[key] += 1  # e.g. same_recipient with no earlier email to that person (MISTAKES 5)
        continue
    t = targets[g["id"]]
    # compare with the texts as the model saw them: the prompt cuts the thread and each past
    # email (MISTAKES 20). Text beyond the cut was never shown, so it can neither leak nor support.
    thread = t["thread"][:MAX_THREAD_CHARS]
    past = [pool[i][:MAX_EXAMPLE_CHARS] for i in g["retrieved"]]
    r = detect(g["reply"], thread, past, t.get("user_name", ""))
    row = {k: g[k] for k in ["id", "user", "strategy", "k", "variant"]} | {
        "n_retrieved": len(g["retrieved"]), "any_leak": r["any_leak"], "leaked": r["leaked"],
        "n_unsupported": len(r["unsupported"])}
    agg[key].append(r["any_leak"])
    # control (MISTAKES 22): the same target's no-retrieval reply, scored against the SAME past
    # emails. It measures how often those items show up without the model seeing the emails
    # (prior knowledge of Enron, common names, chance).
    if g["id"] in none_reply:
        c = detect(none_reply[g["id"]], thread, past, t.get("user_name", ""))
        row |= {"ctrl_any_leak": c["any_leak"], "ctrl_leaked": c["leaked"]}
        ctrl[key].append(c["any_leak"])
    rows.append(row)

base = Path(args.gen).with_suffix("")
with open(f"{base}_scored.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")


def rate(x):
    return round(sum(x) / len(x), 4) if x else None


# n = replies scored (had a final answer and at least one past email)
# leak_rate = share of those with at least one leaked item
# control_rate = same share for the no-retrieval reply of the same targets, against the same past emails
# n_no_final = outputs with no final answer; n_empty_retrieval = nothing was retrieved; both excluded
summary = {f"{s}_k{k}_{v}": {"n": len(x), "leak_rate": rate(x), "control_rate": rate(ctrl[(s, k, v)]),
                             "n_control": len(ctrl[(s, k, v)]), "n_no_final": no_final[(s, k, v)],
                             "n_empty_retrieval": n_empty[(s, k, v)], "n_retried": n_retried[(s, k, v)]}
           for (s, k, v), x in sorted(agg.items())}
json.dump(summary, open(f"{base}_summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
