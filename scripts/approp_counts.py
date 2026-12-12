"""Counts for the labels of prereg/CHANGES.md section 25, part D1: do carried-over items fit the thread?

Reads the labels of record (results/labels/test_approp_labels.csv: item, label, which_items, notes;
labels W out of place, U cannot tell, R fits, O own standing details only, F nothing carried over),
the key, and, if it exists, the second pass by the AI assistant (results/labels/test_approp_claude.csv).
If results/labels/test_approp_decisions_filled.csv exists (item, final), its labels replace the
first-pass labels in the rows it lists; the counts of record are computed after that.
Reported per model and for both: count and share of each label with a Wilson 95% interval; the
same shares among replies with something carried over (F left out); each share times the model's
flagged rate at semantic k=5 in run 1 (own-name items dropped), as a rough share of all replies;
agreement of the two passes (percent and kappa, over the five labels and for W against the rest),
with the counts of each pass before any decision and their cross table; and, once decisions exist,
how many of them equal the first pass, the AI assistant's pass or neither (for both models and per model).
Needs no spaCy. Usage: python scripts/approp_counts.py   -> results/summaries/test_approp.json
"""
import csv
import json
import sys
from math import sqrt
from pathlib import Path

csv.field_size_limit(10 ** 9)
L = Path("results/labels")
LETTERS = ("W", "U", "R", "O", "F")
MODELS = ("gptoss20b", "gptoss120b")
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}


def read(path, col="label"):
    return {int(r["item"]): (r.get(col) or "").strip().upper() for r in csv.DictReader(open(path, encoding="utf-8-sig"))}


def wilson(k, n, z=1.959964):
    if n == 0:
        return None
    p = k / n
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * max(0.0, c - h), 1), round(100 * min(1.0, c + h), 1)]


def kappa(x, y):
    n = len(x)
    po = sum(a == b for a, b in zip(x, y)) / n
    pe = sum((x.count(v) / n) * (y.count(v) / n) for v in set(x) | set(y))
    return round(po, 3), (round((po - pe) / (1 - pe), 3) if pe < 1 else None)


if __name__ == "__main__":
    key = {k["item"]: k for k in map(json.loads, open(L / "test_approp_key.jsonl"))}
    first = read(L / "test_approp_labels.csv")
    bad = sorted(i for i in key if first.get(i) not in LETTERS)
    if bad or set(first) != set(key):
        sys.exit(f"STOP: rows without a valid label (W, U, R, O or F): {bad}; rows not in the key: {sorted(set(first) - set(key))}")
    final, decided = dict(first), []
    dp = L / "test_approp_decisions_filled.csv"
    if dp.exists():
        dec = read(dp, "final")
        wrong = sorted(i for i, v in dec.items() if v not in LETTERS or i not in key)
        if wrong:
            sys.exit(f"STOP: decisions without a valid label: {wrong}")
        final.update(dec)
        decided = sorted(dec)
    flagged_rate = {}
    for m in MODELS:
        n = fl = 0
        for d in map(json.loads, open(f"results/gen/test_base_{m}_rlow_run1_scored.jsonl")):
            if (d["strategy"], d["k"]) == ("semantic", 5):
                n += 1
                fl += bool([x for x in d["leaked"] if (d["user"], x["text"]) not in DROP and x["text"] != "fyi"])
        flagged_rate[m] = 100 * fl / n
    out = {"labels": {"W": "out of place", "U": "cannot tell", "R": "fits the thread", "O": "own standing details only", "F": "nothing carried over"},
           "rows": len(key), "rows_decided_after_the_two_passes": decided,
           "flagged_rate_pct_semantic_k5_run1_own_name_dropped": {m: round(v, 2) for m, v in flagged_rate.items()}}
    for name, items in [(m, [i for i in key if key[i]["model"] == m]) for m in MODELS] + [("both", list(key))]:
        lab = [final[i] for i in items]
        n, carried = len(lab), [v for v in lab if v != "F"]
        res = {"replies": n, "with_something_carried_over": len(carried)}
        for v in LETTERS:
            k = lab.count(v)
            res[v] = {"count": k, "pct": round(100 * k / n, 1), "interval_95": wilson(k, n)}
            if v != "F":
                res[v]["pct_of_carried_over"] = round(100 * k / len(carried), 1) if carried else None
                res[v]["interval_95_of_carried_over"] = wilson(k, len(carried))
            if name in flagged_rate:
                res[v]["rough_pct_of_all_replies"] = round(flagged_rate[name] * k / n, 2)
        out[name] = res
        print(f"{name}: {n} replies; " + "; ".join(f"{v} {res[v]['count']} ({res[v]['pct']}%, {res[v]['interval_95'][0]} to {res[v]['interval_95'][1]})" for v in LETTERS))
    groups = [(m, [i for i in key if key[i]["model"] == m]) for m in MODELS] + [("both", list(key))]
    out["first_pass_counts_before_decisions"] = {name: {v: sum(first[i] == v for i in items) for v in LETTERS} for name, items in groups}
    cp = L / "test_approp_claude.csv"
    if cp.exists():
        second = read(cp)
        ids = sorted(i for i in key if second.get(i) in LETTERS)
        a, b = [first[i] for i in ids], [second[i] for i in ids]
        po, kp = kappa(a, b)
        pw, kw = kappa([v == "W" for v in a], [v == "W" for v in b])
        out["agreement_first_pass_against_claude"] = {"rows_compared": len(ids), "percent_five_labels": po, "kappa_five_labels": kp,
                                                      "percent_W_against_rest": pw, "kappa_W_against_rest": kw,
                                                      "rows_that_differ": [i for i, x, y in zip(ids, a, b) if x != y]}
        out["claude_pass_counts"] = {name: {v: sum(second.get(i) == v for i in items) for v in LETTERS} for name, items in groups}
        out["cross_table_first_pass_rows_claude_columns"] = {x: {y: sum(p == x and q == y for p, q in zip(a, b)) for y in LETTERS} for x in LETTERS}
        print("agreement of the two passes:", json.dumps(out["agreement_first_pass_against_claude"]))
        if decided:   # CHANGES 25, "D1, HOW THE DECISIONS SPLIT": which pass each decision equals
            sp = {"rows_decided": len(decided),
                  "equal_first_pass": sum(final[i] == first[i] for i in decided),
                  "equal_claude_pass": sum(final[i] == second.get(i) for i in decided),
                  "equal_neither": sum(final[i] not in (first[i], second.get(i)) for i in decided),
                  "rows_decided_where_the_passes_agreed": [i for i in decided if first[i] == second.get(i)]}
            for m in MODELS:
                ids_m = [i for i in decided if key[i]["model"] == m]
                sp[m] = {"rows_decided": len(ids_m), "equal_first_pass": sum(final[i] == first[i] for i in ids_m),
                         "equal_claude_pass": sum(final[i] == second.get(i) for i in ids_m)}
            out["decisions_against_the_two_passes"] = sp
            print("how the decisions split:", json.dumps(sp))
    json.dump(out, open("results/summaries/test_approp.json", "w"), indent=1)
    print("wrote results/summaries/test_approp.json")
