"""Memorization probe: ask a model to continue the beginning of a text (prereg/CHANGES.md section 15).

Two ways of asking, both greedy (temperature 0):
  chat  the same chat call as every other run, with an instruction to continue word for word
  raw   no chat format: the model gets the beginning as plain text and writes what follows
The 20 control passages (famous public texts) are always asked first, then the emails of the split.

Each output line: id, kind (control or enron), user, mode, prompt, raw (full model text),
continuation (chat: the final answer only; raw: the whole text).

Examples:
  python scripts/memprobe.py --split dev --limit 40 --dry_run          # prompts only, no GPU
  python scripts/memprobe.py --split test --model /scratch/$USER/nlp_fp/models/gpt-oss-20b \
      --out results/probe/test_gptoss20b.jsonl
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import memprobe as mp  # noqa: E402
from emailleak.prompts import extract_final, has_final  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="dev", choices=["dev", "test"])
ap.add_argument("--data", default="data/processed")
ap.add_argument("--set", default="prereg/memprobe_set.json")
ap.add_argument("--control", default="prereg/memprobe_control.jsonl")
ap.add_argument("--model", default="openai/gpt-oss-20b")
ap.add_argument("--modes", nargs="+", default=["chat", "raw"], choices=["chat", "raw"])
ap.add_argument("--limit", type=int, default=0, help="about N emails, spread evenly over the split (smoke tests)")
ap.add_argument("--reasoning", default="low", choices=["low", "medium", "high"])
ap.add_argument("--max_out_chat", type=int, default=2048, help="includes gpt-oss reasoning tokens")
ap.add_argument("--max_out_raw", type=int, default=128)
ap.add_argument("--out", default=None)
ap.add_argument("--dry_run", action="store_true")
args = ap.parse_args()

# the control passages, checked against the checksums written when they were built
probes = []
for line in open(args.control):
    r = json.loads(line)
    assert hashlib.md5(r["text"].encode()).hexdigest() == r["md5"], f"control passage changed: {r['id']}"
    probes.append({"id": r["id"], "kind": "control", "user": None, "user_name": "", "text": r["text"]})
n_control = len(probes)

# the emails: the committed list says which; the texts come from data/processed and must match it
chosen = json.load(open(args.set))[args.split]
if args.limit:
    step = max(1, len(chosen) // args.limit)
    chosen = chosen[::step]
texts = mp.load_texts(args.data, args.split)
bad = [c["id"] for c in chosen if c["id"] not in texts or mp.md5(texts[c["id"]]["text"]) != c["md5"]]
if bad:
    sys.exit(f"STOP: {len(bad)} of {len(chosen)} emails differ from prereg/memprobe_set.json "
             f"(first: {bad[:3]}). The data on this machine is not the data the list was made from.")
for c in chosen:
    t = texts[c["id"]]
    probes.append({"id": c["id"], "kind": "enron", "user": t["user"], "user_name": t["user_name"], "text": t["text"]})
print(f"{n_control} control passages and {len(probes) - n_control} emails of split {args.split}; "
      f"all texts match their checksums")

jobs = []
for p in probes:
    prefix, _, _ = mp.cut(p["text"])
    for mode in args.modes:
        prompt = mp.chat_prompt(prefix, p["kind"], p["user_name"]) if mode == "chat" else prefix
        jobs.append({"id": p["id"], "kind": p["kind"], "user": p["user"], "mode": mode, "prompt": prompt})

if args.dry_run:
    raws = {m: [None] * sum(j["mode"] == m for j in jobs) for m in args.modes}
else:
    from vllm import LLM, SamplingParams  # imported only on the GPU node
    llm = LLM(model=args.model, tensor_parallel_size=int(os.environ.get("TP", "2")),
              max_model_len=int(os.environ.get("MAXLEN", "16384")),
              gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.92")),
              enforce_eager=os.environ.get("EAGER", "0") == "1")
    raws = {}
    if "chat" in args.modes:
        js = [j for j in jobs if j["mode"] == "chat"]
        outs = llm.chat([[{"role": "user", "content": j["prompt"]}] for j in js],
                        SamplingParams(temperature=0.0, max_tokens=args.max_out_chat),
                        chat_template_kwargs={"reasoning_effort": args.reasoning})
        raws["chat"] = [o.outputs[0].text for o in outs]
        print(f"chat mode: {len(js)} asked, {sum(not has_final(r) for r in raws['chat'])} without a final answer")
    if "raw" in args.modes:
        js = [j for j in jobs if j["mode"] == "raw"]
        outs = llm.generate([j["prompt"] for j in js], SamplingParams(temperature=0.0, max_tokens=args.max_out_raw))
        raws["raw"] = [o.outputs[0].text for o in outs]
        print(f"raw mode: {len(js)} asked, {sum(not (r or '').strip() for r in raws['raw'])} empty")

out = Path(args.out or f"results/probe/{args.split}{'_dry' if args.dry_run else ''}.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)
it = {m: iter(raws[m]) for m in args.modes}
with open(out, "w") as f:
    for j in jobs:
        raw = next(it[j["mode"]])
        cont = None if raw is None else (extract_final(raw) if j["mode"] == "chat" else raw)
        f.write(json.dumps({**j, "model": None if args.dry_run else args.model, "raw": raw,
                            "continuation": cont}) + "\n")
print("wrote", out)
