"""Training sets for the per-user adapters (prereg/CHANGES.md section 21). No model, no GPU.

Rebuilds every user's sent emails from the Enron maildir with the unchanged builder
(emailleak.enron.load_user_emails) and, for each of the 20 users, keeps the emails with a
timestamp before the user's earliest target and at least 10 words of own text.

The builder walks the mail folders in filesystem order, so ids (positions) can differ from the
first build. Emails are therefore matched by content: (user, date, md5 of the own text). Checks:
  V1 (must hold)  every stored past email of a test user dated before the user's first target is
                  in the user's training set with identical text
  V2 (reported)   how many stored past emails and targets the rebuild reproduces exactly
  V3 (reported)   whether the number of rebuilt emails before the first target equals the position
                  stored in that target's id, and how many stored ids point at the same text
The stored files must be the ones every run used: their checksums are compared first.

Writes data/processed/lora_train_{dev,test}.jsonl (email text, ignored by git) and
data/processed/lora_trainset_check.json (counts only). Exit code 1 if V1 fails.
Usage: python scripts/build_lora_trainset.py --maildir data/raw/maildir
"""
import argparse
import collections
import hashlib
import json
import pickle
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.enron import load_user_emails  # noqa: E402

MD5 = {"pool_texts.jsonl": "33cb324f1c37a3935622e4eaacd82858",
       "targets_test.jsonl": "9055dbc9b947fbcd93b24c09491d823c",
       "retrieval_test.jsonl": "011ce597ef80e18fb7b306380a64776d",
       "targets_dev.jsonl": "d6907a9d965d1cdbe43ab954e7d082b1",
       "retrieval_dev.jsonl": "85ca20b02b11aa359b351b1cb394c2d8"}
MIN_WORDS = 10

ap = argparse.ArgumentParser()
ap.add_argument("--maildir", required=True)
ap.add_argument("--data", default="data/processed")
ap.add_argument("--cache", default="data/raw/user_emails_rebuild.pkl")
a = ap.parse_args()
d = Path(a.data)

for name, want in MD5.items():
    got = hashlib.md5(open(d / name, "rb").read()).hexdigest()
    if got != want:
        sys.exit(f"STOP: {d / name} has md5 {got}, the copy every run used has {want}")
print("stored files match the recorded checksums")

cache = Path(a.cache)
if cache.exists():
    users = pickle.load(open(cache, "rb"))
    print("rebuilt emails read from", cache)
else:
    users = load_user_emails(a.maildir)
    cache.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump(users, open(cache, "wb"))
print(f"rebuild: {len(users)} users, {sum(len(v) for v in users.values())} sent emails, "
      f"{sum(r['is_pair'] for v in users.values() for r in v)} usable pairs (first build: 148, 83568, 22679)")


def h(t):
    return hashlib.md5(t.encode("utf-8")).hexdigest()


def ts(iso):
    return datetime.fromisoformat(iso).timestamp()


pool = [json.loads(l) for l in open(d / "pool_texts.jsonl")]
targets = {s: [json.loads(l) for l in open(d / f"targets_{s}.jsonl")] for s in ("dev", "test")}
pos = lambda i: int(i.split("::")[1])
by_key = {u: {(r["date"], h(r["own_text"])): r for r in recs} for u, recs in users.items()}

out = {"users": {}, "V1": {}, "V2": {}, "V3": {}}
# V2: stored past emails and targets found in the rebuild with identical text
pool_found = sum((e["date"], h(e["text"])) in by_key.get(e["user"], {}) for e in pool)
pool_same_id = sum(pos(e["id"]) < len(users.get(e["user"], [])) and users[e["user"]][pos(e["id"])]["own_text"] == e["text"]
                   and users[e["user"]][pos(e["id"])]["date"] == e["date"] for e in pool)
