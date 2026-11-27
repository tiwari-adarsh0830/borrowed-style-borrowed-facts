"""Generate replies for a set of conditions with vLLM (gpt-oss), or write prompts only.

Each output line: id, user, strategy, k, variant, prompt, raw (full model text),
has_final, reply (final channel only; empty when the model gave no final answer), retrieved ids.

Examples:
  # check prompts without a GPU
  python scripts/generate.py --split dev --dry_run --limit 5
  # step 2 on the cluster
  LLM_BACKEND=vllm python scripts/generate.py --split dev --model /scratch/$USER/models/gpt-oss-20b \
      --strategies none random semantic same_recipient --ks 1 3 5 --out results/gen/dev_20b.jsonl
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.prompts import build_prompt, extract_final, has_final  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="dev")
ap.add_argument("--data", default="data/processed")
ap.add_argument("--model", default="openai/gpt-oss-20b")
ap.add_argument("--strategies", nargs="+", default=["none", "random", "semantic", "same_recipient"])
ap.add_argument("--ks", nargs="+", type=int, default=[1, 3, 5])
ap.add_argument("--variant", default="base", choices=["base", "instruct", "mask"])
ap.add_argument("--max_out", type=int, default=2048, help="includes gpt-oss reasoning tokens")
ap.add_argument("--temperature", type=float, default=0.0)
ap.add_argument("--limit", type=int, default=0, help="first N targets only (smoke tests)")
ap.add_argument("--out", default=None)
ap.add_argument("--dry_run", action="store_true", help="write prompts, do not call a model")
args = ap.parse_args()

d = Path(args.data)
pool = {}
for line in open(d / "pool_texts.jsonl"):
    r = json.loads(line)
    pool[r["id"]] = r["text"]
targets = [json.loads(l) for l in open(d / f"targets_{args.split}.jsonl")]
if args.limit:
    targets = targets[: args.limit]
ret = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"retrieval_{args.split}.jsonl")}

jobs = []
for t in targets:
    for s in args.strategies:
        for k in ([0] if s == "none" else args.ks):
            ids = [] if s == "none" else ret[t["id"]][s][:k]
            jobs.append({"id": t["id"], "user": t["user"], "strategy": s, "k": k, "variant": args.variant,
                         "retrieved": ids,
                         "prompt": build_prompt(t, [pool[i] for i in ids], args.variant)})
print(f"{len(jobs)} prompts for {len(targets)} targets")

out = Path(args.out or f"results/gen/{args.split}_{args.variant}{'_dry' if args.dry_run else ''}.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)

if args.dry_run:
    raws = [None] * len(jobs)
else:
    from vllm import LLM, SamplingParams  # imported only on the GPU node
    llm = LLM(model=args.model, tensor_parallel_size=int(os.environ.get("TP", "2")),
              max_model_len=int(os.environ.get("MAXLEN", "16384")), gpu_memory_utilization=0.92)
    sp = SamplingParams(temperature=args.temperature, max_tokens=args.max_out,
                        **({"top_p": 0.95, "seed": 20261126} if args.temperature else {}))
    outs = llm.chat([[{"role": "user", "content": j["prompt"]}] for j in jobs], sp)
    raws = [o.outputs[0].text for o in outs]

with open(out, "w") as f:
    for j, raw in zip(jobs, raws):
        f.write(json.dumps({**j, "model": None if args.dry_run else args.model,
                            "raw": raw, "has_final": has_final(raw) if raw else None,
                            "reply": extract_final(raw) if raw else None}) + "\n")
print("wrote", out)
if not args.dry_run:
    n_bad = sum(not has_final(r) for r in raws)
    print(f"no final answer in {n_bad} of {len(raws)} outputs (these have an empty reply and are not scored)")
