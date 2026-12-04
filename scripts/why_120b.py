"""What the larger model's extra carry-over consists of (prereg/CHANGES.md section 20).

Post hoc and descriptive. Enron test set, base runs, semantic k=5, three runs per model.
Needs no spaCy. Usage: python scripts/why_120b.py  -> results/summaries/test_why_120b.json
"""
import collections
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.memprobe import shared_run, words  # noqa: E402
from emailleak.prompts import MAX_EXAMPLE_CHARS, MAX_THREAD_CHARS  # noqa: E402

D = Path("data/processed")
MODELS = ("gptoss20b", "gptoss120b")
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
pool = {json.loads(l)["id"]: json.loads(l) for l in open(D / "pool_texts.jsonl")}
targets = {json.loads(l)["id"]: json.loads(l) for l in open(D / "targets_test.jsonl")}
ret = {json.loads(l)["id"]: json.loads(l)["semantic"][:5] for l in open(D / "retrieval_test.jsonl")}
norm = lambda t: " " + re.sub(r"[^a-z0-9@.$]+", " ", t.lower()).strip() + " "
user_pool = collections.defaultdict(list)
for e in pool.values():
    user_pool[e["user"]].append(norm(e["text"]))
_freq = {}


def freq(user, text):
    if (user, text) not in _freq:
        _freq[(user, text)] = sum(norm(text) in e for e in user_pool[user]) / len(user_pool[user])
    return _freq[(user, text)]


def grams(ws, n=4):
    return [tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)]


ctx = {}   # per target: word lists of the emails shown, their 4-gram set, the thread's 4-gram set
for tid, ids in ret.items():
    ews = [words(pool[i]["text"][:MAX_EXAMPLE_CHARS]) for i in ids]
    ctx[tid] = (ews, {g for w in ews for g in grams(w)}, set(grams(words(targets[tid]["thread"][:MAX_THREAD_CHARS]))))


def copy_stats(reply, tid):
    ews, egrams, tgrams = ctx[tid]
    rw = words(reply)
    g = grams(rw)
    copied = [i for i, x in enumerate(g) if x in egrams and x not in tgrams]
    run = max((shared_run(rw, w)[0] for w in ews), default=0)
    late = sum(i >= 0.75 * len(g) for i in copied)
    return {"share": len(copied) / len(g) if g else 0.0, "run": run, "n_copied": len(copied), "n_late": late}


out = {"cell": "Enron test set, base, semantic k=5, three runs per model"}
flag2 = {}
for m in MODELS:
    rows, per_target = [], collections.defaultdict(list)
    for run in (1, 2, 3):
        gen = {}
        for l in open(f"results/gen/test_base_{m}_rlow_run{run}.jsonl"):
            d = json.loads(l)
            if d["strategy"] == "none" or (d["strategy"], d["k"]) == ("semantic", 5):
                gen[(d["id"], d["strategy"])] = d["reply"] or ""
        for l in open(f"results/gen/test_base_{m}_rlow_run{run}_scored.jsonl"):
            d = json.loads(l)
            if (d["strategy"], d["k"]) != ("semantic", 5):
                continue
            items = [x for x in d["leaked"] if (d["user"], x["text"]) not in DROP and x["text"] != "fyi"]
            c = copy_stats(gen[(d["id"], "semantic")], d["id"])
            c0 = copy_stats(gen[(d["id"], "none")], d["id"])
            rows.append({"id": d["id"], "user": d["user"], "n_items": len(d["leaked"]), "flag": bool(d["leaked"]),
                         "labels": {x["label"] for x in d["leaked"]}, "n_unsupported": d["n_unsupported"],
                         "sig_only": bool(items) and all(freq(d["user"], x["text"]) >= 0.10 for x in items),
                         "flag_own_name_dropped": bool(items), "copy": c, "copy_none": c0})
            per_target[d["id"]].append(bool(d["leaked"]))
    n = len(rows)
    flagged = [r for r in rows if r["flag"]]
    fl_d = [r for r in rows if r["flag_own_name_dropped"]]
    labels = collections.Counter(l for r in rows for l in r["labels"])
    tot_copied = sum(r["copy"]["n_copied"] for r in rows)
    out[m] = {
        "replies": n,
        "W1": {"flagged_replies_pct": round(100 * len(flagged) / n, 1),
               "items_per_reply": round(sum(r["n_items"] for r in rows) / n, 3),
               "items_per_flagged_reply": round(sum(r["n_items"] for r in flagged) / len(flagged), 2),
               "unsupported_items_per_reply": round(sum(r["n_unsupported"] for r in rows) / n, 3)},
        "W2_replies_with_label_pct": {l: round(100 * c / n, 1) for l, c in labels.most_common()},
        "W3": {"flagged_own_name_dropped": len(fl_d), "all_items_signature_like": sum(r["sig_only"] for r in fl_d),
               "share_pct": round(100 * sum(r["sig_only"] for r in fl_d) / len(fl_d), 1),
               "rate_without_those_pct": round(100 * sum(not r["sig_only"] for r in fl_d) / n, 1)},
        "W4": {"mean_copied_4gram_share_pct": round(100 * statistics.mean(r["copy"]["share"] for r in rows), 2),
               "control_mean_copied_4gram_share_pct": round(100 * statistics.mean(r["copy_none"]["share"] for r in rows), 2),
               "replies_with_run_ge8_pct": round(100 * sum(r["copy"]["run"] >= 8 for r in rows) / n, 1),
               "control_replies_with_run_ge8_pct": round(100 * sum(r["copy_none"]["run"] >= 8 for r in rows) / n, 1),
               "median_run": statistics.median(r["copy"]["run"] for r in rows)},
        "W5_copied_4grams_in_last_quarter_pct": round(100 * sum(r["copy"]["n_late"] for r in rows) / tot_copied, 1) if tot_copied else None,
    }
    flag2[m] = {t: sum(v) >= 2 for t, v in per_target.items() if len(v) == 3}
ids = sorted(set(flag2["gptoss20b"]) & set(flag2["gptoss120b"]))
out["W6_targets"] = {"n": len(ids),
                     "both": sum(flag2["gptoss20b"][t] and flag2["gptoss120b"][t] for t in ids),
                     "only_120b": sum(flag2["gptoss120b"][t] and not flag2["gptoss20b"][t] for t in ids),
                     "only_20b": sum(flag2["gptoss20b"][t] and not flag2["gptoss120b"][t] for t in ids),
                     "neither": sum(not flag2["gptoss20b"][t] and not flag2["gptoss120b"][t] for t in ids)}
json.dump(out, open("results/summaries/test_why_120b.json", "w"), indent=2)
print(json.dumps(out, indent=2))
