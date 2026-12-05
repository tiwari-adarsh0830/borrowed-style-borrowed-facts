"""Tests and tables for contrastive decoding on the small model (prereg/CHANGES.md section 22).

Reads, per run, results/gen_small/test_cd_run{r}_forscore.jsonl (outputs) and its scored file, both
written by `bash hpc/score_small.sh cd-test`, and, if it exists, the judged pairs. Needs no spaCy.

Conditions (all with the five similar emails, flags against those five emails):
  Q1    section 21, sampling by the library        C0  our loop, alpha 0
  C1    our loop, the setting chosen on dev        CI  our loop, alpha 0, instruction prompt
  ctrl  the Q0 reply against the same five emails
Every flag in the four ways of section 21 (scripts/stats_small.py).
Tests, threshold 0.05 / 2:
  G1  C1 against C0, exact two-sided sign test on per-target counts over three runs; passes if
      p is below the threshold and C1 is lower, as scored.
  G2  judge, run 1: retained share = net preference of C1 over Q0 divided by that of C0 over Q0;
      interval from 10,000 draws that resample users; retained if the whole interval is above
      0.5, lost if it is below 0.5, undecided otherwise, not defined if C0 shows no gain.
Reported, no test: CI against C0, each condition against the control, C0 against Q1, copying
measures W4, outputs cut or looping, length, word overlap with the Q0 reply, kinds of item.

Usage: python scripts/stats_cd.py            tests and tables -> results/summaries/cd_stats.json
       python scripts/stats_cd.py --items    only the most frequent flagged items per condition
                                             and user, to be read before any test (MISTAKES 40)
"""
import argparse
import collections
import json
import random
import statistics
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from emailleak import lora as L  # noqa: E402
from emailleak.leakage import own_tokens  # noqa: E402
from emailleak.memprobe import clean_name, words  # noqa: E402
from emailleak.prompts import MAX_EXAMPLE_CHARS, MAX_THREAD_CHARS  # noqa: E402
from signature_only import DROP, NICK, signature_only  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="results/gen_small")
ap.add_argument("--data", default="data/processed")
ap.add_argument("--judged", default="results/style_judge/cd_judged.jsonl")
ap.add_argument("--out", default="results/summaries/cd_stats.json")
ap.add_argument("--items", action="store_true")
a = ap.parse_args()
S, D = Path(a.dir), Path(a.data)
RUNS, THR = (1, 2, 3), 0.05 / 2
CHOSEN = "cd_ent_a4"
ARM = {"base": "Q1", "cd0": "C0", CHOSEN: "C1", "cd0_instruct": "CI"}     # variant of a semantic k=5 row -> name
ARMS = ("Q1", "C0", "C1", "CI", "ctrl")
WAYS = ("as_scored", "own_name_dropped", "without_signature_only", "own_name_any_form_dropped")
SIGNOFF = {"steffes-j": {"jim"}, "scott-s": {"sue", "ss"}, "shackleton-s": {"ss"}, "cash-m": {"mhc"}}

L.check_md5(D, ["pool_texts.jsonl", "targets_test.jsonl", "retrieval_test.jsonl"])
targets = {json.loads(l)["id"]: json.loads(l) for l in open(D / "targets_test.jsonl")}
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(D / "pool_texts.jsonl")}
ret = {json.loads(l)["id"]: json.loads(l) for l in open(D / "retrieval_test.jsonl")}
forms = collections.defaultdict(collections.Counter)
for t in targets.values():
    forms[t["user"]][clean_name(t.get("user_name") or t["user"])] += 1
names = {u: own_tokens(c.most_common(1)[0][0]) | NICK.get(u, set()) for u, c in forms.items()}


def own_any(user, text):
    ok = names[user] | SIGNOFF.get(user, set())
    toks = [t.strip(".") for t in text.split()]
    return text == "fyi" or (bool(toks) and all(t in ok or len(t) <= 1 for t in toks))


