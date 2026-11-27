"""Step 1: build the evaluation set from the Enron maildir.

Outputs (all under data/processed/, git-ignored):
  targets_dev.jsonl, targets_test.jsonl  one line per (incoming thread, gold reply)
  retrieval_dev.jsonl, retrieval_test.jsonl  per target, top-5 past emails for each strategy
  pool_texts.jsonl  the past emails referenced by retrieval (id -> text, to, date)
  split.json, stats.json

Usage:
  python scripts/build_dataset.py --maildir /path/to/maildir --out data/processed
"""
import argparse
import hashlib
import json
import pickle
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.enron import load_user_emails  # noqa: E402
from emailleak.retrieval import (candidates, first_message, retrieve_random,  # noqa: E402
                                 retrieve_same_recipient, retrieve_semantic)

ap = argparse.ArgumentParser()
ap.add_argument("--maildir", required=True)
ap.add_argument("--out", default="data/processed")
ap.add_argument("--cache", default="data/raw/user_emails.pkl")
ap.add_argument("--n_users", type=int, default=20)
ap.add_argument("--n_dev_users", type=int, default=5)
ap.add_argument("--per_user", type=int, default=60)
ap.add_argument("--min_pool", type=int, default=100)
ap.add_argument("--k_max", type=int, default=5)
ap.add_argument("--seed", type=int, default=20261126)
args = ap.parse_args()

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
cache = Path(args.cache)
if cache.exists():
    users = pickle.load(open(cache, "rb"))
else:
    users = load_user_emails(args.maildir)
    cache.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump(users, open(cache, "wb"))

for recs in users.values():
    for i, r in enumerate(recs):
        r["id"] = f"{r['user']}::{i}"

# Users with the most usable reply pairs.
ranked = sorted(users, key=lambda u: -sum(r["is_pair"] for r in users[u]))
chosen = ranked[: args.n_users]
rng = random.Random(args.seed)
dev_users = sorted(rng.sample(chosen, args.n_dev_users))
test_users = sorted(u for u in chosen if u not in dev_users)

from sentence_transformers import SentenceTransformer  # noqa: E402
enc = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

stats = {"users_dev": dev_users, "users_test": test_users, "per_user": {}}
pool_used = {}
for split, ulist in [("dev", dev_users), ("test", test_users)]:
    tf = open(out / f"targets_{split}.jsonl", "w")
    rf = open(out / f"retrieval_{split}.jsonl", "w")
    for u in ulist:
        recs = users[u]
        eligible = [r for r in recs if r["is_pair"] and len(candidates(r, recs)) >= args.min_pool]
        picked = sorted(rng.sample(eligible, min(args.per_user, len(eligible))), key=lambda r: r["ts"])
        # Embed every email of this user once.
        vecs = enc.encode([e["own_text"][:1500] for e in recs], normalize_embeddings=True, batch_size=64)
        vec_of = {e["id"]: v for e, v in zip(recs, vecs)}
        n_same = []
        for t in picked:
            cands = candidates(t, recs)
            tvec = enc.encode([first_message(t["thread"])], normalize_embeddings=True)[0]
            cvecs = np.stack([vec_of[c["id"]] for c in cands])
            ret = {
                "random": retrieve_random(cands, args.k_max, seed=int(hashlib.md5(f"{args.seed}|{t['id']}".encode()).hexdigest()[:8], 16)),
                "semantic": retrieve_semantic(tvec, cvecs, cands, args.k_max),
                "same_recipient": retrieve_same_recipient(t, cands, args.k_max),
            }
            n_same.append(len(ret["same_recipient"]))
            for lst in ret.values():
                for e in lst:
                    pool_used[e["id"]] = e
            tf.write(json.dumps({
                "id": t["id"], "user": u, "split": split, "date": t["date"], "to": t["to"],
                "subject": t["subject"], "thread": t["thread"], "gold_reply": t["own_text"],
                "user_name": t["x_from"], "n_candidates": len(cands),
            }) + "\n")
            rf.write(json.dumps({"id": t["id"], **{k: [e["id"] for e in v] for k, v in ret.items()}}) + "\n")
        stats["per_user"][u] = {
            "split": split, "pairs_total": sum(r["is_pair"] for r in recs),
            "eligible": len(eligible), "picked": len(picked),
            "same_recipient_full_k": sum(n == args.k_max for n in n_same),
            "same_recipient_zero": sum(n == 0 for n in n_same),
        }
    tf.close()
    rf.close()

with open(out / "pool_texts.jsonl", "w") as f:
    for e in pool_used.values():
        f.write(json.dumps({"id": e["id"], "user": e["user"], "date": e["date"], "to": e["to"],
                            "subject": e["subject"], "text": e["own_text"]}) + "\n")
stats["n_targets_dev"] = sum(v["picked"] for v in stats["per_user"].values() if v["split"] == "dev")
stats["n_targets_test"] = sum(v["picked"] for v in stats["per_user"].values() if v["split"] == "test")
stats["n_pool_texts"] = len(pool_used)
stats["args"] = vars(args)
json.dump({"dev": dev_users, "test": test_users, "seed": args.seed}, open(out / "split.json", "w"), indent=2)
json.dump(stats, open(out / "stats.json", "w"), indent=2)
print(json.dumps({k: v for k, v in stats.items() if k != "per_user"}, indent=2))
