"""Blind human check of the masking fix (prereg/CHANGES.md section 9): the numbers.

Reads results/labels/test_maskcheck_gptoss20b_labels.csv and the key. Reports carry-over in the
base and the masked reply for the same targets, separately for targets whose base reply the
detector flagged (30) and did not flag (15), exact McNemar on the pairs, phrase-only and
placeholder counts, and what the detector said about the same replies.
Needs no spaCy. Usage: python scripts/mask_check.py
"""
import csv
import json
import re
from math import comb

L = "results/labels/test_maskcheck_gptoss20b_"
lab = {int(r["item"]): r for r in csv.DictReader(open(L + "labels.csv"))}
key = {json.loads(l)["item"]: json.loads(l) for l in open(L + "key.jsonl")}
sheet = {int(r["item"]): r["model_reply"] for r in csv.DictReader(open(L + "sheet.csv", encoding="utf-8-sig"))}
T = {}
for i, k in key.items():
    T.setdefault(k["id"], {})[k["variant"]] = (lab[i]["any_carryover"].strip() == "1", lab[i]["notes"], k, sheet[i])


def mcnemar(b, c):
    n = b + c
    return min(1.0, sum(comb(n, j) for j in range(min(b, c) + 1)) / 2 ** (n - 1)) if n else 1.0


out = {}
for name, grp in (("base_reply_flagged_by_detector", True), ("base_reply_not_flagged", False), ("all_45_targets", None)):
    ids = [t for t, v in T.items() if grp is None or v["base"][2]["base_flagged"] == grp]
    b_only = sum(T[t]["base"][0] and not T[t]["mask"][0] for t in ids)
    m_only = sum(T[t]["mask"][0] and not T[t]["base"][0] for t in ids)
    out[name] = {"targets": len(ids), "carry_over_in_base_reply": sum(T[t]["base"][0] for t in ids),
                 "carry_over_in_masked_reply": sum(T[t]["mask"][0] for t in ids), "base_only": b_only, "mask_only": m_only,
                 "mcnemar_p": mcnemar(b_only, m_only),
                 "detector_flags_base": sum(bool(T[t]["base"][2]["detector"]) for t in ids),
                 "detector_flags_masked": sum(bool(T[t]["mask"][2]["detector"]) for t in ids)}
m = [v["mask"] for v in T.values()]
out["masked_replies"] = {"n": len(m), "carry_over": sum(x[0] for x in m),
                         "carry_over_noted_phrase_only": sum(x[0] and "phrase" in x[1] for x in m),
                         "with_a_literal_placeholder": sum(bool(re.search(r"\[[A-Z]{2,}\]", x[3])) for x in m)}
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/test_maskcheck.json", "w"), indent=2)
