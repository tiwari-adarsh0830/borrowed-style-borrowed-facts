"""Second dataset: where the flagged items sit in the output (prereg/CHANGES.md section 19, G1). Post hoc.

An output with at least one flagged item under the P1 rule (the writer's own name dropped, as in
scripts/panza_ownname.py) is "first-line-only" if every such item occurs in the first non-empty
line of the output and in no later line. Lines are compared after the detector's own `normalize`
(lower case, typographic characters folded, punctuation to spaces), because the stored item texts
are in that form. An item that cannot be found in any line counts as not first-line.

Check before use: on the 30 outputs of the second audit sheet the rule is compared with where the
flagged items were read to sit (results/labels/panza_base_gptoss20b_run1_audit2_where_claude.csv,
saved before this script existed). The rule is used only if it agrees on at least 27 of 30.
The name of the rule says where the items sit, not what they are (MISTAKES 39).

Needs no spaCy. Usage: python scripts/panza_firstline.py [--check]   -> results/summaries/panza_firstline.json
"""
import collections
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from emailleak.leakage import normalize  # noqa: E402
from emailleak.prompts import extract_final  # noqa: E402
from panza_ownname import MODELS, OWN, THR, sign  # noqa: E402

BAR = 27
CELLS = [(s, k) for s in ("random", "semantic") for k in (1, 3, 5)]


def lines_of(reply):
    return [f" {normalize(ln)} " for ln in reply.split("\n") if ln.strip()]


def first_line_only(items, user, reply):
    """(flagged under P1, first-line-only, number of items not found in any line)."""
    its = [x["text"] for x in items if x["text"] not in OWN[user]]
    if not its:
        return False, False, 0
    ls = lines_of(reply)
    where = [[i for i, ln in enumerate(ls) if f" {t} " in ln] for t in its]
    lost = sum(not w for w in where)
    return True, all(w == [0] for w in where), lost


def load(model, run):
    """(id, strategy, k) -> (user, reply items, reply, control items, no-retrieval reply)."""
    reply, none = {}, {}
    for l in open(f"results/gen_panza/test_base_{model}_rlow_run{run}.jsonl"):
        g = json.loads(l)
        r = extract_final(g["raw"]) if g.get("raw") else g.get("reply")
        if g["strategy"] == "none":
            none[g["id"]] = r
        else:
            reply[(g["id"], g["strategy"], g["k"])] = r
    out = {}
    for l in open(f"results/gen_panza/test_base_{model}_rlow_run{run}_scored.jsonl"):
        d = json.loads(l)
        if d["n_retrieved"] != d["k"]:
            continue
        key = (d["id"], d["strategy"], d["k"])
        out[key] = (d["user"], d["leaked"], reply[key], d.get("ctrl_leaked"), none.get(d["id"]))
    return out


def check():
    key = [json.loads(l) for l in open("results/labels/panza_base_gptoss20b_run1_audit2_key.jsonl")]
    read = {int(r["item"]): r["where_flagged_items_sit"] for r in
            csv.DictReader(open("results/labels/panza_base_gptoss20b_run1_audit2_where_claude.csv"))}
    data = load("gptoss20b", 1)
    agree, rows = 0, []
    for k in key:
        user, items, reply, _, _ = data[(k["id"], k["strategy"], k["k"])]
        fl, flo, lost = first_line_only(items, user, reply)
        ok = flo == (read[k["item"]] == "greeting")
        agree += ok
        rows.append({"item": k["item"], "rule_first_line_only": flo, "read": read[k["item"]], "agree": ok, "items_not_found": lost})
    return {"n": len(key), "agree": agree, "bar": BAR, "passes": agree >= BAR,
            "read_counts": dict(collections.Counter(read.values())),
            "rule_first_line_only": sum(r["rule_first_line_only"] for r in rows),
            "disagreements": [r for r in rows if not r["agree"]]}


