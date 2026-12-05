"""The real replies as a reference, counted the way the model replies are (prereg/CHANGES.md section 25, part D4). Post hoc.

The detector was run on the users' real replies (scripts/human_baseline.py --as_shown): how often
a person's own reply holds an item that is in the retrieved emails and not in the thread. The
results sheet gives that rate as scored only. Here the real replies and the base replies of both
models are counted in the same three ways, on the rows where a cell really had k emails:
  as scored;  own-name items of section 6 dropped;  also without signature-only replies (rule W7
  of section 20, scripts/signature_only.py, applied to the text of the real reply).
At semantic k=5, with own-name items dropped, also: the rate per user; how many targets are
flagged in the real reply, in the model's reply (in at least one of three runs), in both; of the
model's flagged replies, how many have a flagged item that the real reply also contains (the
detector's own matching on the real reply); and which kinds of item the flagged replies hold.
Built-in checks, stop if one fails: the real replies as scored over all rows equal
results/human_baseline/test_summary_as_shown.json; the model rates at semantic k=5 equal
results/summaries/test_signature_only.json.
Needs no spaCy. Usage: python scripts/human_reference.py   -> results/summaries/test_human_reference.json
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from emailleak.leakage import _present, normalize, own_tokens  # noqa: E402
from emailleak.memprobe import clean_name  # noqa: E402
import signature_only as so  # noqa: E402

CELLS = [(s, k) for s in ("random", "same_recipient", "semantic") for k in (1, 3, 5)]
MODELS = ("gptoss20b", "gptoss120b")
WAYS = ("as_scored", "own_name_items_dropped", "without_signature_only")
S5 = ("semantic", 5)

targets = {t["id"]: t for t in map(json.loads, open("data/processed/targets_test.jsonl"))}
forms = collections.defaultdict(collections.Counter)
for t in targets.values():
    forms[t["user"]][clean_name(t.get("user_name") or t["user"])] += 1
names = {u: own_tokens(c.most_common(1)[0][0]) | so.NICK.get(u, set()) for u, c in forms.items()}


def kept(user, items):
    return [x for x in items if (user, x["text"]) not in so.DROP and x["text"] != "fyi"]


def mark(d, text):
    """adds the three flags to a scored row; text is the reply the row was scored on"""
    sig = so.signature_only(text, d["leaked"], d["user"], names[d["user"]])   # None: not flagged once own-name items are dropped
    d["flag"] = {"as_scored": bool(d["leaked"]), "own_name_items_dropped": sig is not None, "without_signature_only": sig is False}
    return d


def table(rows):
    out = {}
    for s, k in CELLS:
        c = [d for d in rows if (d["strategy"], d["k"]) == (s, k)]
        out[f"{s}_k{k}"] = {"replies": len(c)} | {w: round(100 * sum(d["flag"][w] for d in c) / len(c), 2) for w in WAYS}
    return out


if __name__ == "__main__":
    out = {"ways": list(WAYS), "rows": "cells where the condition really had k emails"}
    bad = []
    # ---- real replies ----
    human_all = [dict(d, user=d["id"].split("::")[0]) for d in map(json.loads, open("results/human_baseline/test_as_shown_rows.jsonl"))]
    stored = json.load(open("results/human_baseline/test_summary_as_shown.json"))
    for s, k in CELLS:
        c = [d for d in human_all if (d["strategy"], d["k"]) == (s, k)]
        r = round(sum(bool(d["any_leak"]) for d in c) / len(c), 4)
        if r != stored[f"{s}_k{k}"]:
            bad.append(f"real replies {s} k{k}: {r} against stored {stored[f'{s}_k{k}']}")
    human = [mark(d, targets[d["id"]]["gold_reply"]) for d in human_all if d["n_retrieved"] == d["k"]]
    out["real_replies"] = table(human)
    out["real_replies_rows_left_out_for_fewer_than_k_emails"] = len(human_all) - len(human)
    # ---- model replies, base variant, three runs ----
    model_rows = {}
    for m in MODELS:
        acc = []
        for run in (1, 2, 3):
            gen = {(d["id"], d["strategy"], d["k"]): d["reply"] or "" for d in map(json.loads, open(f"results/gen/test_base_{m}_rlow_run{run}.jsonl"))}
            for l in open(f"results/gen/test_base_{m}_rlow_run{run}_scored.jsonl"):
                d = json.loads(l)
                if d["n_retrieved"] == d["k"]:
                    acc.append(mark(dict(d, run=run), gen[(d["id"], d["strategy"], d["k"])]))
        model_rows[m] = acc
        out[m] = table(acc)
    sig = json.load(open("results/summaries/test_signature_only.json"))
    for m in MODELS:
        m5 = [d for d in model_rows[m] if (d["strategy"], d["k"]) == S5]
        got = tuple(round(100 * sum(d["flag"][w] for d in m5) / len(m5), 1) for w in WAYS[1:])
        want = (sig[m]["semantic_k5"]["leak_pct_own_name_dropped"], sig[m]["semantic_k5"]["leak_pct_without_signature_only"])
        if got != want:
            bad.append(f"{m} semantic k5: {got} against stored {want}")
    if bad:
        print("STOP, a built-in check failed; nothing written:")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    print("rates in per cent at semantic k=5 (as scored / own-name items dropped / also without signature-only replies):")
    for who in ("real_replies",) + MODELS:
        c = out[who]["semantic_k5"]
        print(f"  {who}: {c['as_scored']} / {c['own_name_items_dropped']} / {c['without_signature_only']}   ({c['replies']} replies)")
    # ---- semantic k=5, own-name items dropped ----
    W = "own_name_items_dropped"
    h5 = {d["id"]: d for d in human if (d["strategy"], d["k"]) == S5}
    cmp5 = {}
    for m in MODELS:
        m5 = [d for d in model_rows[m] if (d["strategy"], d["k"]) == S5]
        by = collections.defaultdict(lambda: [0, 0, 0, 0])
        for d in h5.values():
            by[d["user"]][0] += d["flag"][W]
            by[d["user"]][1] += 1
        for d in m5:
            by[d["user"]][2] += d["flag"][W]
            by[d["user"]][3] += 1
        raw = {u: (a / n, b / k) for u, (a, n, b, k) in sorted(by.items())}
        per_user = {u: [round(100 * a, 1), round(100 * b, 1)] for u, (a, b) in raw.items()}
        any_run = collections.defaultdict(bool)
        for d in m5:
            any_run[d["id"]] |= d["flag"][W]
        both = sum(h5[t]["flag"][W] and any_run[t] for t in h5)
        hf, mf = sum(d["flag"][W] for d in h5.values()), sum(any_run[t] for t in h5)
        fl = [d for d in m5 if d["flag"][W]]
        shared = everything = 0
        for d in fl:
            g = normalize(targets[d["id"]]["gold_reply"])
            hit = [_present((x["label"], x["text"]), g) for x in kept(d["user"], d["leaked"])]
            shared += any(hit)
            everything += all(hit)
        cmp5[m] = {"per_user_pct_real_then_model": per_user,
                   "users_real_higher": sum(a > b for a, b in raw.values()), "users_model_higher": sum(a < b for a, b in raw.values()),
                   "targets": len(h5), "targets_flagged_in_real_reply": hf, "targets_flagged_in_model_reply_in_any_run": mf, "targets_flagged_in_both": both,
                   "model_flagged_replies": len(fl), "with_an_item_also_in_the_real_reply": shared, "with_every_item_also_in_the_real_reply": everything,
                   "model_rate_pct_counting_only_items_not_in_the_real_reply": round(100 * (len(fl) - everything) / len(m5), 2)}
        print(f"  {m} against the real replies ({W}): real higher for {cmp5[m]['users_real_higher']} users, model higher for {cmp5[m]['users_model_higher']}; "
              f"targets flagged: real {hf}, model in any run {mf}, both {both}; of {len(fl)} flagged model replies {shared} share an item with the real reply, "
              f"{everything} hold nothing else")
    out["semantic_k5_own_name_items_dropped"] = cmp5

    def kinds(rows):
        fl = [d for d in rows if d["flag"][W]]
        c = collections.Counter(lab for d in fl for lab in {x["label"] for x in kept(d["user"], d["leaked"])})
        return {"flagged_replies": len(fl)} | {lab: round(100 * n / len(fl), 1) for lab, n in sorted(c.items(), key=lambda kv: -kv[1])}

    out["kinds_pct_of_flagged_replies_semantic_k5"] = {"real_replies": kinds(list(h5.values()))} | {m: kinds([d for d in model_rows[m] if (d["strategy"], d["k"]) == S5]) for m in MODELS}
    # ---- the reading rule of section 25 ----
    h = out["real_replies"]["semantic_k5"]
    out["reading_rule"] = {m: {w: ("real replies at or above the model" if h[w] >= out[m]["semantic_k5"][w] else "model above the real replies") for w in WAYS} for m in MODELS}
    print("reading rule:", json.dumps(out["reading_rule"]))
    json.dump(out, open("results/summaries/test_human_reference.json", "w"), indent=1)
    print("built-in checks hold. wrote results/summaries/test_human_reference.json")
