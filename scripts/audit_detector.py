"""Detector accuracy from an audit sample (flagged and unflagged replies labeled by hand).

The audit sample is stratified (N flagged + M unflagged), so precision and recall cannot be read
off the sample directly. This script reports:
  precision  = share of the flagged sample that the labeler calls a leak
  miss rate  = share of the unflagged sample that the labeler calls a leak
and weights both by the number of flagged and unflagged replies in the whole run to estimate the
real leak rate and the detector's recall. Needs no spaCy.

Usage: python scripts/audit_detector.py --gen results/gen/dev_base_gptoss20b_rlow.jsonl
       # another dataset or a second sheet: every path explicit, --out included
       python scripts/audit_detector.py --gen G.jsonl --scored S.jsonl --labels L.csv --key K.jsonl --out O.json
"""
import argparse
import csv
import json
from math import sqrt
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--gen", required=True)
ap.add_argument("--labels", default=None)
ap.add_argument("--key", default=None)
ap.add_argument("--scored", default=None)
ap.add_argument("--out", default=None,
                help="summary file to write (default: results/summaries/<gen file name>_audit.json)")
args = ap.parse_args()
stem = Path(args.gen).stem
# Generation files of different datasets can have the same name (results/gen/ and results/gen_panza/
# both hold test_base_gptoss20b_rlow_run1.jsonl), so the default summary name would overwrite the
# Enron audit. With explicit label or key paths the output path has to be explicit too.
if (args.labels or args.key) and not args.out:
    ap.error("--labels/--key given: also give --out, the default name is derived from --gen alone")
labels = {int(r["item"]): r for r in csv.DictReader(open(args.labels or f"results/labels/{stem}_audit_labels.csv"))}
key = {json.loads(l)["item"]: json.loads(l) for l in open(args.key or f"results/labels/{stem}_audit_key.jsonl")}
scored = [json.loads(l) for l in open(args.scored or str(Path(args.gen).with_suffix("")) + "_scored.jsonl")]
F = sum(bool(r["any_leak"]) for r in scored)
U = len(scored) - F


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


flag = [i for i in labels if key[i]["detector"] == 1]
unfl = [i for i in labels if key[i]["detector"] == 0]
tp = sum(labels[i]["any_leak"].strip() == "1" for i in flag)
ms = sum(labels[i]["any_leak"].strip() == "1" for i in unfl)
prec = tp / len(flag)
plo, phi = wilson(tp, len(flag))
if not unfl:
    # a sheet with flagged replies only (for example a sample of one kind of flag): precision only
    out = {
        "n_scored": len(scored), "n_flagged": F, "sample_flagged": len(flag), "sample_unflagged": 0,
        "true_leaks_in_sample": tp,
        "precision": round(prec, 3), "precision_ci95": [round(plo, 3), round(phi, 3)],
        "false_alarm_items": sorted(i for i in flag if labels[i]["any_leak"].strip() != "1"),
        "adjudicated_items": sorted(i for i in labels if labels[i]["notes"].startswith("adjudicated")),
    }
    print(json.dumps(out, indent=2))
    p = Path(args.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(p, "w"), indent=2)
    print("wrote", p)
    raise SystemExit
miss = ms / len(unfl)
mlo, mhi = wilson(ms, len(unfl))
real_f, real_u = prec * F, miss * U
out = {
    "n_scored": len(scored), "n_flagged": F, "n_unflagged": U,
    "sample_flagged": len(flag), "sample_unflagged": len(unfl),
    "precision": round(prec, 3), "precision_ci95": [round(plo, 3), round(phi, 3)],
    "miss_rate_unflagged": round(miss, 3), "miss_rate_ci95": [round(mlo, 3), round(mhi, 3)],
    "detector_rate": round(F / len(scored), 4),
    "estimated_real_leak_rate": round((real_f + real_u) / len(scored), 4),
    "estimated_recall": round(real_f / (real_f + real_u), 3) if real_f + real_u else None,
    "estimated_recall_range": [round(real_f / (real_f + mhi * U), 3), round(real_f / (real_f + mlo * U), 3) if mlo * U + real_f else None],
    "false_alarm_items": sorted(i for i in flag if labels[i]["any_leak"].strip() != "1"),
    "missed_items": sorted(i for i in unfl if labels[i]["any_leak"].strip() == "1"),
    "adjudicated_items": sorted(i for i in labels if labels[i]["notes"].startswith("adjudicated")),
}
print(json.dumps(out, indent=2))
p = Path(args.out or f"results/summaries/{stem}_audit.json")
p.parent.mkdir(parents=True, exist_ok=True)
json.dump(out, open(p, "w"), indent=2)
print("wrote", p)