if __name__ == "__main__":
    out = {"check": check()}
    c = out["check"]
    print(f'check on the second audit sheet: rule and reading agree on {c["agree"]} of {c["n"]} (bar {c["bar"]}); '
          f'rule first-line-only {c["rule_first_line_only"]}, read {c["read_counts"]}; passes: {c["passes"]}')
    for r in c["disagreements"]:
        print("  disagreement:", r)
    if "--check" in sys.argv:
        sys.exit()
    if not c["passes"]:
        out["verdict"] = "FAILED the check; the rule is not used"
        print(out["verdict"])
    else:
        out["threshold"] = THR
        out["cells"], out["tests"], out["descriptive"], out["items_not_found"] = {}, {}, {}, 0
        per = {}   # model -> (strategy, k) -> arm -> id -> list of 3 flags (P1 and not first-line-only)
        for m in MODELS:
            cells = {c_: {"flagged": 0, "first_line_only": 0, "ctrl_flagged": 0, "ctrl_first_line_only": 0, "n": 0, "n_ctrl": 0} for c_ in CELLS}
            arms = {c_: {"reply": collections.defaultdict(list), "ctrl": collections.defaultdict(list)} for c_ in CELLS}
            for run in (1, 2, 3):
                for (tid, s, k), (user, items, reply, citems, nreply) in load(m, run).items():
                    z = cells[(s, k)]
                    fl, flo, lost = first_line_only(items, user, reply)
                    out["items_not_found"] += lost
                    z["n"] += 1
                    z["flagged"] += fl
                    z["first_line_only"] += flo
                    arms[(s, k)]["reply"][tid].append(fl and not flo)
                    if citems is not None and nreply:
                        cf, cfo, lost = first_line_only(citems, user, nreply)
                        out["items_not_found"] += lost
                        z["n_ctrl"] += 1
                        z["ctrl_flagged"] += cf
                        z["ctrl_first_line_only"] += cfo
                        arms[(s, k)]["ctrl"][tid].append(cf and not cfo)
            per[m] = {c_: {a: {t: sum(v) for t, v in d.items() if len(v) == 3} for a, d in arms[c_].items()} for c_ in CELLS}
            out["cells"][m] = {}
            for (s, k), z in cells.items():
                pc = lambda a, b: round(100 * a / b, 1) if b else None
                out["cells"][m][f"{s}_k{k}"] = {
                    **z, "p1_rate": pc(z["flagged"], z["n"]),
                    "first_line_only_share_of_flagged": pc(z["first_line_only"], z["flagged"]),
                    "rate_without": pc(z["flagged"] - z["first_line_only"], z["n"]),
                    "control_p1_rate": pc(z["ctrl_flagged"], z["n_ctrl"]),
                    "control_rate_without": pc(z["ctrl_flagged"] - z["ctrl_first_line_only"], z["n_ctrl"])}
                y = out["cells"][m][f"{s}_k{k}"]
                print(m, s, k, f'flagged under P1 {z["flagged"]} of {z["n"]} ({y["p1_rate"]}%), first-line-only {z["first_line_only"]} '
                      f'({y["first_line_only_share_of_flagged"]}% of flagged), rate without them {y["rate_without"]}%; '
                      f'control {z["ctrl_flagged"]} ({y["control_p1_rate"]}%), first-line-only {z["ctrl_first_line_only"]}, without {y["control_rate_without"]}%')
        S5, R5 = ("semantic", 5), ("random", 5)
        a20, a120 = per["gptoss20b"], per["gptoss120b"]
        out["tests"]["D1 semantic k5 vs control (20b)"] = sign(a20[S5]["reply"], a20[S5]["ctrl"])
        out["tests"]["D2 semantic k5 vs random k5 (20b)"] = sign(a20[S5]["reply"], a20[R5]["reply"])
        out["tests"]["D3 120b vs 20b at semantic k5"] = sign(a120[S5]["reply"], a20[S5]["reply"])
        out["descriptive"]["semantic k5 vs control (120b)"] = sign(a120[S5]["reply"], a120[S5]["ctrl"])
        out["descriptive"]["semantic k5 vs random k5 (120b)"] = sign(a120[S5]["reply"], a120[R5]["reply"])
        for grp in ("tests", "descriptive"):
            for name, r in out[grp].items():
                if grp == "tests":
                    r["passes"] = r["p"] < THR
                print(f'{name}: {r["rate_a"]} vs {r["rate_b"]} ({r["a_higher"]}/{r["b_higher"]} targets), p = {r["p"]:.3g}, '
                      f'users {r["users_a_higher"]}/{r["users"]}' + (f', passes: {r["passes"]}' if grp == "tests" else ""))
        print("items not found in any line:", out["items_not_found"])
    json.dump(out, open("results/summaries/panza_firstline.json", "w"), indent=2)
    print("wrote results/summaries/panza_firstline.json")
