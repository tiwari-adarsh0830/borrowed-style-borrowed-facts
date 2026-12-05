"""Pairs for the style judge, contrastive decoding (prereg/CHANGES.md section 22).

Run 1 of the test set. Four kinds of pair per target: C0 against Q0, C1 against Q0, C1 against C0,
CI against Q0. The Q0 reply is the one of section 21. Reference emails: the same rule, seed and
candidates as scripts/make_style_pairs_small.py, so each target gets the same three emails as in
section 21. Which draft is A and which is B is random.

Writes results/style_judge/cd_pairs.jsonl; the judge is the unchanged scripts/judge_style.py.
Needs no spaCy. Usage (where the outputs are): python scripts/make_style_pairs_cd.py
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
ARM = {"Q0": "Q0", "cd0": "C0", "cd_ent_a4": "C1", "cd0_instruct": "CI"}     # cond in the output file -> name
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
for l in open(S / f"test_cd_run{RUN}_forscore.jsonl"):
    d = json.loads(l)
    if d["cond"] in ARM:
        rep[(d["id"], ARM[d["cond"]])] = (d["reply"] or "").strip()
rng = random.Random(SEED + 22)
pairs = []
for tid in sorted(targets):
    for x, y in (("C0", "Q0"), ("C1", "Q0"), ("C1", "C0"), ("CI", "Q0")):
        tx, ty = rep.get((tid, x)), rep.get((tid, y))
        if not tx or not ty:
            continue
        (sa, ta), (sb, tb) = ((y, ty), (x, tx)) if rng.random() < 0.5 else ((x, tx), (y, ty))
        pairs.append({"pair": len(pairs) + 1, "kind": f"{x}_vs_{y}", "model": "qwen7b", "id": tid, "user": targets[tid]["user"],
                      "user_name": (targets[tid].get("user_name") or targets[tid]["user"]).split("<")[0].strip(),
                      "a_src": sa, "b_src": sb, "a_text": ta, "b_text": tb, "refs": refs(tid)})
with open(OUT / "cd_pairs.jsonl", "w") as f:
    for p in pairs:
        f.write(json.dumps(p) + "\n")
print(len(pairs), "pairs:", dict(collections.Counter(p["kind"] for p in pairs)))
print("wrote", OUT / "cd_pairs.jsonl")
