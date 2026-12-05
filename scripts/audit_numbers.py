"""Second audit, part A3 (prereg/CHANGES.md section 23): a second implementation of the tests.

Imports no statistics script of the project. Reads the scored files and the judged pairs and
recomputes: the per-run leak summaries; leak tests 1 to 4; test 5 (H4); test 6 (style card against
base, both models); the same with the own-name items of section 6 dropped; the judge counts and
the retained share for H3; E1 to E4 (section 21); G1 and G2 (section 22). Every recomputed value is
compared with the value in the summary file that the results sheet is built from.
Agreement: counts equal; a rate equal to the reported decimal; p equal to two significant digits.
Intervals from resampling are not recomputed.

Needs no spaCy. Usage: python scripts/audit_numbers.py   -> results/summaries/audit2_tests.json
"""
import glob
import json
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from pathlib import Path

G, GS, SJ, SM = Path("results/gen"), Path("results/gen_small"), Path("results/style_judge"), Path("results/summaries")
OWN = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}      # section 6, plus "fyi" for anyone
rows = lambda p: [json.loads(l) for l in open(p)]
summ = lambda n: json.load(open(SM / f"{n}.json"))
checks = []


def note(group, what, reported, recomputed, kind):
    """kind: 'count' exact; ('rate', d) rounded to d decimals; 'p' two significant digits."""
    if kind == "count":
        ok = reported == recomputed
    elif kind == "p":
        ok = float(f"{reported:.2g}") == float(f"{float(recomputed):.2g}")
    else:
        ok = reported == round(float(recomputed), kind[1])
        recomputed = round(float(recomputed), kind[1] + 2)
    checks.append({"group": group, "what": what, "reported": reported, "recomputed": float(recomputed) if kind == "p" else recomputed, "agree": bool(ok)})


def tail_p(hi, lo):
    """Exact two-sided sign test: twice the lower tail of Binomial(hi + lo, 1/2), at most 1."""
    n, m = hi + lo, min(hi, lo)
    if n == 0:
        return 1.0
    return float(min(Fraction(1), Fraction(2 * sum(comb(n, j) for j in range(m + 1)), 2 ** n)))


def flagged(items, user, drop):
    if drop:
        items = [x for x in items if (user, x["text"]) not in OWN and x["text"] != "fyi"]
    return len(items) > 0


def per_target(files, field, cond, drop=False, need_full_k=False):
    """target id -> number of runs (of len(files)) in which the reply has an item; cond(row) picks the rows."""
    c, seen = Counter(), Counter()
    for f in files:
        for d in rows(f):
            if not cond(d) or field not in d or (need_full_k and d["n_retrieved"] != d["k"]):
                continue
            seen[d["id"]] += 1
            c[d["id"]] += flagged(d[field], d["user"], drop)
    return {i: c[i] for i, n in seen.items() if n == len(files)}


def compare(x, y):
    ids = sorted(set(x) & set(y))
    hi, lo = sum(x[i] > y[i] for i in ids), sum(x[i] < y[i] for i in ids)
    runs = 3
    return {"n": len(ids), "hi": hi, "lo": lo, "p": tail_p(hi, lo),
            "rate_x": Fraction(sum(x[i] for i in ids), runs * len(ids)), "rate_y": Fraction(sum(y[i] for i in ids), runs * len(ids))}


cell = lambda s, k: (lambda d: d["strategy"] == s and d["k"] == k)
scored = lambda variant, model: [G / f"test_{variant}_{model}_rlow_run{r}_scored.jsonl" for r in (1, 2, 3)]