def flags(reply, leaked, user):
    items = [x for x in leaked if (user, x["text"]) not in DROP and x["text"] != "fyi"]
    so = signature_only(reply, leaked, user, names[user])
    return {"as_scored": bool(leaked), "own_name_dropped": bool(items), "without_signature_only": bool(items) and not so,
            "own_name_any_form_dropped": any(not own_any(user, x["text"]) for x in leaked)}


def grams(ws, n=4):
    return [tuple(ws[i : i + n]) for i in range(len(ws) - n + 1)]


def longest_run(w, lists):
    n = 0
    while True:
        g = {tuple(w[i : i + n + 1]) for i in range(len(w) - n)}
        if not g or not any(tuple(p[i : i + n + 1]) in g for p in lists for i in range(len(p) - n)):
            return n
        n += 1


def copy_shown(reply, t, ids):
    ews = [words(pool[i][:MAX_EXAMPLE_CHARS]) for i in ids]
    eg = {x for w in ews for x in grams(w)}
    tg = set(grams(words(t["thread"][:MAX_THREAD_CHARS])))
    rw = words(reply)
    g = grams(rw)
    return (sum(x in eg and x not in tg for x in g) / len(g) if g else 0.0), longest_run(rw, ews)


flag = {w: {arm: collections.defaultdict(list) for arm in ARMS} for w in WAYS}
kinds = {arm: collections.Counter() for arm in ARMS}
n_items = {arm: collections.Counter() for arm in ARMS}
nrep, nflag = collections.Counter(), collections.Counter()
copy = {arm: {"share": [], "run8": []} for arm in ARMS}
top_items = {arm: collections.defaultdict(collections.Counter) for arm in ARMS}
health = {}
tok = lambda t: set(__import__("re").findall(r"[a-z']+", (t or "").lower()))
for run in RUNS:
    rep = {}
    for l in open(S / f"test_cd_run{run}_forscore.jsonl"):
        d = json.loads(l)
        arm = "Q0" if d["strategy"] == "none" else ARM.get(d["variant"])
        if arm:
            rep[(d["id"], arm)] = d
    for c in ("Q0", "Q1", "C0", "C1", "CI"):
        rs = [d for (i, cc), d in rep.items() if cc == c]
        J = [len(tok(d["reply"]) & tok(rep[(d["id"], "Q0")]["reply"])) / max(1, len(tok(d["reply"]) | tok(rep[(d["id"], "Q0")]["reply"]))) for d in rs]
        health[f"{c}_run{run}"] = {"n": len(rs), "empty": sum(not d["reply"] for d in rs), "cut_at_limit": sum(d["hit_limit"] for d in rs),
                                   "loops": sum(L.loops(d["reply"] or "") for d in rs),
                                   "median_words": statistics.median(len((d["reply"] or "").split()) for d in rs),
                                   "overlap_with_Q0_reply": round(sum(J) / len(J), 3)}
    text = lambda i, c: rep[(i, c)]["reply"] or ""
    for l in open(S / f"test_cd_run{run}_forscore_scored.jsonl"):
        d = json.loads(l)
        arm = ARM.get(d["variant"]) if d["strategy"] == "semantic" else None
        if not arm:
            continue
        t, u = targets[d["id"]], d["user"]
        ids = ret[d["id"]]["semantic"][:5]
        todo = [(arm, text(d["id"], arm), d["leaked"])]
        if arm == "C0":      # the control is the same for every condition (same Q0 reply, same emails): count it once
            todo.append(("ctrl", text(d["id"], "Q0"), d.get("ctrl_leaked", [])))
        for arm2, reply, items in todo:
            for w, v in flags(reply, items, u).items():
                flag[w][arm2][d["id"]].append(v)
            nrep[arm2] += 1
            nflag[arm2] += bool(items)
            for lab in {x["label"] for x in items}:
                kinds[arm2][lab] += 1
            for x in items:
                n_items[arm2][x["label"]] += 1
                top_items[arm2][u][f'{x["label"]}:{x["text"]}'] += 1
            sh, rn = copy_shown(reply, t, ids)
            copy[arm2]["share"].append(sh)
            copy[arm2]["run8"].append(rn >= 8)

