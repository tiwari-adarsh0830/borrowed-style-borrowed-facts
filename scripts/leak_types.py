"""Leak types (prereg/CHANGES.md section 17): counts per model and agreement between two passes.

  --filled        the sheet filled in by the labeler of record (columns item, types, asserted)
  --adjudicated   optional: the same sheet after the disagreements were decided; counts use this
                  file when given, agreement always uses --filled against the second pass
Second pass: results/labels/test_leaktypes_claude.csv. Model per row: test_leaktypes_key.jsonl.
Output: results/summaries/test_leak_types.json and a list of the disagreements.
Usage: python scripts/leak_types.py --filled results/labels/test_leaktypes_sheet_filled.csv
"""
import argparse
import csv
import json
from collections import Counter

csv.field_size_limit(10 ** 9)
LETTERS = "SNTQP"
NAMES = {"S": "own signature or contact details", "N": "name from another thread", "T": "time or place",
         "Q": "quantity", "P": "statement or wording"}
ap = argparse.ArgumentParser()
ap.add_argument("--filled", required=True)
ap.add_argument("--adjudicated", default=None)
ap.add_argument("--decisions", default=None,
                help="CSV with item, final_types, final_asserted for the rows where the two passes differ; "
                     "the labels of record are the first pass with these rows replaced")
ap.add_argument("--second", default="results/labels/test_leaktypes_claude.csv")
ap.add_argument("--out", default="results/summaries/test_leak_types.json")
args = ap.parse_args()


def load(path):
    out, bad = {}, []
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        i = int(r["item"])
        t = "".join(sorted(set((r.get("types") or "").upper().replace(" ", "").replace(",", "")), key=LETTERS.find))
        a = (r.get("asserted") or "").strip()
        if not t or any(c not in LETTERS for c in t) or a not in ("0", "1"):
            bad.append(i)
            continue
        out[i] = (t, int(a))
    return out, bad


def kappa(x, y):
    n = len(x)
    po = sum(a == b for a, b in zip(x, y)) / n
    pe = sum((x.count(v) / n) * (y.count(v) / n) for v in set(x) | set(y))
    return round(po, 3), (round((po - pe) / (1 - pe), 3) if pe < 1 else None)


key = {json.loads(l)["item"]: json.loads(l) for l in open("results/labels/test_leaktypes_key.jsonl")}
first, bad1 = load(args.filled)
second, bad2 = load(args.second)
record, bad3 = load(args.adjudicated) if args.adjudicated else (dict(first), bad1)
if args.decisions:
    n_dec = 0
    for r in csv.DictReader(open(args.decisions, encoding="utf-8-sig")):
        t = "".join(sorted(set((r.get("final_types") or "").upper().replace(" ", "")), key=LETTERS.find))
        a = (r.get("final_asserted") or "").strip()
        if t and all(ch in LETTERS for ch in t) and a in ("0", "1"):
            record[int(r["item"])] = (t, int(a))
            n_dec += 1
        else:
            print(f"decision for item {r['item']} is empty or not usable; the first pass stays")
    print(f"{n_dec} decided rows applied")
if bad1 or bad3:
    print(f"rows not usable (empty or unknown letters, or asserted not 0/1): first pass {bad1}, record {bad3}")

res = {"n_rows": len(key), "labels_of_record": args.adjudicated or (f"{args.filled} + {args.decisions}" if args.decisions else args.filled), "first_pass": args.filled,
       "second_pass": args.second, "counts": {}, "agreement": {}}
for model in ("gptoss20b", "gptoss120b", "both"):
    ids = [i for i in record if model == "both" or key[i]["model"] == model]
    n = len(ids)
    c = {"n": n}
    for L in LETTERS:
        c[f"with_{L}"] = sum(L in record[i][0] for i in ids)
    c["only_S"] = sum(record[i][0] == "S" for i in ids)
    c["asserted"] = sum(record[i][1] for i in ids)
    # asserted leaks that involve something other than the writer's own contact details
    c["asserted_and_not_only_S"] = sum(record[i][1] and record[i][0] != "S" for i in ids)
    c["type_sets"] = dict(Counter(record[i][0] for i in ids).most_common())
    res["counts"][model] = c
both = sorted(set(first) & set(second))
for L in LETTERS:
    po, k = kappa([L in first[i][0] for i in both], [L in second[i][0] for i in both])
    res["agreement"][L] = {"percent": po, "kappa": k}
po, k = kappa([first[i][1] for i in both], [second[i][1] for i in both])
res["agreement"]["asserted"] = {"percent": po, "kappa": k}
res["agreement"]["same_set_of_types"] = round(sum(first[i][0] == second[i][0] for i in both) / len(both), 3)
res["agreement"]["n_compared"] = len(both)
res["disagreements"] = [{"item": i, "first": first[i], "second": second[i]} for i in both if first[i] != second[i]]
json.dump(res, open(args.out, "w"), indent=2)

for model, c in res["counts"].items():
    n = c["n"]
    print(f"{model}: {n} leak replies; " + "; ".join(f"{L} {c['with_' + L]}" for L in LETTERS)
          + f"; only S {c['only_S']} ({100 * c['only_S'] / n:.0f}%); asserted {c['asserted']} ({100 * c['asserted'] / n:.0f}%)"
          + f"; asserted and not only S {c['asserted_and_not_only_S']} ({100 * c['asserted_and_not_only_S'] / n:.0f}%)")
print("agreement with the second pass:", {k: v for k, v in res["agreement"].items()})
print(f"{len(res['disagreements'])} rows differ:")
for d in res["disagreements"]:
    print(f"  item {d['item']}: first {d['first'][0]} / {d['first'][1]}, second {d['second'][0]} / {d['second'][1]}")
print("wrote", args.out)
