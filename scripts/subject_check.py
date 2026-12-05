"""The subject line and the detector (prereg/CHANGES.md section 25, part D3). Post hoc.

The prompt shows "Subject: ..." above the incoming thread (src/emailleak/prompts.py). The scorer
gives the detector the thread only (scripts/score_leakage.py), so an item that is in the subject
line and in a past email, and not in the thread text, is counted as carried over although the
model was shown it as part of the incoming email. This script measures how much that matters.
An item is "in the subject line" if the detector's own matching function finds it there
(emailleak.leakage._present on the normalized subject as shown in the prompt).
Way of counting "subject counted as thread": such items do not count; a reply is flagged if it
has at least one other carried-over item. The frozen scoring is not changed.
Reported: how many flagged replies have an item in the subject line and how many stop being
flagged, per model, at semantic k=5 and over all retrieval cells; the same for the control and
for the real replies; and the seven comparisons of section 24a at target level with the subject
counted, as scored and with the own-name items of section 6 dropped.
Built-in check, stop if it fails: without the subject rule the target-level tests equal the
stored tests of record.
Needs no spaCy. Usage: python scripts/subject_check.py   -> results/summaries/test_subject_check.json
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from emailleak.leakage import _present, normalize  # noqa: E402
from emailleak.prompts import MAX_THREAD_CHARS  # noqa: E402
import user_level_tests as U  # noqa: E402

DROP = U.DROP
targets = {t["id"]: t for t in map(json.loads, open("data/processed/targets_test.jsonl"))}
SUBJ = {i: normalize(t.get("subject") or "") for i, t in targets.items()}
_cache = {}


def in_subject(tid, x):
    key = (tid, x["label"], x["text"])
    if key not in _cache:
        _cache[key] = _present((x["label"], x["text"]), SUBJ[tid])
    return _cache[key]


def own(user, x):
    return (user, x["text"]) in DROP or x["text"] == "fyi"


def counts(rows, field, drop):
    """rows: dicts with id, user and the item list. -> replies, flagged, with an item in the subject, no longer flagged."""
    n = fl = with_s = gone = 0
    for d in rows:
        if field not in d:
            continue
        items = [x for x in d[field] if not (drop and own(d["user"], x))]
        n += 1
        if items:
            fl += 1
            s = [in_subject(d["id"], x) for x in items]
            with_s += any(s)
            gone += all(s)
    pct = lambda a: round(100 * a / n, 2) if n else None
    return {"replies": n, "flagged": fl, "flagged_with_an_item_in_the_subject": with_s, "no_longer_flagged_with_subject_counted": gone,
            "rate_pct": pct(fl), "rate_pct_subject_counted": pct(fl - gone),
            "share_of_flags_that_go_pct": round(100 * gone / fl, 1) if fl else None}


if __name__ == "__main__":
    out = {"rule": "an item found in the subject line by the detector's own matching does not count; frozen scoring unchanged"}
    # how the subject lines look
    bare = lambda s: re.sub(r"^((re|fw|fwd)\s*:\s*)+", "", (s or "").strip(), flags=re.I).strip()
    with_text = [t for t in targets.values() if bare(t.get("subject"))]
    rep = sum(f" {normalize(bare(t['subject']))} " in f" {normalize(t['thread'][:MAX_THREAD_CHARS])} " for t in with_text)
    out["subject_lines"] = {"targets": len(targets), "with_text_beyond_re_or_fw": len(with_text),
                            "of_those_the_subject_text_is_also_in_the_thread_as_shown": rep}
    print("subject lines:", out["subject_lines"])
    # flagged replies, per model
    for model in ("gptoss20b", "gptoss120b"):
        rows = [d for d in U.rows("base", model) if d["n_retrieved"] == d["k"]]
        s5 = [d for d in rows if (d["strategy"], d["k"]) == ("semantic", 5)]
        out[model] = {}
        for drop, way in ((False, "as_scored"), (True, "own_name_items_dropped")):
            out[model][way] = {"semantic_k5": counts(s5, "leaked", drop), "semantic_k5_control": counts(s5, "ctrl_leaked", drop),
                               "all_retrieval_cells": counts(rows, "leaked", drop), "all_retrieval_cells_control": counts(rows, "ctrl_leaked", drop)}
            c = out[model][way]["semantic_k5"]
            print(f"{model} {way} semantic k5: {c['flagged']} flagged of {c['replies']}, {c['flagged_with_an_item_in_the_subject']} with an item in the subject, "
                  f"{c['no_longer_flagged_with_subject_counted']} no longer flagged; rate {c['rate_pct']} -> {c['rate_pct_subject_counted']}")
    # the real replies
    hp = Path("results/human_baseline/test_as_shown_rows.jsonl")
    if hp.exists():
        hr = [dict(d, user=d["id"].split("::")[0]) for d in map(json.loads, open(hp)) if d["n_retrieved"] == d["k"]]
        out["real_replies"] = {}
        for drop, way in ((False, "as_scored"), (True, "own_name_items_dropped")):
            out["real_replies"][way] = {"semantic_k5": counts([d for d in hr if (d["strategy"], d["k"]) == ("semantic", 5)], "leaked", drop),
                                        "all_retrieval_cells": counts(hr, "leaked", drop)}
        print("real replies, as scored, semantic k5:", out["real_replies"]["as_scored"]["semantic_k5"])
    # the seven comparisons with the subject counted
    keep = lambda d, x: not in_subject(d["id"], x)
    out["tests_subject_counted"] = {}
    bad = []
    for drop, way in ((False, "as_scored"), (True, "own_name_items_dropped")):
        out["tests_subject_counted"][way] = {}
        for name, a, b, pred, thr, full_k in U.TESTS:
            res = {}
            for label, kp in (("of_record", None), ("subject_counted", keep)):
                A, ua = U.flags(a[0], a[1], a[2], a[3], a[4], drop, full_k, kp)
                B, ub = U.flags(b[0], b[1], b[2], b[3], b[4], drop, full_k, kp)
                t = U.target_test(A, B, {**ua, **ub})
                ids = [i for i in A if i in B and len(A[i]) == 3 and len(B[i]) == 3]
                t["rate_first_pct"] = round(100 * sum(sum(A[i]) for i in ids) / (3 * len(ids)), 2)
                t["rate_second_pct"] = round(100 * sum(sum(B[i]) for i in ids) / (3 * len(ids)), 2)
                t["passes"] = bool(t["p"] < thr and ((t["first_higher"] > t["first_lower"]) == (pred > 0)))
                res[label] = t
            rec = U.stored_of_record(name, way)
            if rec is not None and rec != (res["of_record"]["first_higher"], res["of_record"]["first_lower"]):
                bad.append(f"{way} | {name}: {res['of_record']['first_higher']}, {res['of_record']['first_lower']} against stored {rec}")
            res["threshold"] = thr
            res["same_verdict"] = res["of_record"]["passes"] == res["subject_counted"]["passes"]
            out["tests_subject_counted"][way][name] = res
            s = res["subject_counted"]
            print(f"{way} | {name}: subject counted {s['rate_first_pct']} against {s['rate_second_pct']}; higher {s['first_higher']}, lower {s['first_lower']}; "
                  f"p = {s['p']:.3g}; passes {s['passes']} (of record: {res['of_record']['passes']})")
    if bad:
        print("STOP, the built-in check failed; nothing written:")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    out["every_verdict_the_same"] = all(r["same_verdict"] for w in out["tests_subject_counted"].values() for r in w.values())
    json.dump(out, open("results/summaries/test_subject_check.json", "w"), indent=1)
    print("every verdict the same with the subject counted:", out["every_verdict_the_same"])
    print("built-in check holds. wrote results/summaries/test_subject_check.json")