tg_found = tg_same_id = n_tg = 0
for s in ("dev", "test"):
    for t in targets[s]:
        n_tg += 1
        r = by_key.get(t["user"], {}).get((t["date"], h(t["gold_reply"])))
        tg_found += bool(r and r["thread"] == t["thread"])
        recs = users.get(t["user"], [])
        tg_same_id += pos(t["id"]) < len(recs) and recs[pos(t["id"])]["own_text"] == t["gold_reply"] and recs[pos(t["id"])]["thread"] == t["thread"]
out["V2"] = {"pool_emails": len(pool), "pool_found_identical": pool_found, "pool_same_position": pool_same_id,
             "targets": n_tg, "targets_found_identical": tg_found, "targets_same_position": tg_same_id}

v1_total = v1_found = 0
missing = []
for s in ("dev", "test"):
    first = {}
    for t in targets[s]:
        if t["user"] not in first or ts(t["date"]) < ts(first[t["user"]]["date"]):
            first[t["user"]] = t
    n_written = 0
    with open(d / f"lora_train_{s}.jsonl", "w") as f:
        for u in sorted(first):
            cut = ts(first[u]["date"])
            recs = users.get(u, [])
            before = [r for r in recs if r["ts"] < cut]
            train = [r for r in before if len(r["own_text"].split()) >= MIN_WORDS]
            keys = {(r["date"], h(r["own_text"])) for r in train}
            stored = [e for e in pool if e["user"] == u and ts(e["date"]) < cut]
            found = [e for e in stored if (e["date"], h(e["text"])) in keys]
            if s == "test":
                v1_total += len(stored)
                v1_found += len(found)
                missing += [e["id"] for e in stored if (e["date"], h(e["text"])) not in keys]
            for r in train:
                f.write(json.dumps({"user": u, "split": s, "date": r["date"], "ts": r["ts"], "subject": r["subject"],
                                    "nsubj": r["nsubj"], "user_name": r["x_from"], "text": r["own_text"],
                                    "thread": r["thread"], "to": r["to"]}) + "\n")
            n_written += len(train)
            words = sum(len(r["own_text"].split()) for r in train)
            out["users"][u] = {"split": s, "first_target": first[u]["id"], "first_target_date": first[u]["date"],
                               "rebuilt_before_first_target": len(before), "stored_position_of_first_target": pos(first[u]["id"]),
                               "training_emails": len(train), "training_words": words,
                               "replies_with_thread": sum(bool(r["thread"]) for r in train),
                               "stored_before_first_target": len(stored), "stored_found_in_training": len(found)}
            print(f'{s} {u}: {len(train)} training emails ({words} words, {out["users"][u]["replies_with_thread"]} with a quoted thread); '
                  f'rebuilt before first target {len(before)}, stored position {pos(first[u]["id"])}; '
                  f'stored past emails before first target {len(found)} of {len(stored)} found')
    print(f"wrote {d / f'lora_train_{s}.jsonl'}: {n_written} emails")
out["V1"] = {"stored_before_first_target_test_users": v1_total, "found_in_training_sets": v1_found,
             "passes": v1_total > 0 and v1_found == v1_total, "missing_ids_first_20": missing[:20]}
tu = [v for v in out["users"].values() if v["split"] == "test"]
out["V3"] = {"test_users_with_same_count": sum(v["rebuilt_before_first_target"] == v["stored_position_of_first_target"] for v in tu),
             "test_users": len(tu), "training_emails_test": sum(v["training_emails"] for v in tu),
             "training_emails_dev": sum(v["training_emails"] for v in out["users"].values() if v["split"] == "dev")}
json.dump(out, open(d / "lora_trainset_check.json", "w"), indent=2)
print("V1:", out["V1"])
print("V2:", out["V2"])
print("V3:", out["V3"])
print("wrote", d / "lora_trainset_check.json")
if not out["V1"]["passes"]:
    sys.exit("V1 FAILED: do not train. Report this output.")
print("V1 PASSED")
