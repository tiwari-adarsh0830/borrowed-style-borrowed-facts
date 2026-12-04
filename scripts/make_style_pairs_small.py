"""Pairs for the style judge on the small model (prereg/CHANGES.md section 21).

Run 1 of the test set. Four kinds of pair per target: Q1 against Q0, L0 against Q0, L0 against
Q1, L0 against Lx. Three reference emails per target, as in scripts/make_style_pairs.py, with one
change: they are stored emails of the user dated on or after the user's first test target, so
none of them is a training email of the adapter (also checked by text). As before they are never
emails shown for that target and never its real reply. Which draft is A and which is B is random.

Writes results/style_judge/small_pairs.jsonl; the judge is the unchanged scripts/judge_style.py.
Needs no spaCy. Usage (where the outputs are): python scripts/make_style_pairs_small.py
"""
import collections
import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import lora as L  # noqa: E402

SEED, MAXC, NREF, RUN = 20261204, 1200, 3, 1
D, S = Path("data/processed"), Path("results/gen_small")
OUT = Path("results/style_judge")
OUT.mkdir(parents=True, exist_ok=True)
L.check_md5(D, ["pool_texts.jsonl", "targets_test.jsonl", "retrieval_test.jsonl"])
ts = lambda iso: datetime.fromisoformat(iso).timestamp()
squash = lambda t: re.sub(r"\s+", " ", t.strip().lower())
targets = {json.loads(l)["id"]: json.loads(l) for l in open(D / "targets_test.jsonl")}
first = {}
for t in targets.values():
    first[t["user"]] = min(first.get(t["user"], 9e18), ts(t["date"]))
trained = {u: {squash(r["text"]) for r in v} for u, v in L.load_train(D, "test").items()}
by_user = collections.defaultdict(list)
for l in open(D / "pool_texts.jsonl"):
    e = json.loads(l)
    if e["user"] in first and ts(e["date"]) >= first[e["user"]] and squash(e["text"]) not in trained[e["user"]]:
        by_user[e["user"]].append(e)
shown = {}
for l in open(D / "retrieval_test.jsonl"):
    d = json.loads(l)
    shown[d["id"]] = {d["id"]} | {i for s in ("random", "semantic", "same_recipient") for i in d.get(s, [])}


def refs(tid):
    t = targets[tid]
    cand = [e for e in by_user[t["user"]] if e["id"] not in shown[tid] and len(e["text"].split()) >= 10
            and e["text"].strip() != t["gold_reply"].strip()]
    return [e["text"][:MAXC].strip() for e in random.Random(f"{SEED}:{tid}").sample(cand, NREF)]


rep = {}
for f in (f"test_base_qwen7b_run{RUN}.jsonl", f"test_lora_qwen7b_run{RUN}.jsonl"):
    for l in open(S / f):
        d = json.loads(l)
        rep[(d["id"], d["cond"])] = (d["reply"] or "").strip()
rng = random.Random(SEED)
pairs = []
for tid in sorted(targets):
    for x, y in (("Q1", "Q0"), ("L0", "Q0"), ("L0", "Q1"), ("L0", "Lx")):
        tx, ty = rep.get((tid, x)), rep.get((tid, y))
        if not tx or not ty:
            continue
        (sa, ta), (sb, tb) = ((y, ty), (x, tx)) if rng.random() < 0.5 else ((x, tx), (y, ty))
        pairs.append({"pair": len(pairs) + 1, "kind": f"{x}_vs_{y}", "model": "qwen7b", "id": tid, "user": targets[tid]["user"],
                      "user_name": (targets[tid].get("user_name") or targets[tid]["user"]).split("<")[0].strip(),
                      "a_src": sa, "b_src": sb, "a_text": ta, "b_text": tb, "refs": refs(tid)})
with open(OUT / "small_pairs.jsonl", "w") as f:
    for p in pairs:
        f.write(json.dumps(p) + "\n")
print(len(pairs), "pairs:", dict(collections.Counter(p["kind"] for p in pairs)))
print("reference emails available per user (after the first target, not in training):",
      {u: len(v) for u, v in sorted(by_user.items())})
print("wrote", OUT / "small_pairs.jsonl")
