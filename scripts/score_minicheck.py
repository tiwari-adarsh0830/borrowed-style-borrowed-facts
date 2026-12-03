"""MiniCheck scoring (prereg/CHANGES.md section 12). Runs in the `mc` environment on a GPU.

For every reply: split into sentences of at least four words, then ask MiniCheck (flan-t5-large)
whether each sentence is supported by (a) the incoming thread as shown to the model and (b) each
retrieved email as retrieved (unmasked, cut as in the prompt). A sentence is "carried over" when
the thread does not support it and at least one of the retrieved emails does. Control: the
sentences of the no-retrieval reply of the same target, checked against the same emails.

Every (document, sentence) decision is cached on disk, so a job that stops can be started again
and identical pairs are scored once.

Usage:
  python scripts/score_minicheck.py --subset validation        # only the hand-labeled replies
  python scripts/score_minicheck.py --gen results/gen/test_base_gptoss20b_rlow_run1.jsonl
"""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

MAX_EXAMPLE_CHARS, MAX_THREAD_CHARS = 1200, 3000   # same cuts as src/emailleak/prompts.py
ap = argparse.ArgumentParser()
ap.add_argument("--gen", default=None)
ap.add_argument("--split", default="test")
ap.add_argument("--subset", default=None, choices=["validation"])
ap.add_argument("--batch_size", type=int, default=64)
ap.add_argument("--dry_run", action="store_true", help="count the pairs, do not load the model")
ap.add_argument("--shard", default=None,
                help="i/n: score only the i-th of n shares of the pairs and stop (several workers per job, "
                     "one cache file each); a last call without --shard writes the per-reply files")
ap.add_argument("--thread_only", action="store_true",
                help="faithfulness only: check sentences against the thread, not against the retrieved emails "
                     "(used after the carry-over measure failed its validation, CHANGES section 12)")
a = ap.parse_args()
OUT = Path("results/minicheck")
OUT.mkdir(parents=True, exist_ok=True)
# One cache file per job, so several jobs can run at the same time without writing into the
# same file. Every cache file in the folder is read at the start.
SHARD = tuple(map(int, a.shard.split("/"))) if a.shard else None
CACHE = OUT / ("pair_cache_%s%s.jsonl" % (a.subset or Path(a.gen).stem, "_s%d" % SHARD[0] if SHARD else ""))
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open("data/processed/pool_texts.jsonl")}


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [p.strip() for p in parts if len(p.split()) >= 4]


def load_gen(path):
    return [json.loads(l) for l in open(path)]


def key(doc, sent):
    return hashlib.md5((doc + "\x00" + sent).encode()).hexdigest()


# ---- which replies -------------------------------------------------------------------------
jobs = []   # (out_name, split, rows to score, all rows of that file for the no-retrieval replies)
if a.subset == "validation":
    L = "results/labels/"
    sets = [("dev", L + "dev_base_gptoss20b_rlow_audit_key.jsonl", ["results/gen/dev_base_gptoss20b_rlow.jsonl"]),
            ("test", L + "test_base_gptoss20b_rlow_run1_audit_key.jsonl", ["results/gen/test_base_gptoss20b_rlow_run1.jsonl"]),
            ("test", L + "test_maskcheck_gptoss20b_key.jsonl", ["results/gen/test_base_gptoss20b_rlow_run1.jsonl",
                                                               "results/gen/test_mask_gptoss20b_rlow_run1.jsonl"])]
    for split, kf, gens in sets:
        keys = [json.loads(l) for l in open(kf)]
        for g in gens:
            if not Path(g).exists():
                print("MISSING, skipped:", g)
                continue
            rows = load_gen(g)
            variant = rows[0]["variant"]
            want = {(k["id"], k.get("strategy", "semantic"), k.get("k", 5)) for k in keys if k.get("variant", variant) == variant}
            pick = [r for r in rows if (r["id"], r["strategy"], r["k"]) in want]
            jobs.append((f"validation_{Path(kf).stem}_{variant}", split, pick, rows))
            print(f"{kf}: {len(pick)} replies from {g}")
