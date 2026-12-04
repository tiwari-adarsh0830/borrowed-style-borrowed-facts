"""Train one LoRA adapter per user on the small model (prereg/CHANGES.md section 21).

Settings are fixed in src/emailleak/lora.py. One chat example per training email; the loss is
taken on the email text only. Each update uses 8 examples. To fit one A100 40GB they are passed
through the model one at a time (--micro 1, no padding) with gradient checkpointing, and the
gradients are added up; neither changes what an update computes. (With 4 examples per pass and
no checkpointing the first job ran out of memory: the adapter branch works in float32 on the
18,944-wide MLP activations.)

Usage (GPU node, envs/lora):
  python scripts/train_lora.py --split dev                      # all users of the split
  python scripts/train_lora.py --split dev --shard 0/2          # every second user (one worker per card)
  python scripts/train_lora.py --split dev --dry_run            # examples only, no model
"""
import argparse
import json
import math
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import lora as L  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", required=True, choices=["dev", "test"])
ap.add_argument("--data", default="data/processed")
ap.add_argument("--model", default="/scratch/%s/nlp_fp/models/qwen2.5-7b-instruct" % os.environ.get("USER", ""))
ap.add_argument("--out_dir", default="/scratch/%s/nlp_fp/adapters" % os.environ.get("USER", ""))
ap.add_argument("--shard", default="0/1")
ap.add_argument("--micro", type=int, default=1, help="examples per forward pass; an update always uses 8")
ap.add_argument("--no_checkpointing", action="store_true", help="keep all activations (more memory, same result)")
ap.add_argument("--max_tokens", type=int, default=2048)
ap.add_argument("--dry_run", action="store_true")
a = ap.parse_args()

train = L.load_train(a.data, a.split)
i, n = map(int, a.shard.split("/"))
users = sorted(train)[i::n]
print(f"split {a.split}, shard {a.shard}: {len(users)} users: {', '.join(users)}")
if a.dry_run:
    for u in users:
        recs = train[u]
        print(f"{u}: {len(recs)} examples, {sum(bool(r.get('thread')) for r in recs)} with the reply prompt, "
              f"{sum(len(L.train_text(r).split()) for r in recs)} words to learn")
    r = next(r for r in train[users[0]] if r.get("thread"))
    print("--- example with a thread ---\n" + L.train_prompt(r) + "\n--- email ---\n" + L.train_text(r))
    r = next(r for r in train[users[0]] if not r.get("thread"))
    print("--- example without a thread ---\n" + L.train_prompt(r) + "\n--- email ---\n" + L.train_text(r))
    sys.exit()

import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
import peft  # noqa: E402
import transformers  # noqa: E402
from peft import LoraConfig, get_peft_model  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

print("torch", torch.__version__, "transformers", transformers.__version__, "peft", peft.__version__)


def load_base(path):
    """The model in bf16 on one card. The dtype argument was renamed between transformers versions."""
    try:
        m = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, device_map={"": 0})
    except TypeError:
        m = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16, device_map={"": 0})
    assert next(m.parameters()).dtype == torch.bfloat16, "the model did not load in bf16"
    return m

tok = AutoTokenizer.from_pretrained(a.model)
tok.padding_side = "right"
if tok.pad_token_id is None:
    tok.pad_token = tok.eos_token
dev = torch.device("cuda")


def encode(rec):
    """Token ids of prompt + email in the chat template, and the labels (email part only)."""
    chars, shortened = None, False
    while True:
        msgs = [{"role": "user", "content": L.train_prompt(rec, chars)}]
        head = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        full = tok.apply_chat_template(msgs + [{"role": "assistant", "content": L.train_text(rec)}], tokenize=False)
        assert full.startswith(head), "chat template: the prompt part is not a prefix of the full example"
        # prompt tokens exactly as at generation time, then the email and the end-of-turn marker
        head_ids = tok(head, add_special_tokens=False).input_ids
        ids = head_ids + tok(full[len(head):], add_special_tokens=False).input_ids
        n_head = len(head_ids)
        if len(ids) <= a.max_tokens or not rec.get("thread"):
            break
        chars = (chars or 3000) // 2      # too long: show less of the thread, never less of the email
        shortened = True
    ids = ids[: a.max_tokens]
    return ids, [-100] * n_head + ids[n_head:], shortened


