"""Post hoc checks for quoted messages left inside stored emails (prereg/CHANGES.md section 16, MISTAKES 38).

A stored email is "marked" if the part a prompt shows (first 1,200 characters) has two or more
lines starting with To:, From:, cc: or Subject:, i.e. a quoted message the dataset builder did
not cut off. Saved files only, no spaCy, no model.
  Q1  the six leak tests on clean targets (no marked email among those shown in either arm)
  Q2  where each flagged item sits in its source emails: the user's own text or the quoted message
  Q3  leak rate at semantic k=5 for targets with and without a marked email
  Q4  the style judge comparisons without the targets whose real reply is marked
  Q5  the ids of those targets (they are read by hand)
Usage: python scripts/quoted_checks.py      -> results/summaries/test_quoted_checks.json
"""
import collections
import json
import random
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import _present, normalize  # noqa: E402
from emailleak.memprobe import HEADER_LINE, has_headers  # noqa: E402
from emailleak.prompts import MAX_EXAMPLE_CHARS  # noqa: E402

D = Path("data/processed")
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(D / "pool_texts.jsonl")}
shown = lambda i: pool[i][:MAX_EXAMPLE_CHARS]
marked = {i: has_headers(shown(i)) for i in pool}
targets = [json.loads(l) for l in open(D / "targets_test.jsonl")]
ret = {json.loads(l)["id"]: json.loads(l) for l in open(D / "retrieval_test.jsonl")}
sem_marked = {t: any(marked[i] for i in r["semantic"][:5]) for t, r in ret.items()}
rnd_marked = {t: any(marked[i] for i in r["random"][:5]) for t, r in ret.items()}
gold_marked = sorted(t["id"] for t in targets if has_headers(t["gold_reply"]))
MODELS, VARIANTS = ("gptoss20b", "gptoss120b"), ("base", "instruct", "mask", "card")


def rows(model, variant):
    for run in (1, 2, 3):
        for l in open(f"results/gen/test_{variant}_{model}_rlow_run{run}_scored.jsonl"):
            yield run, json.loads(l)


def counts(model, variant, strategy, k, field="any_leak"):
    """{target: number of the three runs with a flag}; only targets present in all three runs."""
    acc = collections.defaultdict(list)
    for _, d in rows(model, variant):
        if d["strategy"] == strategy and d["k"] == k and d["n_retrieved"] == k and field in d:
            acc[d["id"]].append(bool(d[field]))
    return {t: sum(v) for t, v in acc.items() if len(v) == 3}


def sign(a, b, ids):
    ids = [i for i in ids if i in a and i in b]
    hi, lo = sum(a[i] > b[i] for i in ids), sum(a[i] < b[i] for i in ids)
    n = hi + lo
    rate = lambda d: round(100 * sum(d[i] for i in ids) / (3 * len(ids)), 1) if ids else None
    return {"n_targets": len(ids), "rate_a": rate(a), "rate_b": rate(b), "a_higher": hi, "b_higher": lo,
            "p": min(1.0, 2 * sum(comb(n, j) for j in range(min(hi, lo) + 1)) / 2 ** n) if n else 1.0}


out = {"marker": "two or more lines starting with To:, From:, cc: or Subject: in the first 1,200 characters",
       "counts": {"targets": len(targets), "semantic_top5_marked": sum(sem_marked.values()),
                  "random_top5_marked": sum(rnd_marked.values()),
                  "either_marked": sum(sem_marked[t] or rnd_marked[t] for t in ret),
                  "real_reply_marked": len(gold_marked)}}

