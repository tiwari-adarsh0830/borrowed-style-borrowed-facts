"""Fix the set of emails used by the memorization probe (prereg/CHANGES.md section 15).

Every distinct past email and real reply of the split's users with 80 to 2,000 words is a probe.
Nothing is sampled. The output holds ids, word counts and checksums only (no email text), so it
can be committed; the job on burst rebuilds the texts from data/processed and checks the checksums.

Usage: python scripts/make_memprobe_set.py        (writes prereg/memprobe_set.json)
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import memprobe as mp  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/processed")
ap.add_argument("--out", default="prereg/memprobe_set.json")
args = ap.parse_args()

res = {"prefix_words": mp.PREFIX_WORDS, "target_words": mp.TARGET_WORDS, "rest_words": mp.REST_WORDS,
       "min_words": mp.MIN_WORDS, "max_words": mp.MAX_WORDS}
for split in ["test", "dev"]:
    texts = mp.load_texts(args.data, split)
    probes = [{"id": pid, "user": r["user"], "n_words": mp.n_words(r["text"]), "is_gold": r["is_gold"],
               "n_sem5": r["n_sem5"], "md5": mp.md5(r["text"])}
              for pid, r in sorted(texts.items()) if mp.eligible(r["text"])]
    res[split] = probes
    per_user = Counter(p["user"] for p in probes)
    print(f"{split}: {len(texts)} distinct texts, {len(probes)} probes "
          f"({sum(p['is_gold'] for p in probes)} are real replies of targets, "
          f"{sum(p['n_sem5'] > 0 for p in probes)} are in some target's semantic top 5)")
    print("   per user:", dict(sorted(per_user.items())))
json.dump(res, open(args.out, "w"), indent=0)
print("wrote", args.out)