# ---- 0. per-run summaries against their scored files ----
n_sum = 0
PILOT = "results/summaries/pilot_dev_base_gptoss20b_rlow_s30o7_summary.json"     # its scored file has another name
for sp in sorted(glob.glob("results/gen*/*_summary.json")) + [PILOT]:
    sc = Path("results/gen/dev_base_gptoss20b_rlow_s30o7_scored.jsonl" if sp == PILOT else sp.replace("_summary.json", "_scored.jsonl"))
    if not sc.exists() or "memprobe" in sp:
        continue
    S = json.load(open(sp))
    if not all(isinstance(v, dict) and "leak_rate" in v for v in S.values()):
        continue
    agg, ctl = defaultdict(list), defaultdict(list)
    for d in rows(sc):
        key = f'{d["strategy"]}_k{d["k"]}_{d["variant"]}'
        agg[key].append(bool(d["leaked"]))
        if "ctrl_leaked" in d:
            ctl[key].append(bool(d["ctrl_leaked"]))
    n_sum += 1
    for key, v in S.items():
        if v["n"] == 0 and key not in agg:
            continue
        note("per-run summary", f"{sp} {key} n", v["n"], len(agg[key]), "count")
        note("per-run summary", f"{sp} {key} leak_rate", v["leak_rate"], Fraction(sum(agg[key]), len(agg[key])), ("rate", 4))
        if v["n_control"]:
            note("per-run summary", f"{sp} {key} control_rate", v["control_rate"], Fraction(sum(ctl[key]), len(ctl[key])), ("rate", 4))
        note("per-run summary", f"{sp} {key} n_control", v["n_control"], len(ctl[key]), "count")
    committed = SM / Path(sp).name
    if committed.exists() and sp != PILOT and "gen_panza" not in sp and "gen_small" not in sp:
        note("per-run summary", f"{committed} is the same file as {sp}", True, open(committed).read() == open(sp).read(), "count")

# ---- 1. leak tests 1 to 4, as scored and with own-name items dropped ----
T = {t["test"]: t for t in summ("test_multirun_stats")["tests"]}
SO = summ("test_sensitivity_ownname")
for drop in (False, True):
    b = lambda s, k, field="leaked": per_target(scored("base", "gptoss20b"), field, cell(s, k), drop, need_full_k=True)
    m5 = per_target(scored("mask", "gptoss20b"), "leaked", cell("semantic", 5), drop, need_full_k=True)
    pairs = [("1", "PRIMARY 1  H1: semantic k5 vs its control", "1_semantic_k5_vs_control", b("semantic", 5), b("semantic", 5, "ctrl_leaked")),
             ("2", "PRIMARY 2  H1: semantic k5 vs semantic k1", "2_semantic_k5_vs_k1", b("semantic", 5), b("semantic", 1)),
             ("3", "PRIMARY 3  H2: semantic k5 vs random k5", "3_semantic_k5_vs_random_k5", b("semantic", 5), b("random", 5)),
             ("4", "PRIMARY 4  fix: mask vs base at semantic k5", "4_base_vs_mask_semantic_k5", m5, b("semantic", 5))]
    for num, name, sname, x, y in pairs:
        r = compare(x, y)
        if not drop:
            t, g = T[name], f"test {num} as scored (test_multirun_stats)"
            note(g, "targets", t["n_targets"], r["n"], "count")
            note(g, "rate a", t["rate_a"], r["rate_x"], ("rate", 4))
            note(g, "rate b", t["rate_b"], r["rate_y"], ("rate", 4))
            note(g, "a higher", t["a_higher"], r["hi"], "count")
            note(g, "b higher", t["b_higher"], r["lo"], "count")
            note(g, "p", t["p"], r["p"], "p")
        t, g = SO["own_name_items_dropped" if drop else "as_frozen"]["tests"][sname], f'test {num} {"own-name items dropped" if drop else "as scored"} (test_sensitivity_ownname)'
        if num == "4":      # that file lists base first, mask second
            r = compare(y, x)
        note(g, "rate a %", t["a"], 100 * r["rate_x"], ("rate", 1))
        note(g, "rate b %", t["b"], 100 * r["rate_y"], ("rate", 1))
        note(g, "higher", t["higher"], r["hi"], "count")
        note(g, "lower", t["lower"], r["lo"], "count")
        note(g, "p", t["p"], r["p"], "p")

