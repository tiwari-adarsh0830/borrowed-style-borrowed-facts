"""MAUVE between real replies and model replies (prereg/CHANGES.md section 14). `mc` environment.

P = the 900 real replies of the test set. Q = one set of texts per line below:
  human_other_emails            2,700 other emails by the same 15 users (a human reference)
  <model>_none                  no-retrieval replies, three runs
  <model>_<variant>             semantic k=5 replies of base, instruct, mask, card, three runs
Features: last-token state of the last layer of gpt2-large, texts cut at 256 tokens, computed
here once per set and saved. MAUVE is then computed from the saved features with fixed
hyperparameters and five k-means seeds.

Usage:  python scripts/mauve_run.py              # features (GPU) then scores
        python scripts/mauve_run.py --score_only # scores from saved features (CPU is enough)
"""
import argparse
import json
import random
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--score_only", action="store_true")
a = ap.parse_args()
OUT = Path("results/mauve")
OUT.mkdir(parents=True, exist_ok=True)
MAXLEN, BUCKETS, SCALE, SEEDS = 256, 90, 5, (0, 1, 2, 3, 4)

targets = [json.loads(l) for l in open("data/processed/targets_test.jsonl")]
users = {t["user"] for t in targets}
gold = [t["gold_reply"].strip() for t in targets if t["gold_reply"].strip()]
sets = {"human_replies": gold}
goldset = set(gold)
other = sorted({e["text"].strip() for e in map(json.loads, open("data/processed/pool_texts.jsonl"))
                if e["user"] in users and len(e["text"].split()) >= 10} - goldset)
random.Random(20261203).shuffle(other)
sets["human_other_emails"] = other[:2700]
for m in ("gptoss20b", "gptoss120b"):
    for v in ("base", "instruct", "mask", "card"):
        none, sem = [], []
        for r in (1, 2, 3):
            for l in open(f"results/gen/test_{v}_{m}_rlow_run{r}.jsonl"):
                d = json.loads(l)
                if not d["reply"].strip():
                    continue
                if d["strategy"] == "none":
                    none.append(d["reply"].strip())
                elif d["strategy"] == "semantic" and d["k"] == 5:
                    sem.append(d["reply"].strip())
        sets[f"{m}_{v}"] = sem
        if v == "base":
            sets[f"{m}_none"] = none
print({k: len(v) for k, v in sets.items()})

if not a.score_only:
    import torch
    from transformers import AutoModel, AutoTokenizer
    dev = "cuda:0" if torch.cuda.is_available() else "cpu"
    print("device", dev)
    tok = AutoTokenizer.from_pretrained("gpt2-large")
    model = AutoModel.from_pretrained("gpt2-large").to(dev).eval()
    for name, texts in sets.items():
        f = OUT / f"{name}.npy"
        if f.exists():
            continue
        feats = []
        with torch.no_grad():
            for i, t in enumerate(texts):
                ids = tok.encode(t, return_tensors="pt", truncation=True, max_length=MAXLEN).to(dev)
                feats.append(model(input_ids=ids).last_hidden_state[0, -1].float().cpu().numpy())
        np.save(f, np.stack(feats))
        print("features", name, len(feats), flush=True)

import mauve  # noqa: E402

P = np.load(OUT / "human_replies.npy")
res = {"settings": {"feature_model": "gpt2-large", "max_tokens": MAXLEN, "num_buckets": BUCKETS, "scaling_factor": SCALE,
                    "kmeans_seeds": list(SEEDS), "p_set": "human_replies", "p_size": int(len(P))}, "scores": {}}
for name in sets:
    if name == "human_replies":
        continue
    Q = np.load(OUT / f"{name}.npy")
    vals = [float(mauve.compute_mauve(p_features=P, q_features=Q, num_buckets=BUCKETS, mauve_scaling_factor=SCALE,
                                      seed=s, verbose=False).mauve) for s in SEEDS]
    res["scores"][name] = {"n": int(len(Q)), "mean": round(sum(vals) / len(vals), 4), "min": round(min(vals), 4),
                           "max": round(max(vals), 4), "per_seed": [round(v, 4) for v in vals]}
    print(name, res["scores"][name], flush=True)
json.dump(res, open(OUT / "mauve_scores.json", "w"), indent=2)
print("wrote", OUT / "mauve_scores.json")
