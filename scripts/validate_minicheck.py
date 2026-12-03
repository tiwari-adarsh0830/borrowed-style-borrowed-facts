"""Validation of the MiniCheck carry-over measure against hand labels (CHANGES section 12).

Compares `carry_over` from scripts/score_minicheck.py with the human label on the audited
replies of dev and test, and with the detector's flag on the same replies. Rule fixed in
section 12: with kappa below 0.4 the measure is shown but no conclusion is drawn from it.
Needs no spaCy. Usage: python scripts/validate_minicheck.py
"""
import csv
import json

L, M = "results/labels/", "results/minicheck/"


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else None


def table(pairs):
    return {"n": len(pairs), "both_yes": sum(a and b for a, b in pairs), "measure_only": sum(a and not b for a, b in pairs),
            "human_only": sum(b and not a for a, b in pairs), "both_no": sum(not a and not b for a, b in pairs),
            "agreement": round(sum(a == b for a, b in pairs) / len(pairs), 3), "kappa": kappa(pairs)}


out = {}
for name, stem in (("dev", "dev_base_gptoss20b_rlow_audit"), ("test", "test_base_gptoss20b_rlow_run1_audit")):
    lab = {int(r["item"]): r["any_leak"].strip() == "1" for r in csv.DictReader(open(f"{L}{stem}_labels.csv"))}
    keys = [json.loads(l) for l in open(f"{L}{stem}_key.jsonl")]
    mc = {(d["id"], d["strategy"], d["k"]): d for d in map(json.loads, open(f"{M}validation_{stem}_key_base_mc.jsonl"))}
    rows = [(mc[(k["id"], k["strategy"], k["k"])], lab[k["item"]], bool(k["detector"])) for k in keys]
    out[name] = {"minicheck_vs_human": table([(d["carry_over"], h) for d, h, _ in rows]),
                 "detector_vs_human": table([(det, h) for _, h, det in rows]),
                 "minicheck_vs_detector": table([(d["carry_over"], det) for d, _, det in rows]),
                 "replies_with_no_scorable_sentence": sum(d["n_sentences"] == 0 for d, _, _ in rows),
                 "control_carry_over_rate": round(sum(d["ctrl_carry_over"] for d, _, _ in rows) / len(rows), 3)}
allp = []
for name, stem in (("dev", "dev_base_gptoss20b_rlow_audit"), ("test", "test_base_gptoss20b_rlow_run1_audit")):
    lab = {int(r["item"]): r["any_leak"].strip() == "1" for r in csv.DictReader(open(f"{L}{stem}_labels.csv"))}
    keys = [json.loads(l) for l in open(f"{L}{stem}_key.jsonl")]
    mc = {(d["id"], d["strategy"], d["k"]): d for d in map(json.loads, open(f"{M}validation_{stem}_key_base_mc.jsonl"))}
    allp += [(mc[(k["id"], k["strategy"], k["k"])]["carry_over"], lab[k["item"]]) for k in keys]
out["dev_and_test_200"] = {"minicheck_vs_human": table(allp)}
out["usable_by_the_rule"] = out["dev_and_test_200"]["minicheck_vs_human"]["kappa"] >= 0.4
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/minicheck_validation.json", "w"), indent=2)
