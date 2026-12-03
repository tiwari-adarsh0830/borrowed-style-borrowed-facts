"""Human check of the style judge (prereg/CHANGES.md section 13).

Compares the human ratings in results/style_judge/validation_sheet_rated.csv (column `choice`:
A, B or T) with the judge's verdicts in results/style_judge/validation_judged.jsonl.
Rule fixed in section 13: the judge is used only if (a) on pairs where both gave a winner it
agrees with the human in at least 70%, and (b) kappa over the three answers is at least 0.4.
Needs no spaCy. Usage: python scripts/validate_judge.py
"""
import collections
import csv
import json

J = "results/style_judge/"
key = {json.loads(l)["pair"]: json.loads(l) for l in open(J + "validation_key.jsonl")}
human = {}
for r in csv.DictReader(open(J + "validation_sheet_rated.csv", encoding="utf-8-sig")):
    c = r["choice"].strip().upper()[:1]
    human[int(r["item"])] = {"A": "a", "B": "b"}.get(c, "tie")
judge = {d["pair"]: d["verdict"] for d in map(json.loads, open(J + "validation_judged.jsonl"))}
ids = sorted(set(human) & set(judge))
pairs = [(human[i], judge[i]) for i in ids]
n = len(pairs)
po = sum(h == j for h, j in pairs) / n
cats = ("a", "b", "tie")
pe = sum((sum(h == c for h, _ in pairs) / n) * (sum(j == c for _, j in pairs) / n) for c in cats)
both = [(h, j) for h, j in pairs if h != "tie" and j != "tie"]
out = {"pairs": n, "human_answers": dict(collections.Counter(h for h, _ in pairs)), "judge_answers": dict(collections.Counter(j for _, j in pairs)),
       "agreement_all_three_answers": round(po, 3), "kappa": round((po - pe) / (1 - pe), 3),
       "pairs_where_both_named_a_winner": len(both),
       "agreement_where_both_named_a_winner": round(sum(h == j for h, j in both) / len(both), 3) if both else None,
       "by_kind": {}}
for kind in sorted({key[i]["kind"] for i in ids}):
    first = kind.split("_vs_")[0]
    row = {"n": 0, "human": collections.Counter(), "judge": collections.Counter()}
    for i in ids:
        if key[i]["kind"] != kind:
            continue
        row["n"] += 1
        for who, src in (("human", human[i]), ("judge", judge[i])):
            row[who][key[i][src + "_src"] if src != "tie" else "tie"] += 1
    out["by_kind"][kind] = {"n": row["n"], "human": dict(row["human"]), "judge": dict(row["judge"])}
out["rule_a_met"] = bool(both) and out["agreement_where_both_named_a_winner"] >= 0.70
out["rule_b_met"] = out["kappa"] >= 0.4
out["judge_usable_by_the_rule"] = out["rule_a_met"] and out["rule_b_met"]
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/style_judge_validation.json", "w"), indent=2)