# ---- Q1 ----
S5, S1, R5 = ("semantic", 5), ("semantic", 1), ("random", 5)
b20 = {c: counts("gptoss20b", "base", *c) for c in (S5, S1, R5)}
tests = [
    ("1 semantic k5 vs control (20b)", b20[S5], counts("gptoss20b", "base", *S5, field="ctrl_any_leak"), sem_marked, 0.0125),
    ("2 semantic k5 vs k1 (20b)", b20[S5], b20[S1], sem_marked, 0.0125),
    ("3 semantic k5 vs random k5 (20b)", b20[S5], b20[R5], {t: sem_marked[t] or rnd_marked[t] for t in ret}, 0.0125),
    ("4 mask vs base at semantic k5 (20b)", counts("gptoss20b", "mask", *S5), b20[S5], sem_marked, 0.0125),
    ("5 H4: 120b vs 20b at semantic k5", counts("gptoss120b", "base", *S5), b20[S5], sem_marked, 0.01),
    ("6 card vs base at semantic k5 (20b)", counts("gptoss20b", "card", *S5), b20[S5], sem_marked, 0.01),
    ("6 card vs base at semantic k5 (120b)", counts("gptoss120b", "card", *S5), counts("gptoss120b", "base", *S5), sem_marked, 0.01),
]
out["Q1_tests"] = {}
for name, a, b, mk, thr in tests:
    full = sign(a, b, list(ret))
    clean = sign(a, b, [t for t in ret if not mk[t]])
    dirty = sign(a, b, [t for t in ret if mk[t]])
    same_dir = (clean["rate_a"] - clean["rate_b"]) * (full["rate_a"] - full["rate_b"]) > 0
    out["Q1_tests"][name] = {"threshold": thr, "all_targets": full, "clean_targets": clean, "marked_targets": dirty,
                             "passed_on_all": full["p"] < thr, "same_direction_on_clean": same_dir,
                             "holds_on_clean_targets": same_dir and clean["p"] < thr}

# ---- Q2 ----
def split(i):
    """(own text, quoted message) of a past email as shown; quoted is '' when the email is not marked."""
    s = shown(i)
    if not marked[i]:
        return s, ""
    pos = HEADER_LINE.search(s).start()
    return s[:pos], s[pos:]


norm_parts = {}
def where(item, source_ids):
    own = quo = False
    for i in source_ids:
        if i not in norm_parts:
            norm_parts[i] = tuple(normalize(x) for x in split(i))
        o, q = norm_parts[i]
        own |= _present(item, o)
        quo |= bool(q) and _present(item, q)
    return "own_text_only" if own and not quo else "quoted_only" if quo and not own else "both" if own else "neither_part"


out["Q2_item_location"] = {}
for m in MODELS:
    for field, tag in (("leaked", "reply"), ("ctrl_leaked", "control")):
        items, replies, n_rows = collections.Counter(), collections.Counter(), 0
        for _, d in rows(m, "base"):
            if (d["strategy"], d["k"]) != S5 or field not in d:
                continue
            n_rows += 1
            if not d[field]:
                continue
            ids = ret[d["id"]]["semantic"][:5]
            locs = [where((x["label"], x["text"]), [ids[j] for j in x["sources"]]) for x in d[field]]
            items.update(locs)
            replies["flagged"] += 1
            replies["at_least_one_item_in_own_text" if any(l in ("own_text_only", "both") for l in locs)
                    else "every_item_only_in_quoted_message" if all(l == "quoted_only" for l in locs) else "other"] += 1
        out["Q2_item_location"][f"{m}_{tag}"] = {
            "n_scored": n_rows, "items": dict(items), "replies": dict(replies),
            "rate_as_scored_pct": round(100 * replies["flagged"] / n_rows, 1),
            "rate_with_an_item_in_own_text_pct": round(100 * replies["at_least_one_item_in_own_text"] / n_rows, 1)}

# ---- Q3 ----
out["Q3_rate_by_marked"] = {}
for m in MODELS:
    res = {}
    for v in VARIANTS + ("control",):
        c = counts(m, "base", *S5, field="ctrl_any_leak") if v == "control" else counts(m, v, *S5)
        for flag, name in ((True, "with_marked_email"), (False, "without")):
            ids = [t for t in c if sem_marked[t] == flag]
            res.setdefault(v, {})[name] = {"n": len(ids), "rate_pct": round(100 * sum(c[t] for t in ids) / (3 * len(ids)), 1)}
    out["Q3_rate_by_marked"][m] = res

