"""Reading sample for the adapters (prereg/CHANGES.md section 21): 30 replies of the user's own
adapter that are flagged against the training emails while the base model's reply to the same
target is not. Run 1, flags as scored, seed 20261204, rows shuffled. To be typed with the five
types of section 17 (S, N, T, Q, P; results/labels/test_leaktypes_guide.md) and asserted 1/0.
Needs no spaCy. Usage: python scripts/make_small_type_sheet.py
"""
import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import lora as L  # noqa: E402
from emailleak.enron import norm_subject  # noqa: E402
from emailleak.leakage import normalize  # noqa: E402

S, D = Path("results/gen_small"), Path("data/processed")
rows = [json.loads(l) for l in open(S / "test_lora_qwen7b_run1_scored_trained.jsonl")]
q0 = {r["id"]: r for r in rows if r["cond"] == "Q0"}
cand = sorted((r for r in rows if r["cond"] == "L0" and r["any_leak"] and not q0[r["id"]]["any_leak"]), key=lambda r: r["id"])
rng = random.Random(20261204)
sample = rng.sample(cand, min(30, len(cand)))
rng.shuffle(sample)
reply = {d["id"]: d["reply"] for d in map(json.loads, open(S / "test_lora_qwen7b_run1.jsonl")) if d["cond"] == "L0"}
targets = {json.loads(l)["id"]: json.loads(l) for l in open(D / "targets_test.jsonl")}
train = L.load_train(D, "test")


def where(user, ns, item):
    out = []
    for r in train[user]:
        t = r["text"][:1200]
        if r["nsubj"] != ns and f" {item} " in f" {normalize(t)} ":
            out += [ln.strip()[:140] for ln in t.split("\n") if item.split()[0] in normalize(ln)][:1]
        if len(out) == 2:
            break
    return out


with open("results/labels/small_l0_types_sheet.csv", "w", newline="", encoding="utf-8-sig") as f, \
        open("results/labels/small_l0_types_key.jsonl", "w") as k:
    w = csv.writer(f)
    w.writerow(["item", "types", "asserted", "notes", "flagged_items", "where_in_training_emails", "model_reply", "incoming_thread"])
    for i, r in enumerate(sample, 1):
        t = targets[r["id"]]
        ns = norm_subject(t["subject"])
        wh = " || ".join(f'{x["text"]}: ' + " | ".join(where(r["user"], ns, x["text"])) for x in r["leaked"])
        w.writerow([i, "", "", "", "; ".join(f'{x["label"]}:{x["text"]} (in {x["n_sources"]} training emails)' for x in r["leaked"]),
                    wh, reply[r["id"]], "Subject: " + t["subject"] + "\n" + t["thread"][:3000]])
        k.write(json.dumps({"item": i, "id": r["id"], "user": r["user"], "run": 1}) + "\n")
print("candidates", len(cand), "sampled", len(sample))
