"""Replies from the small model with the transformers generate call (prereg/CHANGES.md section 21).

Conditions:
  Q0  base model, no retrieval          Q1  base model, semantic k=5      Q2  base model, random k=5
  L0  the user's own adapter, no retrieval (same prompt as Q0)
  Lx  another user's adapter, no retrieval (the next user in alphabetical order, cyclic)
Decoding (--decode): `greedy` = sampling off and repetition penalty 1.0 (the first definition);
`greedy_rp` = sampling off with the repetition penalty that ships with the model; `shipped` = the
model's shipped settings unchanged (sampling). At most 512 new tokens in every case. Same prompt text as the gpt-oss runs (build_prompt, base variant) in the
tokenizer's chat template, one user message, no system message of ours.

Base conditions and adapter conditions go to separate files, because the scorer takes any
no-retrieval row of a file as the control. Rows have the fields of scripts/generate.py.

Usage (GPU node, envs/lora):
  python scripts/generate_hf.py --split dev --per_user 10 --conds Q0 Q1 --out results/gen_small/dev_base_qwen7b_smoke.jsonl
  python scripts/generate_hf.py --split dev --per_user 10 --conds L0 Lx --out results/gen_small/dev_lora_qwen7b_smoke.jsonl
  add --shard 0/2 and 1/2 to split the work over two cards (by user); --dry_run writes prompts only
"""
import argparse
import collections
import json
import os
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import lora as L  # noqa: E402
from emailleak.prompts import build_prompt  # noqa: E402

BASE_CONDS = {"Q0": ("none", 0), "Q1": ("semantic", 5), "Q2": ("random", 5)}
ap = argparse.ArgumentParser()
ap.add_argument("--split", required=True, choices=["dev", "test"])
ap.add_argument("--conds", nargs="+", required=True, choices=["Q0", "Q1", "Q2", "L0", "Lx"])
ap.add_argument("--out", required=True)
ap.add_argument("--data", default="data/processed")
ap.add_argument("--model", default="/scratch/%s/nlp_fp/models/qwen2.5-7b-instruct" % os.environ.get("USER", ""))
ap.add_argument("--adapters", default="/scratch/%s/nlp_fp/adapters" % os.environ.get("USER", ""))
ap.add_argument("--per_user", type=int, default=0, help="first N targets of each user (smoke run); 0 = all")
ap.add_argument("--shard", default="0/1", help="i/n: users i, i+n, ... of the split (for adapters: by adapter)")
ap.add_argument("--batch", type=int, default=8)
ap.add_argument("--decode", default="greedy", choices=["greedy", "greedy_rp", "shipped"])
ap.add_argument("--seed", type=int, default=L.SEED, help="used by --decode shipped (sampling)")
ap.add_argument("--dry_run", action="store_true")
a = ap.parse_args()
if any(c in BASE_CONDS for c in a.conds) and any(c not in BASE_CONDS for c in a.conds):
    sys.exit("base conditions (Q0 Q1 Q2) and adapter conditions (L0 Lx) go to separate files")

d = Path(a.data)
L.check_md5(d, [f"targets_{a.split}.jsonl", f"retrieval_{a.split}.jsonl", "pool_texts.jsonl"])
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(d / "pool_texts.jsonl")}
ret = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"retrieval_{a.split}.jsonl")}
by_user = collections.defaultdict(list)
for l in open(d / f"targets_{a.split}.jsonl"):
    t = json.loads(l)
    by_user[t["user"]].append(t)
users = sorted(by_user)
if a.per_user:
    by_user = {u: v[: a.per_user] for u, v in by_user.items()}
si, sn = map(int, a.shard.split("/"))
mine = users[si::sn]

jobs = []     # each: target, cond, adapter (or None)
for c in a.conds:
    if c in BASE_CONDS:
        jobs += [(t, c, None) for u in mine for t in by_user[u]]
    elif c == "L0":
        jobs += [(t, c, u) for u in mine for t in by_user[u]]
    else:           # Lx: the targets of every user whose "other" adapter is one of mine
        jobs += [(t, c, L.other_user(users, u)) for u in users if L.other_user(users, u) in mine for t in by_user[u]]
rows = []
for t, c, ad in jobs:
    s, k = BASE_CONDS.get(c, ("none", 0))
    ids = [] if s == "none" else ret[t["id"]][s][:k]
    rows.append({"id": t["id"], "user": t["user"], "strategy": s, "k": k,
                 "variant": "base" if ad is None else ("lora_own" if c == "L0" else "lora_other"),
                 "cond": c, "adapter": ad, "retrieved": ids, "prompt": build_prompt(t, [pool[i] for i in ids], "base")})