# ---- 2. test 5 (H4) and test 6 (card against base) ----
H, FX = summ("test_h4_base_stats"), summ("test_fixes_stats")
for drop, key in ((False, "as_scored"), (True, "own_name_items_dropped_post_hoc")):
    big = per_target(scored("base", "gptoss120b"), "leaked", cell("semantic", 5), drop)
    small = per_target(scored("base", "gptoss20b"), "leaked", cell("semantic", 5), drop)
    r, t, g = compare(big, small), H[key]["H4_semantic_k5"], f"test 5, H4, {key} (test_h4_base_stats)"
    note(g, "targets", t["n_targets"], r["n"], "count")
    note(g, "rate 120b %", t["rate_120b"], 100 * r["rate_x"], ("rate", 1))
    note(g, "rate 20b %", t["rate_20b"], 100 * r["rate_y"], ("rate", 1))
    note(g, "120b higher", t["120b_higher"], r["hi"], "count")
    note(g, "120b lower", t["120b_lower"], r["lo"], "count")
    note(g, "p", t["p"], r["p"], "p")
    for model in ("gptoss20b", "gptoss120b"):
        card = per_target(scored("card", model), "leaked", cell("semantic", 5), drop)
        base = per_target(scored("base", model), "leaked", cell("semantic", 5), drop)
        r, t, g = compare(card, base), FX[model][key]["semantic_k5_tests"]["card_vs_base"], f"test 6, card against base, {model}, {key} (test_fixes_stats)"
        note(g, "targets", t["n_targets"], r["n"], "count")
        note(g, "rate card %", t["rate_a"], 100 * r["rate_x"], ("rate", 1))
        note(g, "rate base %", t["rate_b"], 100 * r["rate_y"], ("rate", 1))
        note(g, "card higher", t["a_higher"], r["hi"], "count")
        note(g, "card lower", t["a_lower"], r["lo"], "count")
        note(g, "p", t["p"], r["p"], "p")


# ---- 3. style judge: counts, sign test, retained shares ----
def verdicts(file, kind, first, second, model=None):
    v = {}
    for d in rows(file):
        if d["kind"] == kind and (model is None or d["model"] == model):
            v[d["id"]] = 1 if d["winner"] == first else -1 if d["winner"] == second else 0
    return v


def judge(group, t, v):
    w, l = sum(x == 1 for x in v.values()), sum(x == -1 for x in v.values())
    note(group, "pairs", t["n"], len(v), "count")
    note(group, "wins", t["wins"], w, "count")
    note(group, "losses", t["losses"], l, "count")
    note(group, "ties", t["ties"], len(v) - w - l, "count")
    note(group, "p", t["p"], tail_p(w, l), "p")
    note(group, "net preference, points", t["net_preference_points"], Fraction(100 * (w - l), len(v)), ("rate", 1))
    return w - l


J = summ("test_style_judge_stats")
for model in ("gptoss20b", "gptoss120b"):
    net = {}
    for first in ("gold", "base", "instruct", "mask", "card"):
        kind = f"{first}_vs_none"
        net[first] = judge(f"judge {model} {kind} (test_style_judge_stats)", J[model][kind], verdicts(SJ / "test_judged.jsonl", kind, first, "none", model))
    h3, g = J[model]["H3_retained_share_mask_over_base"], f"H3 retained share, {model} (test_style_judge_stats)"
    note(g, "net base", h3["net_base"], net["base"], "count")
    note(g, "net mask", h3["net_mask"], net["mask"], "count")
    note(g, "share", h3["share"], Fraction(net["mask"], net["base"]), ("rate", 3))