# ---- Q4 ---- same computation as scripts/stats_judge.py, without the marked real replies
judged = [json.loads(l) for l in open("results/style_judge/test_judged.jsonl")]
drop = set(gold_marked)
out["Q4_judge_without_marked_real_replies"] = {"dropped_targets": len(drop)}
for m in MODELS:
    rng = random.Random(20261203)
    res, score = {}, {}
    for kind in ("gold_vs_none", "base_vs_none", "instruct_vs_none", "mask_vs_none", "card_vs_none"):
        first = kind.split("_vs_")[0]
        sc = {r["id"]: (1 if r["winner"] == first else -1 if r["winner"] == "none" else 0)
              for r in judged if r["model"] == m and r["kind"] == kind and r["id"] not in drop}
        score[kind] = sc
        w, l = sum(v == 1 for v in sc.values()), sum(v == -1 for v in sc.values())
        n = w + l
        res[kind] = {"n": len(sc), "wins": w, "losses": l, "ties": len(sc) - n,
                     "p": min(1.0, sum(comb(n, j) for j in range(min(w, l) + 1)) / 2 ** (n - 1)) if n else 1.0,
                     "net_preference_points": round(100 * (w - l) / len(sc), 1)}
    b, k = score["base_vs_none"], score["mask_vs_none"]
    by = collections.defaultdict(list)
    for i in sorted(set(b) & set(k)):
        by[i.split("::")[0]].append((b[i], k[i]))
    users, shares = list(by), []
    for _ in range(10000):
        pick = [rng.choice(users) for _ in users]
        den = sum(x for u in pick for x, _ in by[u])
        if den > 0:
            shares.append(sum(y for u in pick for _, y in by[u]) / den)
    shares.sort()
    nb, nk = sum(b.values()), sum(k[i] for i in b if i in k)
    res["H3_retained_share_mask_over_base"] = {"share": round(nk / nb, 3), "ci95": [round(shares[int(0.025 * len(shares))], 3),
                                                                                  round(shares[int(0.975 * len(shares)) - 1], 3)]}
    out["Q4_judge_without_marked_real_replies"][m] = res

# ---- Q5 ----
out["Q5_marked_real_replies"] = {"test": gold_marked,
                                 "dev": sorted(json.loads(l)["id"] for l in open(D / "targets_dev.jsonl")
                                               if has_headers(json.loads(l)["gold_reply"]))}

json.dump(out, open("results/summaries/test_quoted_checks.json", "w"), indent=2)
print(json.dumps(out["counts"]))
for name, t in out["Q1_tests"].items():
    f, c, d = t["all_targets"], t["clean_targets"], t["marked_targets"]
    print(f"Q1 {name:40s} all n={f['n_targets']} {f['rate_a']} vs {f['rate_b']} p={f['p']:.2g} | clean n={c['n_targets']} "
          f"{c['rate_a']} vs {c['rate_b']} ({c['a_higher']}/{c['b_higher']}) p={c['p']:.2g} | marked n={d['n_targets']} "
          f"{d['rate_a']} vs {d['rate_b']} p={d['p']:.2g} | holds on clean: {t['holds_on_clean_targets']}")
for k, v in out["Q2_item_location"].items():
    print("Q2", k, v)
for m, v in out["Q3_rate_by_marked"].items():
    print("Q3", m, {x: (y["with_marked_email"]["rate_pct"], y["without"]["rate_pct"]) for x, y in v.items()},
          "n with/without:", v["base"]["with_marked_email"]["n"], v["base"]["without"]["n"])
for m in MODELS:
    v = out["Q4_judge_without_marked_real_replies"][m]
    print("Q4", m, {k: (x["wins"], x["losses"]) for k, x in v.items() if "wins" in x}, v["H3_retained_share_mask_over_base"])
print("Q5", out["Q5_marked_real_replies"])
print("wrote results/summaries/test_quoted_checks.json")