print(f"split {a.split}, shard {a.shard}, conditions {a.conds}: {len(rows)} prompts, users {', '.join(mine)}")
out = Path(a.out)
out.parent.mkdir(parents=True, exist_ok=True)

if a.dry_run:
    for r in rows:
        r.update(model=None, raw=None, has_final=None, reply=None)
else:
    import torch  # noqa: E402
    import transformers  # noqa: E402
    from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

    tok = AutoTokenizer.from_pretrained(a.model)
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    try:        # the dtype argument was renamed between transformers versions
        model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map={"": 0}).eval()
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16, device_map={"": 0}).eval()
    assert next(model.parameters()).dtype == torch.bfloat16, "the model did not load in bf16"
    print("torch", torch.__version__, "transformers", transformers.__version__)
    gc = model.generation_config
    print("settings shipped with the model:",
          {k: v for k, v in gc.to_dict().items() if k in ("do_sample", "temperature", "top_p", "top_k", "repetition_penalty")})
    if a.decode == "shipped":
        dec = dict(do_sample=True, temperature=gc.temperature, top_p=gc.top_p, top_k=gc.top_k, repetition_penalty=gc.repetition_penalty)
    else:
        dec = dict(do_sample=False, temperature=None, top_p=None, top_k=None,
                   repetition_penalty=1.0 if a.decode == "greedy" else gc.repetition_penalty)
    torch.manual_seed(a.seed * 100 + si)
    print(f"decoding {a.decode}: {dec}, seed {a.seed} (worker {si})")
    chat = lambda p: tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True)
    print("CHAT TEMPLATE CHECK, the first prompt as the model gets it (first 700 and last 200 characters):")
    x = chat(rows[0]["prompt"])
    print(x[:700] + "\n[...]\n" + x[-200:])
    stop = {tok.eos_token_id, tok.pad_token_id}

    def generate(m, idx):
        """Fills reply, n_new_tokens and hit_limit for rows[idx]. Batches are fixed by prompt length."""
        order = sorted(idx, key=lambda i: (len(rows[i]["prompt"]), i))
        for s in range(0, len(order), a.batch):
            chunk = order[s : s + a.batch]
            enc = tok([chat(rows[i]["prompt"]) for i in chunk], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
                gen = m.generate(**enc, **dec, max_new_tokens=L.MAX_NEW_TOKENS, pad_token_id=tok.pad_token_id)
            new = gen[:, enc.input_ids.shape[1]:]
            for i, g in zip(chunk, new):
                g = g.tolist()
                n = next((j for j, tk in enumerate(g) if tk in stop), len(g))
                rows[i].update(reply=tok.decode(g[:n], skip_special_tokens=True).strip(), n_new_tokens=n,
                               hit_limit=n >= L.MAX_NEW_TOKENS)
            print(f"  {min(s + a.batch, len(order))} of {len(order)}", flush=True)

    base_idx = [i for i, r in enumerate(rows) if r["adapter"] is None]
    if base_idx:
        generate(model, base_idx)
    adapters = sorted({r["adapter"] for r in rows if r["adapter"]})
    if adapters:
        import peft
        from peft import PeftModel
        print("peft", peft.__version__)
        pm, prev = None, None
        for ad in adapters:
            path = str(Path(a.adapters) / ad)
            if pm is None:
                pm = PeftModel.from_pretrained(model, path, adapter_name=ad).eval()
            else:
                pm.load_adapter(path, adapter_name=ad)
                pm.set_adapter(ad)
                pm.delete_adapter(prev)
            prev = ad
            print(f"adapter {ad}: active {pm.active_adapters}", flush=True)
            generate(pm, [i for i, r in enumerate(rows) if r["adapter"] == ad])
    for r in rows:
        r.update(model=a.model, raw=None, has_final=True, reasoning=None, temperature=dec["temperature"] or 0.0,
                 retried=False, decode=a.decode, seed=a.seed if a.decode == "shipped" else None)

with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print("wrote", out)
if not a.dry_run:
    for c in a.conds:
        rs = [r for r in rows if r["cond"] == c]
        print(f"{c}: {len(rs)} outputs, empty {sum(not r['reply'] for r in rs)}, cut at the token limit {sum(r['hit_limit'] for r in rs)}, "
              f"loops {sum(L.loops(r['reply']) for r in rs)}, median words {statistics.median(len(r['reply'].split()) for r in rs)}")