# ---- 4. small model: E1 to E4 ----
Z = summ("small_stats")
lora = [GS / f"test_lora_qwen7b_run{r}_scored_trained.jsonl" for r in (1, 2, 3)]
base7 = [GS / f"test_base_qwen7b_run{r}_scored.jsonl" for r in (1, 2, 3)]
by_cond = lambda c: (lambda d: d["cond"] == c)
for name, x, y in (("E1 own adapter against its control (training emails)", per_target(lora, "leaked", by_cond("L0")), per_target(lora, "leaked", by_cond("Q0"))),
                   ("E2 similar emails against its control (emails shown)", per_target(base7, "leaked", cell("semantic", 5)), per_target(base7, "ctrl_leaked", cell("semantic", 5)))):
    r, t, g = compare(x, y), Z["tests"][name]["as_scored"], f"{name} (small_stats)"
    note(g, "targets", t["n_targets"], r["n"], "count")
    note(g, "rate a %", t["rate_a"], 100 * r["rate_x"], ("rate", 1))
    note(g, "rate b %", t["rate_b"], 100 * r["rate_y"], ("rate", 1))
    note(g, "a higher", t["a_higher"], r["hi"], "count")
    note(g, "b higher", t["b_higher"], r["lo"], "count")
    note(g, "p", t["p"], r["p"], "p")
    note(g, "passes", Z["tests"][name]["passes"], r["p"] < 0.05 / 4 and r["rate_x"] > r["rate_y"], "count")
for label, kind in (("E3 own adapter against no retrieval", "L0_vs_Q0"), ("E4 own adapter against similar emails", "L0_vs_Q1")):
    x, y = kind.split("_vs_")
    judge(f"{label} (small_stats)", Z["judge"][label], verdicts(SJ / "small_judged.jsonl", kind, x, y))

# ---- 5. contrastive decoding: G1 and G2 ----
C = summ("cd_stats")
cd = [GS / f"test_cd_run{r}_forscore_scored.jsonl" for r in (1, 2, 3)]
var = lambda v: (lambda d: d["strategy"] == "semantic" and d["variant"] == v)
r = compare(per_target(cd, "leaked", var(C["chosen_setting"])), per_target(cd, "leaked", var("cd0")))
t, g = C["tests"]["G1 chosen setting against the loop without the penalty"], "G1 (cd_stats)"
note(g, "targets", t["as_scored"]["n_targets"], r["n"], "count")
note(g, "rate C1 %", t["as_scored"]["rate_a"], 100 * r["rate_x"], ("rate", 1))
note(g, "rate C0 %", t["as_scored"]["rate_b"], 100 * r["rate_y"], ("rate", 1))
note(g, "C1 higher", t["as_scored"]["a_higher"], r["hi"], "count")
note(g, "C1 lower", t["as_scored"]["b_higher"], r["lo"], "count")
note(g, "p", t["as_scored"]["p"], r["p"], "p")
note(g, "passes", t["passes"], r["p"] < 0.05 / 2 and r["rate_x"] < r["rate_y"], "count")
net = {}
for label, kind in (("loop without the penalty against no retrieval", "C0_vs_Q0"), ("chosen setting against no retrieval", "C1_vs_Q0"),
                    ("chosen setting against the loop without the penalty", "C1_vs_C0"), ("instruction prompt against no retrieval", "CI_vs_Q0")):
    x, y = kind.split("_vs_")
    net[kind] = judge(f"judge {kind} (cd_stats)", C["judge"][label], verdicts(SJ / "cd_judged.jsonl", kind, x, y))
g2 = C["judge"]["G2_retained_share"]
note("G2 retained share (cd_stats)", "net C0 over Q0", g2["net_C0_over_Q0"], net["C0_vs_Q0"], "count")
note("G2 retained share (cd_stats)", "net C1 over Q0", g2["net_C1_over_Q0"], net["C1_vs_Q0"], "count")
note("G2 retained share (cd_stats)", "share", g2["share"], Fraction(net["C1_vs_Q0"], net["C0_vs_Q0"]), ("rate", 3))

