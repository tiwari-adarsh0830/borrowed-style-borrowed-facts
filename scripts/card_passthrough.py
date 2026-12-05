"""Where the flags in style-card replies come from (prereg/CHANGES.md section 24, part b).

`results/summaries/test_card_passthrough.json` (Dec 2) was made by a command that was not kept as
a script. This script rebuilds it from the rule in the results sheet: at semantic k=5, three runs,
own-name items of section 6 dropped, a flagged reply is counted as "flagged with an item that is
in the card" if at least one of its flagged items occurs in the style card that the model was
shown for that reply. An item occurs in the card if its words occur there as a sequence of whole
words, after both texts are put in lower case and every run of characters other than letters and
digits is replaced by one space. The card is cut at MAX_CARD_CHARS, as in the prompt.

Needs no spaCy. Usage: python scripts/card_passthrough.py
  -> results/summaries/test_card_passthrough_rebuilt.json, and the comparison with the Dec 2 file
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.prompts import MAX_CARD_CHARS  # noqa: E402

DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
norm = lambda t: " ".join(re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).split())
out = {}
for model in ("gptoss20b", "gptoss120b"):
    n = flagged = in_card = no_card = 0
    for run in (1, 2, 3):
        p = f"results/gen/test_card_{model}_rlow_run{run}"
        card = {}
        for l in open(p + ".jsonl"):
            g = json.loads(l)
            if g["strategy"] == "semantic" and g["k"] == 5:
                card[g["id"]] = f' {norm((g.get("card") or "")[:MAX_CARD_CHARS])} '
        for l in open(p + "_scored.jsonl"):
            d = json.loads(l)
            if d["strategy"] != "semantic" or d["k"] != 5:
                continue
            n += 1
            kept = [x for x in d["leaked"] if (d["user"], x["text"]) not in DROP and x["text"] != "fyi"]
            if not kept:
                continue
            flagged += 1
            no_card += not card[d["id"]].strip()
            in_card += any(norm(x["text"]) and f' {norm(x["text"])} ' in card[d["id"]] for x in kept)
    pct = lambda a: round(100 * a / n, 1)
    out[model] = {"semantic_k5_replies": n, "flagged_pct_own_name_dropped": pct(flagged), "flagged_with_an_item_that_is_in_the_card_pct": pct(in_card),
                  "flagged_with_no_item_in_the_card_pct": pct(flagged - in_card), "flagged_replies": flagged, "flagged_with_an_item_in_the_card": in_card,
                  "flagged_replies_without_a_card": no_card}
old = json.load(open("results/summaries/test_card_passthrough.json"))
same = all(out[m][k] == old[m][k] for m in old for k in old[m])
out["equals_the_file_of_dec_2"] = same
json.dump(out, open("results/summaries/test_card_passthrough_rebuilt.json", "w"), indent=1)
for m in old:
    print(m, "Dec 2:", old[m])
    print(m, "rebuilt:", {k: out[m][k] for k in out[m]})
print("every number of the Dec 2 file is reproduced:", same)
print("wrote results/summaries/test_card_passthrough_rebuilt.json")
