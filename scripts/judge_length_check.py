"""How much of the style judge's preference is length? (descriptive, added after the results)

For every test pair with a winner: was the winner the shorter draft? And the net preference
again on the pairs whose two drafts differ by at most 20% in word count, where length cannot
decide. Needs no spaCy. Usage: python scripts/judge_length_check.py
"""
import json

rows = [json.loads(l) for l in open("results/style_judge/test_judged.jsonl")]
targets = {json.loads(l)["id"]: json.loads(l) for l in open("data/processed/targets_test.jsonl")}
text = {}
for m in ("gptoss20b", "gptoss120b"):
    for v in ("base", "instruct", "mask", "card"):
        for l in open(f"results/gen/test_{v}_{m}_rlow_run1.jsonl"):
            d = json.loads(l)
            if d["strategy"] == "semantic" and d["k"] == 5:
                text[(m, v, d["id"])] = d["reply"]
            if d["strategy"] == "none" and v == "base":
                text[(m, "none", d["id"])] = d["reply"]
out = {}
for m in ("gptoss20b", "gptoss120b"):
    for kind in ("gold_vs_none", "base_vs_none", "instruct_vs_none", "mask_vs_none", "card_vs_none"):
        first = kind.split("_vs_")[0]
        won_short = n_win = close_w = close_l = close_n = 0
        for r in rows:
            if r["model"] != m or r["kind"] != kind:
                continue
            a = len((targets[r["id"]]["gold_reply"] if first == "gold" else text[(m, first, r["id"])]).split())
            b = len(text[(m, "none", r["id"])].split())
            if r["winner"] != "tie":
                n_win += 1
                won_short += (a < b) == (r["winner"] == first) if a != b else 0
            if min(a, b) >= 0.8 * max(a, b):
                close_n += 1
                close_w += r["winner"] == first
                close_l += r["winner"] == "none"
        out[f"{m}:{kind}"] = {"pairs_with_a_winner": n_win, "winner_is_the_shorter_draft_pct": round(100 * won_short / n_win, 1),
                             "pairs_with_similar_length": close_n, "similar_length_wins": close_w, "similar_length_losses": close_l,
                             "similar_length_net_points": round(100 * (close_w - close_l) / close_n, 1) if close_n else None}
print(json.dumps(out, indent=1))
json.dump(out, open("results/summaries/test_style_judge_length_check.json", "w"), indent=2)
