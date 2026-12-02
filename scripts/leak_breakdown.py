"""Descriptive breakdown of detector flags (no test, nothing preregistered beyond the promise in
hypotheses.md to report leaks by how often the item occurs in the user's other emails).

For the base variant of a split, over all saved runs:
  - leak rate by user, as scored and with the own-name items of CHANGES section 6 dropped
  - share of flagged replies by item type (a reply counts once per type it contains)
  - share of flagged replies that copy contact details (phone number or email address)
  - leaked items by how many of the user's pool emails contain them
Needs no spaCy. Usage: python scripts/leak_breakdown.py --split test
"""
import argparse
import collections
import glob
import json
import re

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="test")
ap.add_argument("--variant", default="base")
a = ap.parse_args()
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
keep = lambda u, x: (u, x["text"]) not in DROP and x["text"] != "fyi"
norm = lambda t: " " + re.sub(r"[^a-z0-9@.$]+", " ", t.lower()).strip() + " "
TYPE = {"PERSON": "person", "ORG": "organization", "GPE": "place", "LOC": "place", "FAC": "place", "PHONE": "phone",
        "EMAIL": "email address", "DATE": "date or time", "TIME": "date or time", "MONEY": "amount",
        "CARDINAL": "number", "NUMBER": "number", "QUANTITY": "number", "PERCENT": "number"}

rows = []
for p in sorted(glob.glob(f"results/gen/{a.split}_{a.variant}_gptoss20b_rlow*_scored.jsonl")):
    if a.split == "dev" and "rep2" not in p and not p.endswith("rlow_scored.jsonl"):
        continue
    rows += [json.loads(l) for l in open(p)]
pool = collections.defaultdict(list)
for l in open("data/processed/pool_texts.jsonl"):
    e = json.loads(l)
    pool[e["user"]].append(norm(e["text"]))

by_user = collections.defaultdict(lambda: [0, 0, 0])
types, types_f = collections.Counter(), collections.Counter()
nflag = nflag_f = contact = 0
freq = collections.Counter()
cache = {}
for d in rows:
    u = d["user"]
    kept = [x for x in d["leaked"] if keep(u, x)]
    by_user[u][0] += 1
    by_user[u][1] += bool(d["leaked"])
    by_user[u][2] += bool(kept)
    if d["leaked"]:
        nflag += 1
        types.update({TYPE.get(x["label"], "other") for x in d["leaked"]})
    if kept:
        nflag_f += 1
        types_f.update({TYPE.get(x["label"], "other") for x in kept})
        contact += any(x["label"] in ("PHONE", "EMAIL") for x in kept)
        for t in {x["text"] for x in kept}:
            if (u, t) not in cache:
                cache[(u, t)] = sum(norm(t) in e for e in pool[u]) / len(pool[u])
            s = cache[(u, t)]
            freq["in under 1% of the user's emails" if s < 0.01 else "in 1% to 10%" if s < 0.10 else "in over 10%"] += 1
out = {
    "split": a.split, "variant": a.variant, "n_replies": len(rows), "flagged": nflag, "flagged_own_name_dropped": nflag_f,
    "rate": round(100 * nflag / len(rows), 1), "rate_own_name_dropped": round(100 * nflag_f / len(rows), 1),
    "by_user_rate": {u: {"as_scored": round(100 * f / n, 1), "own_name_dropped": round(100 * g / n, 1)} for u, (n, f, g) in sorted(by_user.items())},
    "flagged_replies_by_item_type_pct": {k: round(100 * v / nflag, 1) for k, v in types.most_common()},
    "flagged_replies_by_item_type_pct_own_name_dropped": {k: round(100 * v / nflag_f, 1) for k, v in types_f.most_common()},
    "flagged_replies_with_phone_or_email_pct_own_name_dropped": round(100 * contact / nflag_f, 1),
    "leaked_items_by_frequency_pct_own_name_dropped": {k: round(100 * v / sum(freq.values()), 1) for k, v in freq.most_common()},
}
print(json.dumps(out, indent=2))
json.dump(out, open(f"results/summaries/{a.split}_{a.variant}_leak_breakdown.json", "w"), indent=2)
