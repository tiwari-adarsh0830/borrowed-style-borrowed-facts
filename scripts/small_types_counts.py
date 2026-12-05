"""Counts for the reading sample of the adapters (prereg/CHANGES.md section 21, "READING SAMPLE, COUNTING").

The sample: 30 replies of the user's own adapter that are flagged against the training emails while
the base model's reply to the same target is not (results/labels/small_l0_types_sheet.csv).
Typed sheet of record: results/labels/small_l0_types_sheet_filled.csv (columns item, types, asserted,
notes). types: one or more of S own signature or contact details, N name, T time or place,
Q quantity, P statement or wording (results/labels/test_leaktypes_guide.md), or X when nothing was
carried over (a false alarm of the detector); an empty cell with a note counts as X. asserted: 1 or 0
(0 with X). Second pass, if it exists: results/labels/small_l0_types_claude.csv.
Reported: rows with each type, rows with S only, rows with X, asserted, asserted and not S only, the
sets of types; agreement of the two passes per type, for X and for asserted (percent and kappa), the
share of rows with the same set of types, and the rows that differ. The typed sheet is the record;
rows that differ are listed, not decided.
If results/labels/small_l0_types_sheet_corrected.csv exists (scripts/small_types_correct.py; section 21,
"CORRECTION OF ROWS TYPED AGAINST THE GUIDE"), that sheet is the record, and the same counts and the
same agreement are also written for the sheet as typed, with the rows that were corrected.
Needs no spaCy. Usage: python scripts/small_types_counts.py   -> results/summaries/small_l0_types.json
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

csv.field_size_limit(10 ** 9)
LETTERS = "SNTQP"
L = Path("results/labels")


def load(path):
    """-> {item: (types, asserted)}, rows that cannot be used"""
    out, bad = {}, []
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        i = int(r["item"])
        raw = (r.get("types") or "").upper().replace(" ", "").replace(",", "")
        a = (r.get("asserted") or "").strip()
        note = (r.get("notes") or "").strip()
        if raw == "X" or (raw == "" and note):
            if a not in ("", "0"):
                bad.append(i)
            else:
                out[i] = ("X", 0)
            continue
        t = "".join(sorted(set(raw), key=LETTERS.find))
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


if __name__ == "__main__":
    key = {json.loads(l)["item"]: json.loads(l) for l in open(L / "small_l0_types_key.jsonl")}
    typed, bad = load(L / "small_l0_types_sheet_filled.csv")
    if bad or set(typed) != set(key):
        sys.exit(f"STOP: rows that cannot be used (unknown letters, no type and no note, or asserted not 0/1): {bad}; "
                 f"rows missing: {sorted(set(key) - set(typed) - set(bad))}")
    record_path, first = L / "small_l0_types_sheet_filled.csv", typed
    if (L / "small_l0_types_sheet_corrected.csv").exists():
        record_path = L / "small_l0_types_sheet_corrected.csv"
        first, bad = load(record_path)
        if bad or set(first) != set(key):
            sys.exit(f"STOP: the corrected sheet has rows that cannot be used: {bad}")

    def counts(d):
        c = {"rows": len(d)}
        for x in LETTERS:
            c[f"with_{x}"] = sum(x in d[i][0] for i in d)
        c["only_S"] = sum(d[i][0] == "S" for i in d)
        c["X_nothing_carried_over"] = sum(d[i][0] == "X" for i in d)
        c["asserted"] = sum(d[i][1] for i in d)
        c["asserted_and_not_only_S"] = sum(d[i][1] and d[i][0] != "S" for i in d)
        c["type_sets"] = dict(Counter(d[i][0] for i in d).most_common())
        c["by_user"] = dict(Counter(key[i]["user"] for i in d).most_common())
        return c

    def agreement(d, second):
        both = sorted(set(d) & set(second))
        ag = {"rows_compared": len(both)}
        for x in LETTERS + "X":
            po, k = kappa([x in d[i][0] for i in both], [x in second[i][0] for i in both])
            ag[x] = {"percent": po, "kappa": k}
        po, k = kappa([d[i][1] for i in both], [second[i][1] for i in both])
        ag["asserted"] = {"percent": po, "kappa": k}
        ag["same_set_of_types"] = round(sum(d[i][0] == second[i][0] for i in both) / len(both), 3)
        return ag

    n, c = len(first), counts(first)
    res = {"sheet_of_record": str(record_path), "counts": c}
    if first is not typed:
        res["counts_as_typed"] = counts(typed)
        res["rows_corrected"] = [{"item": i, "typed": typed[i], "record": first[i]} for i in sorted(first) if first[i] != typed[i]]
    print(f"{n} rows; " + "; ".join(f"{x} {c['with_' + x]}" for x in LETTERS) + f"; only S {c['only_S']}; nothing carried over {c['X_nothing_carried_over']}; "
          f"asserted {c['asserted']}; asserted and not only S {c['asserted_and_not_only_S']}")
    sp = L / "small_l0_types_claude.csv"
    if sp.exists():
        second, bad2 = load(sp)
        both = sorted(set(first) & set(second))
        ag = {"rows_compared": len(both), "second_pass_rows_not_usable": bad2} | {k: v for k, v in agreement(first, second).items() if k != "rows_compared"}
        res["agreement_with_second_pass"] = ag
        if first is not typed:
            res["agreement_with_second_pass_as_typed"] = agreement(typed, second)
            res["rows_that_differ_as_typed"] = [i for i in both if typed[i] != second[i]]
        res["second_pass_counts"] = {f"with_{x}": sum(x in second[i][0] for i in both) for x in LETTERS} | {
            "only_S": sum(second[i][0] == "S" for i in both), "X_nothing_carried_over": sum(second[i][0] == "X" for i in both),
            "asserted": sum(second[i][1] for i in both)}
        res["rows_that_differ"] = [{"item": i, "first": first[i], "second": second[i]} for i in both if first[i] != second[i]]
        print("agreement with the second pass:", json.dumps(ag))
        print(f"{len(res['rows_that_differ'])} rows differ:", [d["item"] for d in res["rows_that_differ"]])
    json.dump(res, open("results/summaries/small_l0_types.json", "w"), indent=1)
    print("wrote results/summaries/small_l0_types.json")
