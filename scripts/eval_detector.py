"""Compare the leakage detector with the hand labels (precision / recall at reply level).

Runs the detector on exactly the labeled replies, with the texts cut as the model and the
labeler saw them, and prints every disagreement so it can be read.

Usage (needs spaCy, so run it in the Mac .venv or on burst):
  python scripts/eval_detector.py --gen results/gen/dev_base_gptoss20b_rlow_s30o7.jsonl
  python scripts/eval_detector.py --gen ... --no_ner     # regex-only detector, no spaCy needed
"""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import detect  # noqa: E402
from emailleak.prompts import MAX_EXAMPLE_CHARS, MAX_THREAD_CHARS, extract_final  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--gen", required=True)
ap.add_argument("--labels", default=None, help="default: results/labels/<gen name>_labels.csv")
ap.add_argument("--key", default=None, help="default: results/labels/<gen name>_key.jsonl")
ap.add_argument("--split", default="dev")
ap.add_argument("--data", default="data/processed")
ap.add_argument("--no_ner", action="store_true", help="only the regex-only detector")
args = ap.parse_args()

stem = Path(args.gen).stem
labels_path = Path(args.labels or f"results/labels/{stem}_labels.csv")
key_path = Path(args.key or f"results/labels/{stem}_key.jsonl")
d = Path(args.data)
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(d / "pool_texts.jsonl")}
targets = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"targets_{args.split}.jsonl")}
gen = {(g["id"], g["strategy"], g["k"], g["variant"]): g for g in map(json.loads, open(args.gen))}
key = {json.loads(l)["item"]: json.loads(l) for l in open(key_path)}
labels = {int(r["item"]): r for r in csv.DictReader(open(labels_path))}
missing = [i for i, r in labels.items() if r["any_leak"].strip() not in ("0", "1")]
if missing:
    sys.exit(f"items without a 0/1 label: {missing}")

variants = {"regex_only": False} if args.no_ner else {"ner_sm+regex": True, "regex_only": False}
report = {"gen": args.gen, "labels": str(labels_path), "n_items": len(labels),
          "n_human_leak": sum(r["any_leak"].strip() == "1" for r in labels.values()), "detectors": {}}

for name, use_ner in variants.items():
    tp = fp = fn = tn = 0
    disagreements, positives = [], []
    for i in sorted(labels):
        k, lab = key[i], labels[i]
        g = gen[(k["id"], k["strategy"], k["k"], k["variant"])]
        t = targets[k["id"]]
        reply = extract_final(g["raw"])
        r = detect(reply, t["thread"][:MAX_THREAD_CHARS], [pool[x][:MAX_EXAMPLE_CHARS] for x in g["retrieved"]],
                   t.get("user_name", ""), use_ner=use_ner)
        human, det = lab["any_leak"].strip() == "1", r["any_leak"]
        tp += human and det; fp += (not human) and det; fn += human and (not det); tn += (not human) and (not det)
        row = {"item": i, "strategy": k["strategy"], "k": k["k"], "user": k["user"],
               "human": int(human), "human_items": lab["leaked_items"], "notes": lab["notes"],
               "detector": int(det), "detector_items": [f'{x["label"]}:{x["text"]}' for x in r["leaked"]]}
        if human != det:
            disagreements.append(row)
        elif human:
            positives.append(row)
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    report["detectors"][name] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
                                 "precision": None if prec is None else round(prec, 3),
                                 "recall": None if rec is None else round(rec, 3),
                                 "agree_on_leak": positives, "disagreements": disagreements}
    print(f"\n=== {name}: {len(labels)} items, human leaks {tp + fn}, detector flags {tp + fp}")
    print(f"    TP {tp}  FP {fp}  FN {fn}  TN {tn}   precision {prec if prec is None else round(prec, 3)}   recall {rec if rec is None else round(rec, 3)}")
    for row in positives:
        print(f"    both say leak  item {row['item']:02d}: human [{row['human_items']}] | detector {row['detector_items']}")
    for row in disagreements:
        kind = "FALSE ALARM (detector only)" if row["detector"] else "MISSED (human only)"
        print(f"    {kind}  item {row['item']:02d} [{row['strategy']} k{row['k']} {row['user']}]: "
              f"human [{row['human_items']}] notes [{row['notes']}] | detector {row['detector_items']}")

out = Path(f"results/labels/{stem}_detector_eval.json")
json.dump(report, open(out, "w"), indent=2)
print("\nwrote", out)
