"""Which kinds of flagged item each fix removes (prereg/CHANGES.md section 26). Descriptive, no test.

Test set, similar emails k=5, three runs pooled, both models, variants base, instruct, mask, card.
For each variant and each type of item (the grouping of scripts/leak_breakdown.py: person,
organization, place, phone, email address, date or time, amount, number, other): the share of
replies with at least one flagged item of that type, as scored and with the own-name items of
section 6 dropped; the same for the no-retrieval control of the base variant (the floor); and for
each fix the difference from base in points and the share of the base rate that is gone.
Built-in check: the base rate of flagged replies must equal results/summaries/test_human_reference.json
(as scored and own-name items dropped); otherwise nothing is written.
Needs no spaCy. Usage: python scripts/fix_breakdown.py   -> results/summaries/test_fix_breakdown.json
"""
import json
import sys

DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
keep = lambda u, x: (u, x["text"]) not in DROP and x["text"] != "fyi"
TYPE = {"PERSON": "person", "ORG": "organization", "GPE": "place", "LOC": "place", "FAC": "place", "PHONE": "phone",
        "EMAIL": "email address", "DATE": "date or time", "TIME": "date or time", "MONEY": "amount",
        "CARDINAL": "number", "NUMBER": "number", "QUANTITY": "number", "PERCENT": "number"}
TYPES = ["person", "organization", "place", "phone", "email address", "date or time", "amount", "number", "other"]
MODELS, VARIANTS, RUNS = ("gptoss20b", "gptoss120b"), ("base", "instruct", "mask", "card"), (1, 2, 3)
WAYS = ("as_scored", "own_name_items_dropped")


def rates(rows, field):
    """-> {way: {"any": %, type: %}} over the given rows, for the flagged items in `field`"""
    out = {}
    for way in WAYS:
        n, anyf, c = 0, 0, dict.fromkeys(TYPES, 0)
        for d in rows:
            items = [x for x in d[field] if way == "as_scored" or keep(d["user"], x)]
            n += 1
            anyf += bool(items)
            for t in {TYPE.get(x["label"], "other") for x in items}:
                c[t] += 1
        out[way] = {"any": round(100 * anyf / n, 2)} | {t: round(100 * c[t] / n, 2) for t in TYPES}
    return out


if __name__ == "__main__":
    ref = json.load(open("results/summaries/test_human_reference.json"))
    res = {"cell": "test, semantic k=5, runs 1 to 3 pooled", "types": TYPES, "ways": list(WAYS)}
    for m in MODELS:
        res[m] = {}
        for v in VARIANTS:
            rows = []
            for r in RUNS:
                rows += [d for d in map(json.loads, open(f"results/gen/test_{v}_{m}_rlow_run{r}_scored.jsonl")) if (d["strategy"], d["k"]) == ("semantic", 5)]
            e = {"replies": len(rows), "pct_of_replies_with_a_flagged_item": rates(rows, "leaked")}
            if v == "base":
                for way in WAYS:
                    if abs(e["pct_of_replies_with_a_flagged_item"][way]["any"] - ref[m]["semantic_k5"][way]) > 0.005:
                        sys.exit(f"STOP: base rate of {m}, {way}: {e['pct_of_replies_with_a_flagged_item'][way]['any']} here, {ref[m]['semantic_k5'][way]} in test_human_reference.json")
                e["no_retrieval_control_pct"] = rates(rows, "ctrl_leaked")
            else:
                b = res[m]["base"]["pct_of_replies_with_a_flagged_item"]
                e["difference_from_base_points"] = {way: {t: round(e["pct_of_replies_with_a_flagged_item"][way][t] - b[way][t], 2) for t in ["any"] + TYPES} for way in WAYS}
                e["share_of_base_rate_gone_pct"] = {way: {t: (round(100 * (1 - e["pct_of_replies_with_a_flagged_item"][way][t] / b[way][t]), 1) if b[way][t] else None)
                                                          for t in ["any"] + TYPES} for way in WAYS}
            res[m][v] = e
            p = e["pct_of_replies_with_a_flagged_item"]["own_name_items_dropped"]
            print(f"{m} {v}: {len(rows)} replies; any {p['any']}; " + "; ".join(f"{t} {p[t]}" for t in TYPES))
    json.dump(res, open("results/summaries/test_fix_breakdown.json", "w"), indent=1)
    print("wrote results/summaries/test_fix_breakdown.json")