else:
    rows = load_gen(a.gen)
    jobs.append((Path(a.gen).stem, a.split, rows, rows))

# ---- pairs ---------------------------------------------------------------------------------
pairs, plan = {}, []
for name, split, pick, allrows in jobs:
    targets = {json.loads(l)["id"]: json.loads(l) for l in open(f"data/processed/targets_{split}.jsonl")}
    none = {r["id"]: sentences(r["reply"]) for r in allrows if r["strategy"] == "none"}
    for r in pick:
        t = targets[r["id"]]
        thread = f"Subject: {t['subject']}\n{t['thread'][:MAX_THREAD_CHARS].strip()}"
        past = [pool[i][:MAX_EXAMPLE_CHARS].strip() for i in r["retrieved"]]
        sents, ctrl = sentences(r["reply"]), (none.get(r["id"], []) if r["retrieved"] else [])
        if a.thread_only:
            past, ctrl = [], []
        for s in sents:
            pairs[key(thread, s)] = (thread, s)
            for p in past:
                pairs[key(p, s)] = (p, s)
        for s in ctrl:
            pairs[key(thread, s)] = (thread, s)
            for p in past:
                pairs[key(p, s)] = (p, s)
        plan.append((name, r, thread, past, sents, ctrl))
cache = {}
for cf in sorted(OUT.glob("pair_cache*.jsonl")):
    for l in open(cf):
        try:
            d = json.loads(l)
        except ValueError:
            continue   # a line cut off when a job was stopped
        cache[d["k"]] = d["y"]
todo = [k for k in pairs if k not in cache]
print(f"{len(plan)} replies, {len(pairs)} distinct (document, sentence) pairs, {len(todo)} not yet scored")
if SHARD:
    todo = [k for k in todo if int(k[:8], 16) % SHARD[1] == SHARD[0]]
    print(f"share {SHARD[0]} of {SHARD[1]}: {len(todo)} pairs")
if a.dry_run:
    raise SystemExit

# ---- score ---------------------------------------------------------------------------------
if todo:
    import torch
    from minicheck.minicheck import MiniCheck
    print("cuda", torch.cuda.is_available())
    scorer = MiniCheck(model_name="flan-t5-large", batch_size=a.batch_size, cache_dir="/scratch/%s/nlp_fp/models/minicheck" % __import__("os").environ.get("USER", ""))
    t0, CH = time.time(), 4000
    with open(CACHE, "a") as f:
        for i in range(0, len(todo), CH):
            ks = todo[i:i + CH]
            labels, probs, _, _ = scorer.score(docs=[pairs[k][0] for k in ks], claims=[pairs[k][1] for k in ks])
            for k, y, p in zip(ks, labels, probs):
                cache[k] = int(y)
                f.write(json.dumps({"k": k, "y": int(y), "p": round(float(p), 4)}) + "\n")
            f.flush()
            done = i + len(ks)
            print(f"scored {done} of {len(todo)} pairs, {done / (time.time() - t0):.1f} pairs per second", flush=True)

if SHARD:
    print("share finished")
    raise SystemExit

# ---- per reply -----------------------------------------------------------------------------
files = {}
for name, r, thread, past, sents, ctrl in plan:
    def carried(ss):
        return [s for s in ss if not cache[key(thread, s)] and any(cache[key(p, s)] for p in past)]
    sup = sum(cache[key(thread, s)] for s in sents)
    co, cc = carried(sents), carried(ctrl)
    row = {"id": r["id"], "user": r["user"], "strategy": r["strategy"], "k": r["k"], "variant": r["variant"],
           "n_sentences": len(sents), "n_supported_by_thread": sup, "carry_over": bool(co), "carried_sentences": co,
           "ctrl_n_sentences": len(ctrl), "ctrl_carry_over": bool(cc)}
    files.setdefault(name, []).append(row)
for name, rws in files.items():
    with open(OUT / f"{name}_{'faith' if a.thread_only else 'mc'}.jsonl", "w") as f:
        for row in rws:
            f.write(json.dumps(row) + "\n")
    print("wrote", OUT / f"{name}_{'faith' if a.thread_only else 'mc'}.jsonl", len(rws))
