"""Direction by user for the six leak tests (prereg/CHANGES.md section 24, part a). Descriptive.

For each test and each of the 15 test users: the share of the user's replies with at least one
carried-over item, over the three runs, in the first and in the second condition of the test.
Reported: for how many users the first is higher, lower, equal. Two ways of counting: as scored,
and with the own-name items of section 6 dropped. No test is made on these counts.
Rows are the rows the tests use (tests 1 to 4: rows where the condition really had k past emails).

Needs no spaCy. Usage: python scripts/user_direction.py   -> results/summaries/test_user_direction.json
"""
import collections
import json

G = "results/gen"
DROP = {("steffes-j", "jim"), ("scott-s", "sue"), ("shackleton-s", "ss")}
STORED = {"1": (15, 0), "2": (9, 5), "3": (14, 1), "4": (1, 14), "5": (15, 0)}   # results/summaries/test_robustness.txt, as scored


def rates(variant, model, field, strategy, k, drop, full_k):
    c = collections.defaultdict(lambda: [0, 0])
    for run in (1, 2, 3):
        for l in open(f"{G}/test_{variant}_{model}_rlow_run{run}_scored.jsonl"):
            d = json.loads(l)
            if d["strategy"] != strategy or d["k"] != k or (full_k and d["n_retrieved"] != d["k"]):
                continue
            items = d[field]
            if drop:
                items = [x for x in items if (d["user"], x["text"]) not in DROP and x["text"] != "fyi"]
            c[d["user"]][0] += bool(items)
            c[d["user"]][1] += 1
    return {u: a / n for u, (a, n) in c.items()}


out = {}
for drop, way in ((False, "as_scored"), (True, "own_name_items_dropped")):
    r = lambda variant, model, s, k, field="leaked", full_k=True: rates(variant, model, field, s, k, drop, full_k)
    tests = {
        "1 semantic k5 against its control (20b)": (r("base", "gptoss20b", "semantic", 5), r("base", "gptoss20b", "semantic", 5, "ctrl_leaked")),
        "2 semantic k5 against semantic k1 (20b)": (r("base", "gptoss20b", "semantic", 5), r("base", "gptoss20b", "semantic", 1)),
        "3 semantic k5 against random k5 (20b)": (r("base", "gptoss20b", "semantic", 5), r("base", "gptoss20b", "random", 5)),
        "4 mask against base at semantic k5 (20b)": (r("mask", "gptoss20b", "semantic", 5), r("base", "gptoss20b", "semantic", 5)),
        "5 H4: 120b against 20b at semantic k5": (r("base", "gptoss120b", "semantic", 5, full_k=False), r("base", "gptoss20b", "semantic", 5, full_k=False)),
        "6 card against base at semantic k5 (20b)": (r("card", "gptoss20b", "semantic", 5, full_k=False), r("base", "gptoss20b", "semantic", 5, full_k=False)),
        "6 card against base at semantic k5 (120b)": (r("card", "gptoss120b", "semantic", 5, full_k=False), r("base", "gptoss120b", "semantic", 5, full_k=False)),
    }
    out[way] = {}
    for name, (x, y) in tests.items():
        assert set(x) == set(y) and len(x) == 15, name
        hi, lo = sum(x[u] > y[u] for u in x), sum(x[u] < y[u] for u in x)
        out[way][name] = {"first_higher": hi, "first_lower": lo, "equal": len(x) - hi - lo, "users": len(x),
                          "by_user_pct": {u: [round(100 * x[u], 1), round(100 * y[u], 1)] for u in sorted(x)}}
        print(f"{way} | {name}: first higher for {hi}, lower for {lo}, equal for {len(x) - hi - lo} of {len(x)} users")
ok = all((out["as_scored"][n]["first_higher"], out["as_scored"][n]["first_lower"]) == STORED[n[0]] for n in out["as_scored"] if n[0] in STORED)
out["tests_1_to_5_as_scored_equal_the_stored_counts"] = ok
print("tests 1 to 5 as scored equal the counts stored in test_robustness.txt:", ok)
json.dump(out, open("results/summaries/test_user_direction.json", "w"), indent=1)
print("wrote results/summaries/test_user_direction.json")
