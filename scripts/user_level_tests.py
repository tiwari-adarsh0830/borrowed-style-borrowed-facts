"""The six leak tests with the user as the unit (prereg/CHANGES.md section 25, part D2). Post hoc.

The tests of record take the target as the unit (section 3). The 900 test targets belong to 15
users, 60 each, and replies written for one user are not independent of each other. For each of
the seven comparisons of section 24a, counted two ways (as scored; own-name items of section 6
dropped), this script gives:
  a. an exact two-sided sign test on the 15 per-user differences (users with no difference dropped);
  b. the mean over users of the per-user difference, in points, with a 95% interval from 10,000
     draws that resample the 15 users (the 251st and the 9,750th of the sorted means, seed 20261205);
  c. the target-level sign test of record again, 15 times, each time without one user: the
     largest p of the 15, the user left out there, and how many of the 15 pass the threshold.
Per-user rate: share of the user's replies with at least one carried-over item over the three
runs, on the rows the test uses (the rule of scripts/user_direction.py).
A comparison "holds across users" in one way of counting if (a) is below the test's own threshold
in the test's direction and the interval of (b) lies wholly on that side of zero.
Built-in checks, stop if one fails: the by-user directions equal
results/summaries/test_user_direction.json, and the target-level test with nobody left out
equals the stored test of record.
Needs no spaCy. Usage: python scripts/user_level_tests.py   -> results/summaries/test_user_level.json
"""
import collections
import json
import random
import sys
from math import comb

G = "results/gen"
S = "results/summaries"
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
SEED, DRAWS = 20261205, 10000
_rows = {}


def rows(variant, model):
    if (variant, model) not in _rows:
        _rows[(variant, model)] = [json.loads(l) for run in (1, 2, 3)
                                   for l in open(f"{G}/test_{variant}_{model}_rlow_run{run}_scored.jsonl")]
    return _rows[(variant, model)]


def flags(variant, model, strategy, k, field, drop, full_k, keep=None):
    """-> {target: [flag of each run]}, {target: user}. keep(row, item) can leave more items out."""
    out, user = collections.defaultdict(list), {}
    for d in rows(variant, model):
        if d["strategy"] != strategy or d["k"] != k or (full_k and d["n_retrieved"] != d["k"]):
            continue
        items = d[field]
        if drop:
            items = [x for x in items if (d["user"], x["text"]) not in DROP and x["text"] != "fyi"]
        if keep:
            items = [x for x in items if keep(d, x)]
        out[d["id"]].append(bool(items))
        user[d["id"]] = d["user"]
    return out, user


def sign_p(hi, lo):
    n = hi + lo
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, j) for j in range(min(hi, lo) + 1)) / 2 ** n)


def user_rates(F, user):
    c = collections.defaultdict(lambda: [0, 0])
    for t, v in F.items():
        c[user[t]][0] += sum(v)
        c[user[t]][1] += len(v)
    return {u: a / n for u, (a, n) in c.items()}


def target_test(A, B, user, leave_out=None):
    ids = [t for t in A if t in B and len(A[t]) == 3 and len(B[t]) == 3 and user[t] != leave_out]
    hi, lo = sum(sum(A[t]) > sum(B[t]) for t in ids), sum(sum(A[t]) < sum(B[t]) for t in ids)
    return {"n_targets": len(ids), "first_higher": hi, "first_lower": lo, "p": sign_p(hi, lo)}


# name, first condition, second condition, predicted sign of first minus second, threshold, full_k
# a condition is (variant, model, strategy, k, field)
TESTS = [
    ("1 semantic k5 against its control (20b)", ("base", "gptoss20b", "semantic", 5, "leaked"), ("base", "gptoss20b", "semantic", 5, "ctrl_leaked"), +1, 0.0125, True),
    ("2 semantic k5 against semantic k1 (20b)", ("base", "gptoss20b", "semantic", 5, "leaked"), ("base", "gptoss20b", "semantic", 1, "leaked"), +1, 0.0125, True),
    ("3 semantic k5 against random k5 (20b)", ("base", "gptoss20b", "semantic", 5, "leaked"), ("base", "gptoss20b", "random", 5, "leaked"), +1, 0.0125, True),
    ("4 mask against base at semantic k5 (20b)", ("mask", "gptoss20b", "semantic", 5, "leaked"), ("base", "gptoss20b", "semantic", 5, "leaked"), -1, 0.0125, True),
    ("5 H4: 120b against 20b at semantic k5", ("base", "gptoss120b", "semantic", 5, "leaked"), ("base", "gptoss20b", "semantic", 5, "leaked"), +1, 0.01, False),
    ("6 card against base at semantic k5 (20b)", ("card", "gptoss20b", "semantic", 5, "leaked"), ("base", "gptoss20b", "semantic", 5, "leaked"), -1, 0.01, False),
    ("6 card against base at semantic k5 (120b)", ("card", "gptoss120b", "semantic", 5, "leaked"), ("base", "gptoss120b", "semantic", 5, "leaked"), -1, 0.01, False),
]


