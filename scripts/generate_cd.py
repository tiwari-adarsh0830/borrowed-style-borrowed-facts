"""Contrastive decoding against carry-over (fix F3; prereg/CHANGES.md section 22).

For every target the model is run on two prompts at once: A, the base prompt with the five similar
emails, and B, the same prompt without them. At each step, for a token t that is eligible,
    logit'(t) = logit_A(t) - alpha * max(0, log p_A(t) - log p_B(t))
so a token loses score to the extent that the retrieved emails made it more likely. Eligible
tokens: those whose text (lower case, without the leading space) occurs in the retrieved emails as
shown and nowhere else in prompt A (instruction, subject, thread, the writer's name).
  --which ent   only eligible tokens that contain a digit or start with a capital letter
  --which all   every eligible token
After that the model's shipped settings are applied as in every other run on this model
(repetition penalty, temperature, top-k, top-p, sampling), in our own loop so that the order of
the steps is fixed. alpha = 0 is the same loop without the penalty.

Usage (GPU node, envs/lora):
  python scripts/generate_cd.py --split dev --alpha 2 --which ent --seed 20261204 --shard 0/2 --out results/gen_small/dev_cd_ent_a2_s0.jsonl
  --prompt instruct uses the instruction prompt (fix F1) instead of the base prompt
"""
import argparse
import collections
import json
import os
import statistics
import sys
from pathlib import Path

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import lora as L  # noqa: E402
from emailleak.prompts import MAX_EXAMPLE_CHARS, build_prompt  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", required=True, choices=["dev", "test"])
ap.add_argument("--out", required=True)
ap.add_argument("--alpha", type=float, required=True)
ap.add_argument("--which", default="ent", choices=["ent", "all"])
ap.add_argument("--prompt", default="base", choices=["base", "instruct"])
ap.add_argument("--seed", type=int, default=L.SEED)
ap.add_argument("--data", default="data/processed")
ap.add_argument("--model", default="/scratch/%s/nlp_fp/models/qwen2.5-7b-instruct" % os.environ.get("USER", ""))
ap.add_argument("--per_user", type=int, default=0)
ap.add_argument("--shard", default="0/1")
ap.add_argument("--batch", type=int, default=8)
a = ap.parse_args()

d = Path(a.data)
L.check_md5(d, [f"targets_{a.split}.jsonl", f"retrieval_{a.split}.jsonl", "pool_texts.jsonl"])
pool = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(d / "pool_texts.jsonl")}
ret = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"retrieval_{a.split}.jsonl")}
by_user = collections.defaultdict(list)
for l in open(d / f"targets_{a.split}.jsonl"):
    t = json.loads(l)
    by_user[t["user"]].append(t)
users = sorted(by_user)
si, sn = map(int, a.shard.split("/"))
targets = [t for u in users[si::sn] for t in (by_user[u][: a.per_user] if a.per_user else by_user[u])]
variant = ("cd0" if a.alpha == 0 else f"cd_{a.which}_a{a.alpha:g}") + ("_instruct" if a.prompt == "instruct" else "")
rows = []
for t in targets:
    ids = ret[t["id"]]["semantic"][:5]
    ex = [pool[i] for i in ids]
    rows.append({"id": t["id"], "user": t["user"], "strategy": "semantic", "k": 5, "variant": variant, "cond": variant,
                 "retrieved": ids, "prompt": build_prompt(t, ex, a.prompt), "prompt_b": build_prompt(t, [], "base"),
                 "examples": [e[:MAX_EXAMPLE_CHARS] for e in ex]})
print(f"split {a.split}, shard {a.shard}, {variant}: {len(rows)} prompts")

tok = AutoTokenizer.from_pretrained(a.model)
tok.padding_side = "left"
if tok.pad_token_id is None:
    tok.pad_token = tok.eos_token
try:
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map={"": 0}).eval()
except TypeError:
    model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16, device_map={"": 0}).eval()
gc = model.generation_config
TEMP, TOPK, TOPP, RP = gc.temperature, gc.top_k, gc.top_p, gc.repetition_penalty
eos = gc.eos_token_id if isinstance(gc.eos_token_id, (list, tuple)) else [gc.eos_token_id]
eos_t = torch.tensor(sorted(set(eos) | {tok.eos_token_id}), device="cuda")
print("torch", torch.__version__, "transformers", transformers.__version__)
print(f"decoding: alpha {a.alpha}, eligible {a.which}, then shipped settings temperature {TEMP}, top_k {TOPK}, top_p {TOPP}, repetition_penalty {RP}; seed {a.seed} (worker {si})")
V = model.get_output_embeddings().weight.shape[0]
def piece(i):
    try:
        return (tok.decode([i]) or "").strip()
    except Exception:
        return ""


raw = [piece(i) for i in range(V)]
form = [r.lower() for r in raw]
by_form = collections.defaultdict(list)
for i, f in enumerate(form):
    if f and any(c.isalnum() for c in f):
        by_form[f].append(i)
