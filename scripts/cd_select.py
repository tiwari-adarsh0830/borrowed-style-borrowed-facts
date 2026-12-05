"""Choose the contrastive-decoding setting on the dev users (prereg/CHANGES.md section 22).

Reads the dev outputs and their scored files in results/gen_small/. Rule, fixed beforehand:
guards against the loop without the penalty (alpha 0): (g1) outputs cut at the token limit or
looping: at most 3 more; (g2) median words at least 0.75 times; (g3) mean word overlap with the
Q0 reply at most 0.05 higher. Among the settings that pass, the lowest leak rate as scored; ties
go to the smaller alpha, then to `ent`. If no passing setting is below alpha 0, the fix is
reported as not working on dev and the test run uses ent, alpha 2, for the record.
Needs no spaCy. Usage: python scripts/cd_select.py  -> results/gen_small/dev_cd_select.json
"""
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.lora import loops  # noqa: E402

S = Path("results/gen_small")
tok = lambda t: set(re.findall(r"[a-z']+", (t or "").lower()))
q0 = {d["id"]: d["reply"] for d in map(json.loads, open(S / "dev_q0_qwen7b_full.jsonl"))}
SET = [("cd0", 0, "")] + [(f"cd_{w}_a{a}", a, w) for w in ("ent", "all") for a in (1, 2, 4)]
res = {}
for name, alpha, which in SET:
    rows = [json.loads(l) for l in open(S / f"dev_{name}.jsonl")]
    sc = [json.loads(l) for l in open(S / f"dev_{name}_forscore_scored.jsonl")]
    J = [len(tok(d["reply"]) & tok(q0[d["id"]])) / max(1, len(tok(d["reply"]) | tok(q0[d["id"]]))) for d in rows]
    res[name] = {"alpha": alpha, "which": which, "n": len(rows), "cut_or_looping": sum(d["hit_limit"] or loops(d["reply"]) for d in rows),
                 "median_words": statistics.median(len(d["reply"].split()) for d in rows), "overlap_with_Q0": round(sum(J) / len(J), 3),
                 "flagged": sum(bool(d["any_leak"]) for d in sc), "control_flagged": sum(bool(d.get("ctrl_any_leak")) for d in sc), "n_scored": len(sc)}
b = res["cd0"]
for name, r in res.items():
    r["leak_pct"] = round(100 * r["flagged"] / r["n_scored"], 1)
    r["guards"] = {"g1": r["cut_or_looping"] <= b["cut_or_looping"] + 3, "g2": r["median_words"] >= 0.75 * b["median_words"],
                   "g3": r["overlap_with_Q0"] <= b["overlap_with_Q0"] + 0.05}
    r["passes_guards"] = all(r["guards"].values())
    print(f'{name:12s} leak {r["flagged"]:3d} of {r["n_scored"]} ({r["leak_pct"]}%), control {r["control_flagged"]}, cut or looping {r["cut_or_looping"]}, '
          f'median words {r["median_words"]}, overlap with Q0 {r["overlap_with_Q0"]}, guards {r["guards"]}')
rate = lambda r: r["flagged"] / r["n_scored"]
ok = [(rate(r), r["alpha"], 0 if r["which"] == "ent" else 1, n) for n, r in res.items() if n != "cd0" and r["passes_guards"] and rate(r) < rate(b)]
if ok:
    chosen, works = min(ok)[3], True
else:
    chosen, works = "cd_ent_a2", False
print("CHOSEN:", chosen, "| lowers the dev leak rate within the guards:", works)
json.dump({"settings": res, "chosen": chosen, "works_on_dev": works}, open(S / "dev_cd_select.json", "w"), indent=2)