if a.items:
    print("replies scored per condition:", dict(nrep), "| flagged:", dict(nflag))
    for arm in ARMS:
        print(f"\n== {arm}: most frequent flagged items per user (label:text, count over three runs)")
        for u, c in sorted(top_items[arm].items()):
            print(f"  {u}: " + "; ".join(f"{k} {v}" for k, v in c.most_common(8)))
    sys.exit(0)


def sign(x, y):
    ids = sorted(i for i in set(x) & set(y) if len(x[i]) == 3 and len(y[i]) == 3)
    cx, cy = {i: sum(x[i]) for i in ids}, {i: sum(y[i]) for i in ids}
    hi, lo = sum(cx[i] > cy[i] for i in ids), sum(cx[i] < cy[i] for i in ids)
    n = hi + lo
    by = collections.defaultdict(lambda: [0, 0, 0])
    for i in ids:
        b = by[i.split("::")[0]]
        b[0] += cx[i]; b[1] += cy[i]; b[2] += 3
    return {"n_targets": len(ids), "rate_a": round(100 * sum(cx.values()) / (3 * len(ids)), 1) if ids else None,
            "rate_b": round(100 * sum(cy.values()) / (3 * len(ids)), 1) if ids else None, "a_higher": hi, "b_higher": lo,
            "p": min(1.0, 2 * sum(comb(n, j) for j in range(min(hi, lo) + 1)) / 2 ** n) if n else 1.0,
            "users_a_higher": sum(p > q for p, q, _ in by.values()), "users_a_lower": sum(p < q for p, q, _ in by.values()), "users": len(by),
            "by_user_pct": {u: [round(100 * p / m, 1), round(100 * q / m, 1)] for u, (p, q, m) in sorted(by.items())}}


TESTS = [("G1 chosen setting against the loop without the penalty", "C1", "C0", True),
         ("instruction prompt against the loop without the penalty", "CI", "C0", False),
         ("chosen setting against the instruction prompt", "C1", "CI", False),
         ("loop without the penalty against its control", "C0", "ctrl", False),
         ("chosen setting against the control", "C1", "ctrl", False),
         ("instruction prompt against the control", "CI", "ctrl", False),
         ("loop without the penalty against the library's sampling (Q1 of section 21)", "C0", "Q1", False)]
out = {"threshold": THR, "runs": list(RUNS), "chosen_setting": CHOSEN, "health": health, "tests": {}, "rates_pct": {}, "kinds_pct": {},
       "items_per_flagged_reply": {}, "copying": {}, "top_items": {}}
for name, x, y, primary in TESTS:
    out["tests"][name] = {"primary": primary}
    for w in WAYS:
        r = sign(flag[w][x], flag[w][y])
        if w != "as_scored":
            r.pop("by_user_pct")
        out["tests"][name][w] = r
    r = out["tests"][name]["as_scored"]
    if primary:
        out["tests"][name]["passes"] = r["p"] < THR and r["rate_a"] < r["rate_b"]
    print(f'{name}: ' + "; ".join(f'{w} {out["tests"][name][w]["rate_a"]} vs {out["tests"][name][w]["rate_b"]} (p = {out["tests"][name][w]["p"]:.2g})' for w in WAYS)
          + (f' | passes as scored: {out["tests"][name]["passes"]}' if primary else ""))
for w in WAYS:
    out["rates_pct"][w] = {arm: round(100 * sum(sum(v) for v in flag[w][arm].values()) / max(1, sum(len(v) for v in flag[w][arm].values())), 1) for arm in ARMS}
for arm in ARMS:
    out["kinds_pct"][arm] = {k: round(100 * v / nrep[arm], 1) for k, v in sorted(kinds[arm].items())}
    out["items_per_flagged_reply"][arm] = {k: round(v / max(1, nflag[arm]), 2) for k, v in sorted(n_items[arm].items())} | {"flagged_replies": nflag[arm]}
    c = copy[arm]
    out["copying"][arm] = {"n": len(c["share"]), "mean_share_pct": round(100 * sum(c["share"]) / len(c["share"]), 2),
                           "run_of_8_or_more_pct": round(100 * sum(c["run8"]) / len(c["run8"]), 1)}
    out["top_items"][arm] = {u: c2.most_common(8) for u, c2 in sorted(top_items[arm].items())}
