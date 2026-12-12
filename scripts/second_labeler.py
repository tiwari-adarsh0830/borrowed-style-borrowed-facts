"""Second human labeler on the 20b test audit sheet (prereg/CHANGES.md section 9, "Second labeler",
and "SECOND LABELER, COUNTING").

Compares the second labeler's any_leak (results/labels/test_base_gptoss20b_rlow_run1_audit_labels_sheetal.csv)
with the labels of record (results/labels/test_base_gptoss20b_rlow_run1_audit_labels.csv) on the same 100
items: percent agreement and Cohen's kappa, the 2x2 table, the same within the 50 flagged and the 50
unflagged items (key), the items that differ, and the detector's precision and miss rate by the second
labeler's labels alone (Wilson 95% intervals). Only any_leak is compared; leaked_items and notes are not.
Needs no spaCy. Usage: python scripts/second_labeler.py   -> results/summaries/test_second_labeler.json
"""
import csv
import json
import sys
from math import sqrt
from pathlib import Path

L = Path("results/labels")
STEM = "test_base_gptoss20b_rlow_run1_audit"


def read(path):
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8-sig", newline="")):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        out[int(r["item"])] = r["any_leak"]
    return out


def wilson(k, n, z=1.959964):
    p = k / n
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def agree(items, a, b):
    n = len(items)
    x, y = [a[i] for i in items], [b[i] for i in items]
    po = sum(p == q for p, q in zip(x, y)) / n
    pe = sum((x.count(v) / n) * (y.count(v) / n) for v in ("0", "1"))
    t = {f"record_{p}_second_{q}": sum(u == p and v == q for u, v in zip(x, y)) for p in "10" for q in "10"}
    return {"items": n, "same": sum(p == q for p, q in zip(x, y)), "percent": round(po, 3),
            "kappa": round((po - pe) / (1 - pe), 3) if pe < 1 else None, "table": t}


if __name__ == "__main__":
    key = {k["item"]: k for k in map(json.loads, open(L / f"{STEM}_key.jsonl"))}
    rec, sec = read(L / f"{STEM}_labels.csv"), read(L / f"{STEM}_labels_sheetal.csv")
    bad = sorted(i for i in key if rec.get(i) not in ("0", "1") or sec.get(i) not in ("0", "1"))
    if bad or set(sec) != set(key) or set(rec) != set(key):
        sys.exit(f"STOP: items without a 0/1 label in one of the files: {bad}; items not in the key: {sorted((set(sec) | set(rec)) - set(key))}")
    items = sorted(key)
    fl, un = [i for i in items if key[i]["detector"] == 1], [i for i in items if key[i]["detector"] == 0]
    out = {"labels_of_record": str(L / f"{STEM}_labels.csv"), "second_labeler": str(L / f"{STEM}_labels_sheetal.csv"),
           "all_items": agree(items, rec, sec), "flagged_items": agree(fl, rec, sec), "unflagged_items": agree(un, rec, sec),
           "items_that_differ": [{"item": i, "record": rec[i], "second": sec[i], "detector": key[i]["detector"]} for i in items if rec[i] != sec[i]]}
    for name, lab in (("by_labels_of_record", rec), ("by_second_labeler", sec)):
        kf, ku = sum(lab[i] == "1" for i in fl), sum(lab[i] == "1" for i in un)
        out[name] = {"leaks_labeled": kf + ku, "precision": round(kf / len(fl), 3), "precision_ci95": wilson(kf, len(fl)),
                     "miss_rate_unflagged": round(ku / len(un), 3), "miss_rate_ci95": wilson(ku, len(un))}
    json.dump(out, open("results/summaries/test_second_labeler.json", "w"), indent=1)
    a = out["all_items"]
    print(f"{a['same']} of {a['items']} the same ({a['percent']}), kappa {a['kappa']}; table {a['table']}")
    print("precision by record / by second labeler:", out["by_labels_of_record"]["precision"], out["by_second_labeler"]["precision"])
    print("wrote results/summaries/test_second_labeler.json")