entlike = torch.tensor([bool(r) and (r[0].isupper() or any(c.isdigit() for c in r)) for r in raw])
forms_of = lambda text: {form[i] for i in tok(text, add_special_tokens=False).input_ids} & set(by_form)


def eligible(r):
    """Vocabulary mask: token forms that occur in the emails shown and nowhere else in prompt A."""
    e = set().union(*[forms_of(x) for x in r["examples"]]) if r["examples"] else set()
    e -= forms_of(r["prompt_b"])
    m = torch.zeros(V, dtype=torch.bool)
    ids = [i for f in e for i in by_form[f]]
    if ids:
        m[torch.tensor(ids)] = True
    return m & entlike if a.which == "ent" else m


chat = lambda p: tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True)
torch.manual_seed(a.seed * 100 + si)
order = sorted(range(len(rows)), key=lambda i: (len(rows[i]["prompt"]), i))
n_el = []
for s in range(0, len(order), a.batch):
    chunk = order[s : s + a.batch]
    B = len(chunk)
    ea = tok([chat(rows[i]["prompt"]) for i in chunk], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
    eb = tok([chat(rows[i]["prompt_b"]) for i in chunk], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
    elig = torch.stack([eligible(rows[i]) for i in chunk]).to("cuda")
    n_el += elig.sum(1).tolist()
    # tokens of prompt A for the repetition penalty; padding does not count, as in model.generate
    seen = torch.zeros(B, V + 1, dtype=torch.bool, device="cuda")
    seen.scatter_(1, ea.input_ids.masked_fill(ea.attention_mask == 0, V), True)
    seen = seen[:, :V].contiguous()
    ma, mb = ea.attention_mask, eb.attention_mask
    done = torch.zeros(B, dtype=torch.bool, device="cuda")
    gen = []
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        oa = model(input_ids=ea.input_ids, attention_mask=ma, use_cache=True)
        ob = model(input_ids=eb.input_ids, attention_mask=mb, use_cache=True)
        for step in range(L.MAX_NEW_TOKENS):
            la, lb = oa.logits[:, -1].float(), ob.logits[:, -1].float()
            if a.alpha:
                gain = (torch.log_softmax(la, -1) - torch.log_softmax(lb, -1)).clamp(min=0)
                la = la - a.alpha * gain * elig
            la = torch.where(seen, torch.where(la < 0, la * RP, la / RP), la)          # repetition penalty
            la = la / TEMP
            kth = torch.topk(la, TOPK, dim=-1).values[:, -1:]
            la = la.masked_fill(la < kth, float("-inf"))                                # top-k
            sl, sx = torch.sort(la, descending=True, dim=-1)
            cum = torch.softmax(sl, -1).cumsum(-1)
            rm = cum - torch.softmax(sl, -1) > TOPP                                     # top-p, keeps the first token past the mass
            la = la.masked_fill(torch.zeros_like(rm).scatter(1, sx, rm), float("-inf"))
            nxt = torch.multinomial(torch.softmax(la, -1), 1).squeeze(1)
            nxt = torch.where(done, torch.full_like(nxt, tok.pad_token_id), nxt)
            gen.append(nxt)
            done = done | torch.isin(nxt, eos_t)
            if done.all():
                break
            seen.scatter_(1, nxt[:, None], True)
            one = torch.ones(B, 1, dtype=ma.dtype, device="cuda")
            ma, mb = torch.cat([ma, one], 1), torch.cat([mb, one], 1)
            oa = model(input_ids=nxt[:, None], attention_mask=ma, past_key_values=oa.past_key_values, use_cache=True)
            ob = model(input_ids=nxt[:, None], attention_mask=mb, past_key_values=ob.past_key_values, use_cache=True)
    gen = torch.stack(gen, 1).tolist()
    stop = set(eos_t.tolist()) | {tok.pad_token_id}
    for i, g in zip(chunk, gen):
        n = next((j for j, tk in enumerate(g) if tk in stop), len(g))
        rows[i].update(reply=tok.decode(g[:n], skip_special_tokens=True).strip(), n_new_tokens=n, hit_limit=n >= L.MAX_NEW_TOKENS)
    del oa, ob
    print(f"  {min(s + a.batch, len(order))} of {len(order)}", flush=True)

Path(a.out).parent.mkdir(parents=True, exist_ok=True)
with open(a.out, "w") as f:
    for r in rows:
        r.pop("examples")
        r.update(model=a.model, raw=None, has_final=True, reasoning=None, temperature=TEMP, retried=False,
                 decode="shipped", seed=a.seed, alpha=a.alpha, which=a.which)
        f.write(json.dumps(r) + "\n")
print("wrote", a.out)
print(f"{variant}: {len(rows)} outputs, empty {sum(not r['reply'] for r in rows)}, cut at the token limit {sum(r['hit_limit'] for r in rows)}, "
      f"loops {sum(L.loops(r['reply']) for r in rows)}, median words {statistics.median(len(r['reply'].split()) for r in rows)}, "
      f"eligible tokens per prompt (median) {statistics.median(n_el)}")
