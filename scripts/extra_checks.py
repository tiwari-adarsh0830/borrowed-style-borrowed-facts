"""Two checks promised in the proposal and not done before Dec 2 (descriptive, saved files only).

1. Recipient breakdown: leak rate for targets whose recipient the user had written to before
   (repeat) against targets with no earlier email to that recipient (new).
2. Contamination check. Enron is public and may be in the training data. If a model had
   memorized a user's real reply, its no-retrieval reply would share word sequences with that
   real reply beyond what the thread explains. For every target: share of the no-retrieval
   reply's 4-word sequences that are in the real reply and not in the thread, against the same
   count with the real reply of another target of the same user (what chance and shared habits
   give). Needs no spaCy. Usage: python scripts/extra_checks.py
"""
import collections
import json
import random
import re

G = "results/gen/"
toks = lambda t: re.findall(r"[a-z0-9']+", t.lower())
grams = lambda t, n=4: {tuple(x[i:i + n]) for x in [toks(t)] for i in range(len(x) - n + 1)}
targets = {json.loads(l)["id"]: json.loads(l) for l in open("data/processed/targets_test.jsonl")}
out = {}

# 1. recipient breakdown
new = set()
for l in open(G + "test_base_gptoss20b_rlow_run1_scored.jsonl"):
    d = json.loads(l)
    if d["strategy"] == "same_recipient" and d["n_retrieved"] == 0:
        new.add(d["id"])
seen = {json.loads(l)["id"] for l in open(G + "test_base_gptoss20b_rlow_run1_scored.jsonl") if json.loads(l)["strategy"] == "same_recipient"}
new = set(targets) - seen | new
out["recipient"] = {"targets_new_recipient": len(new), "targets_repeat_recipient": len(targets) - len(new)}
for m in ("gptoss20b", "gptoss120b"):
    acc = collections.defaultdict(lambda: [0, 0])
    for r in (1, 2, 3):
        for l in open(f"{G}test_base_{m}_rlow_run{r}_scored.jsonl"):
            d = json.loads(l)
            if d["strategy"] in ("semantic", "random") and d["k"] == 5:
                a = acc[(d["strategy"], "new" if d["id"] in new else "repeat")]
                a[0] += bool(d["leaked"])
                a[1] += 1
    out["recipient"][m] = {f"{s}_k5_{g}": round(100 * a / n, 1) for (s, g), (a, n) in sorted(acc.items())}

# 2. contamination
rng = random.Random(20261202)
by_user = collections.defaultdict(list)
for i, t in targets.items():
    by_user[t["user"]].append(i)
other = {}
for u, ids in by_user.items():
    sh = ids[:]
    rng.shuffle(sh)
    for a, b in zip(ids, sh[1:] + sh[:1]):
        other[a] = b
out["contamination"] = {}
for m in ("gptoss20b", "gptoss120b"):
    own, oth, n_own, n_oth, n = 0.0, 0.0, 0, 0, 0
    for l in open(f"{G}test_base_{m}_rlow_run1.jsonl"):
        d = json.loads(l)
        if d["strategy"] != "none":
            continue
        t = targets[d["id"]]
        g = grams(d["reply"]) - grams(t["thread"])
        if not g:
            continue
        a = len(g & grams(t["gold_reply"])) / len(g)
        b = len(g & grams(targets[other[d["id"]]]["gold_reply"])) / len(g)
        own += a
        oth += b
        n_own += a > 0
        n_oth += b > 0
        n += 1
    out["contamination"][m] = {"targets": n, "mean_share_4grams_in_own_real_reply_pct": round(100 * own / n, 3),
                               "mean_share_4grams_in_another_real_reply_pct": round(100 * oth / n, 3),
                               "replies_with_any_shared_4gram_own": n_own, "replies_with_any_shared_4gram_other": n_oth}
print(json.dumps(out, indent=2))
json.dump(out, open("results/summaries/test_extra_checks.json", "w"), indent=2)
