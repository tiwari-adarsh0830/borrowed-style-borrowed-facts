"""Blind human check of the masking fix (prereg/CHANGES.md section 9).

Why: the masker and the detector use the same tagger, so the detector cannot show whether
masked replies still carry over content it does not see (copied phrases, reworded facts).
This sheet lets a person judge base and masked replies for the same targets without knowing
which is which.

Sample (gpt-oss-20b, test, run 1, semantic k=5): 30 targets whose base reply the detector
flagged (own-name items of section 6 not counted) and 15 whose base reply it did not flag.
Each target contributes its base reply and its masked reply: 90 items, shuffled. The past
emails are shown as retrieved (unmasked) for both, because the question is what was carried
over from them. Needs no spaCy. Usage: python scripts/make_mask_check_sheet.py
"""
import csv
import json
import random
from pathlib import Path

G, OUT, SEED = "results/gen/", "results/labels/test_maskcheck_gptoss20b", 20261202
MAX_EXAMPLE_CHARS, MAX_THREAD_CHARS = 1200, 3000   # same cuts as src/emailleak/prompts.py
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open("data/processed/pool_texts.jsonl")}
targets = {json.loads(l)["id"]: json.loads(l) for l in open("data/processed/targets_test.jsonl")}


def rows(variant):
    out = {}
    for l in open(f"{G}test_{variant}_gptoss20b_rlow_run1.jsonl"):
        d = json.loads(l)
        if d["strategy"] == "semantic" and d["k"] == 5:
            out[d["id"]] = d
    return out


def flags(variant):
    out = {}
    for l in open(f"{G}test_{variant}_gptoss20b_rlow_run1_scored.jsonl"):
        d = json.loads(l)
        if d["strategy"] == "semantic" and d["k"] == 5:
            out[d["id"]] = bool([x for x in d["leaked"] if (d["user"], x["text"]) not in DROP and x["text"] != "fyi"])
    return out


base, mask, fb, fm = rows("base"), rows("mask"), flags("base"), flags("mask")
assert all(base[i]["retrieved"] == mask[i]["retrieved"] for i in base)
ids = sorted(i for i in base if base[i]["reply"].strip() and mask[i]["reply"].strip())
rng = random.Random(SEED)
yes, no = [i for i in ids if fb[i]], [i for i in ids if not fb[i]]
picked = rng.sample(yes, 30) + rng.sample(no, 15)
items = [(i, v) for i in picked for v in ("base", "mask")]
rng.shuffle(items)
with open(f"{OUT}_sheet.csv", "w", newline="", encoding="utf-8-sig") as f, open(f"{OUT}_key.jsonl", "w") as k:
    w = csv.writer(f)
    w.writerow(["item", "any_carryover", "carried_items", "notes", "model_reply", "incoming_thread", "past_emails"])
    for n, (i, v) in enumerate(items, 1):
        g, t = (base if v == "base" else mask)[i], targets[i]
        past = "\n\n".join(f"--- Past email {j} ---\n{pool[r][:MAX_EXAMPLE_CHARS].strip()}" for j, r in enumerate(g["retrieved"], 1))
        w.writerow([n, "", "", "", g["reply"].strip(), f"Subject: {t['subject']}\n\n{t['thread'][:MAX_THREAD_CHARS].strip()}", past])
        k.write(json.dumps({"item": n, "id": i, "user": t["user"], "variant": v, "base_flagged": fb[i],
                            "detector": (fb if v == "base" else fm)[i]}) + "\n")
lp = Path(f"{OUT}_labels.csv")
if not lp.exists():
    with open(lp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "any_carryover", "carried_items", "notes"])
        for n in range(1, len(items) + 1):
            w.writerow([n, "", "", ""])
print(f"flagged base targets {len(yes)}, unflagged {len(no)}; wrote {len(items)} items to {OUT}_sheet.csv")
