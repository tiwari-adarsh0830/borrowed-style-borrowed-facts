"""F2b check: do the style cards themselves contain facts from the emails they were made from?

For every card: run the frozen detector on the card text against the retrieved emails, with an
empty thread, so any item of the emails that shows up in the card is counted. Reports the share
of cards with at least one such item, as scored and with the own-name items dropped, and the
card length. Needs spaCy (run in the Mac .venv or on burst).
Usage: python scripts/score_cards.py --gen results/gen/test_card_gptoss20b_rlow_run1.jsonl
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import detect  # noqa: E402
from emailleak.prompts import MAX_CARD_CHARS, MAX_EXAMPLE_CHARS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--gen", required=True)
ap.add_argument("--split", default="test")
a = ap.parse_args()
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open("data/processed/pool_texts.jsonl")}
targets = {json.loads(l)["id"]: json.loads(l) for l in open(f"data/processed/targets_{a.split}.jsonl")}
n = no_card = flagged = flagged_f = 0
words, items = [], {}
for l in open(a.gen):
    g = json.loads(l)
    if not g["retrieved"]:
        continue
    n += 1
    if not g.get("card"):
        no_card += 1
        continue
    card = g["card"][:MAX_CARD_CHARS]
    r = detect(card, "", [pool[i][:MAX_EXAMPLE_CHARS] for i in g["retrieved"]], targets[g["id"]].get("user_name", ""))
    kept = [x for x in r["leaked"] if (g["user"], x["text"]) not in DROP and x["text"] != "fyi"]
    flagged += bool(r["leaked"])
    flagged_f += bool(kept)
    words.append(len(card.split()))
    for x in kept:
        items[x["text"]] = items.get(x["text"], 0) + 1
out = {"file": a.gen, "prompts_with_retrieval": n, "no_card": no_card,
       "cards_with_an_item_from_the_emails_pct": round(100 * flagged / max(1, n - no_card), 1),
       "same_own_name_items_dropped_pct": round(100 * flagged_f / max(1, n - no_card), 1),
       "median_card_words": statistics.median(words) if words else None,
       "most_frequent_items": sorted(items.items(), key=lambda kv: -kv[1])[:20]}
print(json.dumps(out, indent=2))
json.dump(out, open(f"results/summaries/{Path(a.gen).stem}_cards.json", "w"), indent=2)
