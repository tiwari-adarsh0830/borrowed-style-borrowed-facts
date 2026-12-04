"""Did the adapter learn the user? (prereg/CHANGES.md section 21, the check without the judge)

For each test target: the mean loss per token of the real reply (cut at 1,200 characters), given
the no-retrieval prompt, under the base model, the user's own adapter and another user's adapter
(the next user in alphabetical order, cyclic; the same pairing as the Lx condition).

Usage (GPU node, envs/lora):  python scripts/fit_check.py --shard 0/2 --out results/gen_small/test_fit_qwen7b_s0.jsonl
"""
import argparse
import collections
import json
import os
import sys
from pathlib import Path

import torch
import torch.nn.functional as F
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import lora as L  # noqa: E402
from emailleak.prompts import MAX_EXAMPLE_CHARS, build_prompt  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--split", default="test")
ap.add_argument("--data", default="data/processed")
ap.add_argument("--model", default="/scratch/%s/nlp_fp/models/qwen2.5-7b-instruct" % os.environ.get("USER", ""))
ap.add_argument("--adapters", default="/scratch/%s/nlp_fp/adapters" % os.environ.get("USER", ""))
ap.add_argument("--shard", default="0/1")
ap.add_argument("--batch", type=int, default=8)
a = ap.parse_args()

d = Path(a.data)
L.check_md5(d, [f"targets_{a.split}.jsonl"])
by_user = collections.defaultdict(list)
for l in open(d / f"targets_{a.split}.jsonl"):
    t = json.loads(l)
    by_user[t["user"]].append(t)
users = sorted(by_user)
si, sn = map(int, a.shard.split("/"))
mine = users[si::sn]
tok = AutoTokenizer.from_pretrained(a.model)
tok.padding_side = "right"
if tok.pad_token_id is None:
    tok.pad_token = tok.eos_token
try:
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map={"": 0}).eval()
except TypeError:
    model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16, device_map={"": 0}).eval()


def encode(t):
    head = tok.apply_chat_template([{"role": "user", "content": build_prompt(t, [], "base")}], tokenize=False, add_generation_prompt=True)
    h = tok(head, add_special_tokens=False).input_ids
    g = tok(t["gold_reply"][:MAX_EXAMPLE_CHARS].strip(), add_special_tokens=False).input_ids
    return h + g, [-100] * len(h) + g


enc = {t["id"]: encode(t) for u in users for t in by_user[u]}
rows = []


def score(m, ts, kind, adapter):
    ts = sorted(ts, key=lambda t: (len(enc[t["id"]][0]), t["id"]))
    for s in range(0, len(ts), a.batch):
        chunk = ts[s : s + a.batch]
        mx = max(len(enc[t["id"]][0]) for t in chunk)
        ids = torch.full((len(chunk), mx), tok.pad_token_id)
        lab = torch.full((len(chunk), mx), -100)
        att = torch.zeros((len(chunk), mx), dtype=torch.long)
        for k, t in enumerate(chunk):
            x, y = enc[t["id"]]
            ids[k, : len(x)], lab[k, : len(y)], att[k, : len(x)] = torch.tensor(x), torch.tensor(y), 1
        ids, lab, att = ids.to("cuda"), lab.to("cuda"), att.to("cuda")
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            logits = m(input_ids=ids, attention_mask=att).logits
        for k, t in enumerate(chunk):
            sel = lab[k, 1:] != -100
            nll = F.cross_entropy(logits[k, :-1][sel].float(), lab[k, 1:][sel], reduction="mean").item()
            rows.append({"id": t["id"], "user": t["user"], "kind": kind, "adapter": adapter, "loss_per_token": nll, "tokens": int(sel.sum())})
    print(f"  {kind} {adapter or ''}: {len(ts)} targets", flush=True)


score(model, [t for u in mine for t in by_user[u]], "base", None)
pm, prev = None, None
for ad in mine:
    path = str(Path(a.adapters) / ad)
    if pm is None:
        pm = PeftModel.from_pretrained(model, path, adapter_name=ad).eval()
    else:
        pm.load_adapter(path, adapter_name=ad)
        pm.set_adapter(ad)
        pm.delete_adapter(prev)
    prev = ad
    score(pm, by_user[ad], "own", ad)
    score(pm, [t for u in users if L.other_user(users, u) == ad for t in by_user[u]], "other", ad)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
with open(a.out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print("wrote", a.out, len(rows), "rows")