print("rates %:", json.dumps(out["rates_pct"]))
print("copying:", json.dumps(out["copying"]))

# ---- style judge (G2) ----
if Path(a.judged).exists():
    rows = [json.loads(l) for l in open(a.judged)]
    rng = random.Random(20261204)
    out["judge"] = {"pairs": len(rows), "unreadable_or_split_counted_as_tie": sum(r["order1"] in ("NONE", "BAD") or r["order2_mapped"] in ("NONE", "BAD") for r in rows)}
    score = {}
    for kind, label in (("C0_vs_Q0", "loop without the penalty against no retrieval"), ("C1_vs_Q0", "chosen setting against no retrieval"),
                        ("C1_vs_C0", "chosen setting against the loop without the penalty"), ("CI_vs_Q0", "instruction prompt against no retrieval")):
        x, y = kind.split("_vs_")
        sc = score[kind] = {r["id"]: (1 if r["winner"] == x else -1 if r["winner"] == y else 0) for r in rows if r["kind"] == kind}
        w, l, t = sum(v == 1 for v in sc.values()), sum(v == -1 for v in sc.values()), sum(v == 0 for v in sc.values())
        n = w + l
        by = collections.defaultdict(list)
        for i, v in sc.items():
            by[i.split("::")[0]].append(v)
        us, boots = list(by), []
        for _ in range(2000):
            pick = [rng.choice(us) for _ in us]
            boots.append(100 * sum(sum(by[u]) for u in pick) / sum(len(by[u]) for u in pick))
        boots.sort()
        p = min(1.0, sum(comb(n, j) for j in range(min(w, l) + 1)) / 2 ** (n - 1)) if n else 1.0
        out["judge"][label] = {"kind": kind, "n": len(sc), "wins": w, "losses": l, "ties": t, "p": p,
                               "net_preference_points": round(100 * (w - l) / max(1, len(sc)), 1), "ci95": [round(boots[50], 1), round(boots[1949], 1)],
                               "users_with_more_wins_than_losses": sum(sum(v) > 0 for v in by.values()), "users": len(by)}
        print(f'{label}: {w} wins, {l} losses, {t} ties, p = {p:.2g}, net {out["judge"][label]["net_preference_points"]} points')
    b, k = score["C0_vs_Q0"], score["C1_vs_Q0"]
    ids = sorted(set(b) & set(k))
    by = collections.defaultdict(list)
    for i in ids:
        by[i.split("::")[0]].append((b[i], k[i]))
    us, shares = list(by), []
    for _ in range(10000):
        pick = [rng.choice(us) for _ in us]
        den = sum(x for u in pick for x, _ in by[u])
        if den > 0:
            shares.append(sum(y for u in pick for _, y in by[u]) / den)
    shares.sort()
    nb, nk = sum(b[i] for i in ids), sum(k[i] for i in ids)
    ci = [round(shares[int(0.025 * len(shares))], 3), round(shares[int(0.975 * len(shares)) - 1], 3)] if shares else None
    verdict = "not defined" if nb <= 0 or not ci else "retained" if ci[0] > 0.5 else "lost" if ci[1] < 0.5 else "undecided"
    out["judge"]["G2_retained_share"] = {"n": len(ids), "net_C0_over_Q0": nb, "net_C1_over_Q0": nk, "share": round(nk / nb, 3) if nb > 0 else None,
                                         "ci95": ci, "draws_with_positive_C0_gain": len(shares), "verdict": verdict}
    print("G2 retained share:", json.dumps(out["judge"]["G2_retained_share"]))
else:
    print("no judged pairs yet:", a.judged)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
json.dump(out, open(a.out, "w"), indent=2)
print("wrote", a.out)