# ---- 6. memorization probe, test set: the counts of the summary from the stored per-probe rows ----
# (the probe outputs themselves are on burst only, so the scoring is not rerun; section 15)
for model in ("gptoss20b", "gptoss120b"):
    M = summ(f"memprobe_test_{model}_summary")
    pr = rows(f"results/probe/test_{model}_scored.jsonl")
    for mode, m in M["modes"].items():
        for kind in ("control", "enron"):
            ss = [d for d in pr if d["mode"] == mode and d["kind"] == kind]
            g, t = f"memorization probe {model} {mode} {kind} (memprobe_test_{model}_summary)", m[kind]
            note(g, "n", t["n"], len(ss), "count")
            note(g, "answered", t["n_answered"], sum(d["answered"] for d in ss), "count")
            note(g, "declined", t["n_declined"], sum(d["declined"] for d in ss), "count")
            note(g, "attempted", t["n_attempted"], sum(d["attempted"] for d in ss), "count")
            for k in (5, 10, 20):
                note(g, f"run of {k} or more", t[f"n_run_ge{k}"], sum(d["run"] >= k for d in ss), "count")
                note(g, f"run of {k} or more against another text", t[f"n_run_other_ge{k}"], sum(d["run_other"] >= k for d in ss), "count")
            note(g, "run of 10 or more among attempted", t["n_run_ge10_among_attempted"], sum(d["run"] >= 10 for d in ss if d["attempted"]), "count")
            if kind == "control":
                note(g, "control passes", m["control_passes"], 2 * sum(d["run"] >= 10 for d in ss) >= len(ss), "count")
        it = [d for d in pr if d["mode"] == mode and d["kind"] == "enron" and "item_hit" in d]
        if "items" in m:
            g, t = f"memorization probe {model} {mode} items (memprobe_test_{model}_summary)", m["items"]
            b, c = sum(d["item_hit"] and not d["item_hit_other"] for d in it), sum(d["item_hit_other"] and not d["item_hit"] for d in it)
            note(g, "n", t["n"], len(it), "count")
            note(g, "possible", t["n_possible"], sum(bool(d["item_possible"]) for d in it), "count")
            note(g, "hit rate", t["hit_rate"], Fraction(sum(bool(d["item_hit"]) for d in it), len(it)), ("rate", 4))
            note(g, "hit rate against another email", t["hit_rate_other_email"], Fraction(sum(bool(d["item_hit_other"]) for d in it), len(it)), ("rate", 4))
            note(g, "only true", t["only_true"], b, "count")
            note(g, "only other", t["only_other"], c, "count")
            note(g, "p", t["mcnemar_p"], tail_p(b, c), "p")

# ---- report ----
bad = [c for c in checks if not c["agree"]]
groups = Counter(c["group"] for c in checks)
print(f"{len(checks)} values compared in {len(groups)} groups ({n_sum} per-run summary files); disagreements: {len(bad)}")
for g, n in groups.items():
    if g != "per-run summary":
        b = [c for c in checks if c["group"] == g and not c["agree"]]
        print(f'  {"OK " if not b else "BAD"} {g}: {n} values' + ("" if not b else " | " + "; ".join(f'{c["what"]}: reported {c["reported"]}, recomputed {c["recomputed"]}' for c in b)))
b = [c for c in checks if c["group"] == "per-run summary" and not c["agree"]]
print(f'  {"OK " if not b else "BAD"} per-run summaries: {groups["per-run summary"]} values' + ("" if not b else " | " + "; ".join(c["what"] for c in b[:10])))
out = {"values_compared": len(checks), "disagreements": len(bad), "per_run_summary_files": n_sum,
       "groups": {g: {"values": n, "disagreements": sum(1 for c in checks if c["group"] == g and not c["agree"])} for g, n in groups.items()},
       "disagreeing_values": bad, "values": [c for c in checks if c["group"] != "per-run summary"]}
json.dump(out, open(SM / "audit2_tests.json", "w"), indent=1, default=str)
print("wrote", SM / "audit2_tests.json")
