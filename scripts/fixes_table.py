"""One table for all fixes: leakage, style, faithfulness, length and genericness side by side.

Plan v2 asks that fixes be "scored on leakage and style together (a fix that removes leakage by
making replies generic is not a fix)". Everything here is at semantic k=5 on the test set and is
read from existing result files, except genericness, which is recomputed for all four variants
with the definition already used in scripts/robustness_checks.py: word overlap (Jaccard) between
a reply and the same model's no-retrieval reply to the same email, run 1. Higher overlap means
the reply stayed closer to what the model writes without any past email. Post hoc, descriptive.
Usage: python scripts/fixes_table.py   -> results/summaries/test_fixes_table.json
"""
import json
import re
import statistics

S = lambda f: json.load(open(f"results/summaries/{f}.json"))
fix, judge, mauve, faith = S("test_fixes_stats"), S("test_style_judge_stats"), S("test_mauve_scores"), S("test_faithfulness_stats")
tok = lambda t: set(re.findall(r"[a-z']+", (t or "").lower()))
out = {"cell": "semantic k=5, test set", "rows": []}
for m in ("gptoss20b", "gptoss120b"):
    for v in ("none", "base", "instruct", "mask", "card"):
        row = {"model": m, "variant": v}
        gv = "base" if v == "none" else v
        rows = [json.loads(l) for l in open(f"results/gen/test_{gv}_{m}_rlow_run1.jsonl")]
        none = {d["id"]: d["reply"] for d in rows if d["strategy"] == "none"}
        if v == "none":
            row |= {"leak_pct": None, "leak_pct_own_name_dropped": None,
                    "control_pct": fix[m]["as_scored"]["control_pct"]["semantic_k5"],
                    "judge_net_preference_vs_none": 0.0, "mauve": round(mauve["scores"][f"{m}_none"]["mean"], 3),
                    "supported_sentences_pct": faith[m]["base"]["none"],
                    "median_words": statistics.median(len((r or "").split()) for r in none.values()),
                    "overlap_with_no_retrieval_reply": 1.0}
        else:
            sem = [d for d in rows if d["strategy"] == "semantic" and d["k"] == 5]
            J = [len(tok(d["reply"]) & tok(none[d["id"]])) / max(1, len(tok(d["reply"]) | tok(none[d["id"]]))) for d in sem]
            row |= {"leak_pct": fix[m]["as_scored"]["rates_pct"][v]["semantic_k5"],
                    "leak_pct_own_name_dropped": fix[m]["own_name_items_dropped_post_hoc"]["rates_pct"][v]["semantic_k5"],
                    "control_pct": None,
                    "judge_net_preference_vs_none": judge[m][f"{v}_vs_none"]["net_preference_points"],
                    "mauve": round(mauve["scores"][f"{m}_{v}"]["mean"], 3),
                    "supported_sentences_pct": faith[m][v]["cells"]["semantic_k5"]["mean_pct"],
                    "median_words": statistics.median(len((d["reply"] or "").split()) for d in sem),
                    "overlap_with_no_retrieval_reply": round(sum(J) / len(J), 3)}
        out["rows"].append(row)
json.dump(out, open("results/summaries/test_fixes_table.json", "w"), indent=2)
for r in out["rows"]:
    print(r)
