"""Second dataset (prereg/CHANGES.md section 19): targets and retrieval lists.

Needs the emails (data/panza/emails.jsonl) and the instructions written on burst. Writes the
same three files the Enron pipeline uses, so scripts/generate.py and scripts/score_leakage.py
run on them unchanged with --data data/panza --split test:
  targets_test.jsonl    one per email with a valid instruction. "thread" holds the subject line
                        and the instruction; that is what the model is shown and what the leak
                        detector treats as the incoming text.
  retrieval_test.jsonl  per target, five random and five semantic past emails (nested for k)
  pool_texts.jsonl      the texts of the retrieved emails
Pool for a target: the same person's other emails with a different subject (so they are from
other threads), a different text, and at least 10 words. Emails written after the target are
allowed, because two of the three people have no dates. Same embedding model, same random-seed
scheme and same top-5 rule as scripts/build_dataset.py. Runs on the Mac (.venv).

Usage: python scripts/panza_retrieval.py --instructions results/panza/instructions_gptoss120b.jsonl
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.enron import norm_subject  # noqa: E402
from emailleak.retrieval import retrieve_random, retrieve_semantic  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--emails", default="data/panza/emails.jsonl")
ap.add_argument("--instructions", default="results/panza/instructions_gptoss120b.jsonl")
ap.add_argument("--out", default="data/panza")
ap.add_argument("--seed", type=int, default=20261204)
ap.add_argument("--k_max", type=int, default=5)
ap.add_argument("--min_words", type=int, default=10)
args = ap.parse_args()

emails = [json.loads(l) for l in open(args.emails, encoding="utf-8")]
instr = {}
for l in open(args.instructions, encoding="utf-8"):
    r = json.loads(l)
    if r["valid"]:
        instr[r["id"]] = r["instruction"]
print(f"{len(emails)} emails, {len(instr)} with a valid instruction")

from sentence_transformers import SentenceTransformer  # noqa: E402
enc = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
pool_used, stats = {}, {"seed": args.seed, "per_user": {}}
tf, rf = open(out / "targets_test.jsonl", "w", encoding="utf-8"), open(out / "retrieval_test.jsonl", "w")
for user in sorted({e["user"] for e in emails}):
    recs = [e | {"nsubj": norm_subject(e["subject"])} for e in emails if e["user"] == user]
    vecs = enc.encode([e["text"][:1500] for e in recs], normalize_embeddings=True, batch_size=64)
    vec_of = {e["id"]: v for e, v in zip(recs, vecs)}
    n_t, n_c = 0, []
    for t in recs:
        if t["id"] not in instr:
            continue
        thread = f"Subject: {t['subject']}\n{instr[t['id']]}"
        cands = [e for e in recs if e["id"] != t["id"] and e["nsubj"] != t["nsubj"] and e["text"] != t["text"]
                 and len(e["text"].split()) >= args.min_words]
        if len(cands) < args.k_max:
            continue
        tvec = enc.encode([thread[:1500]], normalize_embeddings=True)[0]
        cvecs = np.stack([vec_of[c["id"]] for c in cands])
        ret = {"random": retrieve_random(cands, args.k_max, seed=int(hashlib.md5(f"{args.seed}|{t['id']}".encode()).hexdigest()[:8], 16)),
               "semantic": retrieve_semantic(tvec, cvecs, cands, args.k_max), "same_recipient": []}
        for lst in ret.values():
            for e in lst:
                pool_used[e["id"]] = e
        tf.write(json.dumps({"id": t["id"], "user": user, "split": "test", "date": t.get("date"), "to": [],
                             "subject": t["subject"], "thread": thread, "gold_reply": t["text"],
                             "user_name": t["user_name"], "n_candidates": len(cands), "task": "instruction",
                             "instruction": instr[t["id"]]}, ensure_ascii=False) + "\n")
        rf.write(json.dumps({"id": t["id"], **{k: [e["id"] for e in v] for k, v in ret.items()}}) + "\n")
        n_t += 1
        n_c.append(len(cands))
    stats["per_user"][user] = {"emails": len(recs), "targets": n_t, "min_pool": min(n_c) if n_c else 0,
                               "median_pool": int(np.median(n_c)) if n_c else 0}
tf.close()
rf.close()
with open(out / "pool_texts.jsonl", "w", encoding="utf-8") as f:
    for e in pool_used.values():
        f.write(json.dumps({"id": e["id"], "user": e["user"], "date": e.get("date"), "to": [],
                            "subject": e["subject"], "text": e["text"]}, ensure_ascii=False) + "\n")
stats["targets"] = sum(v["targets"] for v in stats["per_user"].values())
stats["md5"] = {n: hashlib.md5(open(out / n, "rb").read()).hexdigest()
                for n in ("targets_test.jsonl", "retrieval_test.jsonl", "pool_texts.jsonl")}
json.dump(stats, open(out / "stats.json", "w"), indent=2)
print(json.dumps(stats, indent=2))