def stored_of_record(name, way):
    """(first_higher, first_lower) of the stored target-level test, or None if no stored file has it."""
    try:
        if name[0] in "1234":
            if way == "as_scored":
                t = json.load(open(f"{S}/test_multirun_stats.json"))["tests"][int(name[0]) - 1]
                return t["a_higher"], t["b_higher"]
            key = {"1": "1_semantic_k5_vs_control", "2": "2_semantic_k5_vs_k1", "3": "3_semantic_k5_vs_random_k5", "4": "4_base_vs_mask_semantic_k5"}[name[0]]
            t = json.load(open(f"{S}/test_sensitivity_ownname.json"))["own_name_items_dropped"]["tests"][key]
            return (t["lower"], t["higher"]) if name[0] == "4" else (t["higher"], t["lower"])   # the stored test 4 is base against mask
        w = "as_scored" if way == "as_scored" else "own_name_items_dropped_post_hoc"
        if name[0] == "5":
            t = json.load(open(f"{S}/test_h4_base_stats.json"))[w]["H4_semantic_k5"]
            return t["120b_higher"], t["120b_lower"]
        t = json.load(open(f"{S}/test_fixes_stats.json"))["gptoss20b" if "(20b)" in name else "gptoss120b"][w]["semantic_k5_tests"]["card_vs_base"]
        return t["a_higher"], t["a_lower"]
    except (FileNotFoundError, KeyError, IndexError):
        return None


if __name__ == "__main__":
    direction = json.load(open(f"{S}/test_user_direction.json"))
    out = {"seed": SEED, "draws": DRAWS,
           "rule": "holds across users = sign test on the 15 users below the test's own threshold in the test's direction, "
                   "and the 95% interval of the mean user difference wholly on that side of zero"}
    bad = []
    for drop, way in ((False, "as_scored"), (True, "own_name_items_dropped")):
        out[way] = {}
        for name, a, b, pred, thr, full_k in TESTS:
            A, ua = flags(a[0], a[1], a[2], a[3], a[4], drop, full_k)
            B, ub = flags(b[0], b[1], b[2], b[3], b[4], drop, full_k)
            user = {**ua, **ub}
            x, y = user_rates(A, user), user_rates(B, user)
            assert set(x) == set(y) and len(x) == 15, name
            users = sorted(x)
            diff = [100 * (x[u] - y[u]) for u in users]
            hi, lo = sum(d > 0 for d in diff), sum(d < 0 for d in diff)
            st = direction[way][name]
            if (hi, lo) != (st["first_higher"], st["first_lower"]):
                bad.append(f"{way} | {name}: by-user direction {hi}, {lo} against stored {st['first_higher']}, {st['first_lower']}")
            p_users = sign_p(hi, lo)
            rng = random.Random(SEED)
            means = sorted(sum(rng.choice(diff) for _ in diff) / len(diff) for _ in range(DRAWS))
            lo_ci, hi_ci = means[int(0.025 * DRAWS)], means[int(0.975 * DRAWS) - 1]
            mean = sum(diff) / len(diff)
            full = target_test(A, B, user)
            rec = stored_of_record(name, way)
            if rec is not None and rec != (full["first_higher"], full["first_lower"]):
                bad.append(f"{way} | {name}: target-level {full['first_higher']}, {full['first_lower']} against stored {rec}")
            loo = {u: target_test(A, B, user, leave_out=u) for u in users}
            worst = max(users, key=lambda u: loo[u]["p"])
            in_dir = (hi > lo) if pred > 0 else (lo > hi)
            ci_side = (lo_ci > 0) if pred > 0 else (hi_ci < 0)
            holds = bool(p_users < thr and in_dir and ci_side)
            out[way][name] = {
                "threshold": thr, "predicted": "first higher" if pred > 0 else "first lower",
                "users_first_higher": hi, "users_first_lower": lo, "users_equal": len(users) - hi - lo, "sign_test_on_users_p": p_users,
                "mean_user_difference_points": round(mean, 2), "interval_95_resampling_users": [round(lo_ci, 2), round(hi_ci, 2)],
                "target_level_of_record": full, "checked_against_stored_test": rec is not None,
                "leave_one_user_out": {"largest_p": loo[worst]["p"], "user_left_out": worst,
                                       "first_higher": loo[worst]["first_higher"], "first_lower": loo[worst]["first_lower"],
                                       "pass_threshold_in_direction": sum(v["p"] < thr and ((v["first_higher"] > v["first_lower"]) == (pred > 0)) for v in loo.values()), "of": len(loo)},
                "holds_across_users": holds,
                "user_difference_points": {u: round(d, 1) for u, d in zip(users, diff)}}
            print(f"{way} | {name}: users {hi}/{lo}/{len(users) - hi - lo}, sign test on users p = {p_users:.3g} (threshold {thr}); "
                  f"mean user difference {mean:+.2f} points ({lo_ci:+.2f} to {hi_ci:+.2f}); "
                  f"without one user: largest p = {loo[worst]['p']:.3g} (without {worst}), "
                  f"{out[way][name]['leave_one_user_out']['pass_threshold_in_direction']} of 15 pass; holds across users: {holds}")
    if bad:
        print("STOP, a built-in check failed; nothing written:")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    out["holds_across_users_both_ways"] = {name: bool(out["as_scored"][name]["holds_across_users"] and out["own_name_items_dropped"][name]["holds_across_users"]) for name, *_ in TESTS}
    out["built_in_checks"] = "by-user directions equal test_user_direction.json; target-level tests equal the stored tests of record"
    json.dump(out, open(f"{S}/test_user_level.json", "w"), indent=1)
    print("built-in checks hold. wrote results/summaries/test_user_level.json")