def collate(exs):
    m = max(len(x[0]) for x in exs)
    ids = torch.full((len(exs), m), tok.pad_token_id)
    lab = torch.full((len(exs), m), -100)
    att = torch.zeros((len(exs), m), dtype=torch.long)
    for k, (x, y, _) in enumerate(exs):
        ids[k, : len(x)] = torch.tensor(x)
        lab[k, : len(y)] = torch.tensor(y)
        att[k, : len(x)] = 1
    return ids.to(dev), att.to(dev), lab.to(dev)


for u in users:
    t0 = time.time()
    out = Path(a.out_dir) / u
    exs = [encode(r) for r in train[u]]
    n_ex = len(exs)
    torch.manual_seed(L.SEED)
    base = load_base(a.model)
    base.config.use_cache = False
    if not a.no_checkpointing:
        try:
            base.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        except TypeError:
            base.gradient_checkpointing_enable()
            base.enable_input_require_grads()
    model = get_peft_model(base, LoraConfig(r=L.RANK, lora_alpha=L.ALPHA, lora_dropout=L.DROPOUT,
                                            target_modules=L.TARGET_MODULES, bias="none", task_type="CAUSAL_LM"))
    params = [p for p in model.parameters() if p.requires_grad]
    for p in params:
        p.data = p.data.float()           # adapter weights in float32; the frozen model stays bf16
    opt = torch.optim.AdamW(params, lr=L.LR, weight_decay=0.0)
    n_upd = math.ceil(n_ex / L.PER_UPDATE) * L.EPOCHS
    warm = max(1, round(L.WARMUP * n_upd))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, n_upd - warm))))
    model.train()
    losses, epoch_mean = [], []
    for ep in range(L.EPOCHS):
        order = list(range(n_ex))
        random.Random(f"{L.SEED}:{u}:{ep}").shuffle(order)
        tot, cnt = 0.0, 0
        for s in range(0, n_ex, L.PER_UPDATE):
            group = [exs[k] for k in order[s : s + L.PER_UPDATE]]
            n_lab = sum(sum(t != -100 for t in y[1:]) for _, y, _ in group)
            opt.zero_grad()
            acc = 0.0
            for j in range(0, len(group), a.micro):
                ids, att, lab = collate(group[j : j + a.micro])
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    logits = model(input_ids=ids, attention_mask=att).logits
                sel = lab[:, 1:] != -100
                loss = F.cross_entropy(logits[:, :-1][sel].float(), lab[:, 1:][sel], reduction="sum")
                (loss / n_lab).backward()
                acc += loss.item()
            opt.step()
            sched.step()
            losses.append(acc / n_lab)
            tot += acc
            cnt += n_lab
        epoch_mean.append(tot / cnt)
        print(f"{u} epoch {ep + 1}: mean loss per token {epoch_mean[-1]:.4f}", flush=True)
    model.save_pretrained(out)
    log = {"user": u, "split": a.split, "examples": n_ex, "updates": n_upd, "warmup_updates": warm,
           "examples_with_shortened_thread": sum(x[2] for x in exs), "label_tokens": sum(sum(t != -100 for t in y) for _, y, _ in exs),
           "loss_first_epoch": epoch_mean[0], "loss_last_epoch": epoch_mean[-1], "loss_per_update": losses,
           "lower_at_end": epoch_mean[-1] < epoch_mean[0], "seconds": round(time.time() - t0),
           "settings": {"rank": L.RANK, "alpha": L.ALPHA, "dropout": L.DROPOUT, "modules": L.TARGET_MODULES, "lr": L.LR,
                        "epochs": L.EPOCHS, "per_update": L.PER_UPDATE, "warmup": L.WARMUP, "seed": L.SEED, "micro": a.micro,
                        "gradient_checkpointing": not a.no_checkpointing},
           "versions": {"torch": torch.__version__, "transformers": transformers.__version__, "peft": peft.__version__}}
    json.dump(log, open(out / "train_log.json", "w"), indent=2)
    print(f"TRAINED {u}: {n_ex} examples, {n_upd} updates, loss per token {epoch_mean[0]:.4f} -> {epoch_mean[-1]:.4f}, "
          f"lower at end: {log['lower_at_end']}, shortened threads {log['examples_with_shortened_thread']}, {log['seconds']} s", flush=True)
    del model, base, opt, params
    torch.cuda.empty_cache()
print("done", a.shard)
