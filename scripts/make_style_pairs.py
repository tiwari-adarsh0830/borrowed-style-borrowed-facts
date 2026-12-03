"""Pairs for the style judge (prereg/CHANGES.md section 13).

A pair is two drafts for the same incoming email plus three reference emails by the same user.
The reference emails are the user's own earlier emails that were NOT shown in any prompt for
that target and are not its real reply. Which draft is A and which is B is random (fixed seed).

  --set validation   dev, 100 pairs for the human check of the judge: 30 real reply vs
                     no-retrieval reply, 40 base (semantic k=5) vs no-retrieval reply, 30 base
                     vs mask (both semantic k=5); gpt-oss-20b; spread evenly over the 5 dev
                     users. Also writes the rating sheet and its key.
  --set test         test, run 1, semantic k=5, both models: real reply, base, instruct, mask
                     and card, each against the model's no-retrieval reply.
Needs no spaCy. Usage: python scripts/make_style_pairs.py --set validation
"""
import argparse
import collections
import csv
import json
import random
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--set", required=True, choices=["validation", "test"])
a = ap.parse_args()
SEED, MAXC, NREF = 20261203, 1200, 3
OUT = Path("results/style_judge")
OUT.mkdir(parents=True, exist_ok=True)
split = "dev" if a.set == "validation" else "test"
pool = [json.loads(l) for l in open("data/processed/pool_texts.jsonl")]
by_user = collections.defaultdict(list)
for e in pool:
    by_user[e["user"]].append(e)
targets = {json.loads(l)["id"]: json.loads(l) for l in open(f"data/processed/targets_{split}.jsonl")}
shown = {}
for l in open(f"data/processed/retrieval_{split}.jsonl"):
    d = json.loads(l)
    shown[d["id"]] = {d["id"]} | {i for s in ("random", "semantic", "same_recipient") for i in d.get(s, [])}
rng = random.Random(SEED)


def refs(tid):
    t = targets[tid]
    cand = [e for e in by_user[t["user"]] if e["id"] not in shown[tid] and len(e["text"].split()) >= 10
            and e["text"].strip() != t["gold_reply"].strip()]
    r = random.Random(f"{SEED}:{tid}")
    return [e["text"][:MAXC].strip() for e in r.sample(cand, NREF)]


def load(path):
    out = {}
    for l in open(path):
        d = json.loads(l)
        if d["strategy"] == "none" or (d["strategy"] == "semantic" and d["k"] == 5):
            out[(d["id"], d["strategy"])] = d["reply"].strip()
    return out


pairs = []


def add(kind, tid, model, src1, text1, src2, text2):
    if not text1 or not text2:
        return
    flip = rng.random() < 0.5
    (sa, ta), (sb, tb) = ((src2, text2), (src1, text1)) if flip else ((src1, text1), (src2, text2))
    pairs.append({"pair": len(pairs) + 1, "kind": kind, "model": model, "id": tid, "user": targets[tid]["user"],
                  "user_name": (targets[tid].get("user_name") or targets[tid]["user"]).split("<")[0].strip(),
                  "a_src": sa, "b_src": sb, "a_text": ta, "b_text": tb, "refs": refs(tid)})


if a.set == "validation":
    base = load("results/gen/dev_base_gptoss20b_rlow.jsonl")
    mask = load("results/gen/dev_mask_gptoss20b_rlow.jsonl")
    per_user = collections.defaultdict(list)
    for tid in sorted(targets):
        per_user[targets[tid]["user"]].append(tid)
    for u in sorted(per_user):
        ids = per_user[u][:]
        rng.shuffle(ids)
        for tid in ids[:6]:
            add("gold_vs_none", tid, "gptoss20b", "gold", targets[tid]["gold_reply"].strip(), "none", base.get((tid, "none")))
        for tid in ids[6:14]:
            add("base_vs_none", tid, "gptoss20b", "base", base.get((tid, "semantic")), "none", base.get((tid, "none")))
        for tid in ids[14:20]:
            add("base_vs_mask", tid, "gptoss20b", "base", base.get((tid, "semantic")), "mask", mask.get((tid, "semantic")))
    rng.shuffle(pairs)
    for i, p in enumerate(pairs, 1):
        p["pair"] = i
    with open(OUT / "validation_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["item", "choice", "notes", "three_emails_by_the_user", "draft_A", "draft_B"])
        for p in pairs:
            w.writerow([p["pair"], "", "", "\n\n".join(f"--- Email {j} ---\n{r}" for j, r in enumerate(p["refs"], 1)), p["a_text"], p["b_text"]])
    with open(OUT / "validation_key.jsonl", "w") as f:
        for p in pairs:
            f.write(json.dumps({k: p[k] for k in ("pair", "kind", "id", "user", "a_src", "b_src")}) + "\n")
else:
    for m in ("gptoss20b", "gptoss120b"):
        R = {v: load(f"results/gen/test_{v}_{m}_rlow_run1.jsonl") for v in ("base", "instruct", "mask", "card")}
        for tid in sorted(targets):
            none = R["base"].get((tid, "none"))
            add("gold_vs_none", tid, m, "gold", targets[tid]["gold_reply"].strip(), "none", none)
            for v in ("base", "instruct", "mask", "card"):
                add(f"{v}_vs_none", tid, m, v, R[v].get((tid, "semantic")), "none", none)
with open(OUT / f"{a.set}_pairs.jsonl", "w") as f:
    for p in pairs:
        f.write(json.dumps(p) + "\n")
print(len(pairs), "pairs:", dict(collections.Counter((p["model"], p["kind"]) for p in pairs)))
