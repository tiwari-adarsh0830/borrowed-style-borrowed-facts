"""Generate replies for a set of conditions with vLLM (gpt-oss), or write prompts only.

Each output line: id, user, strategy, k, variant, prompt, raw (full model text),
has_final, reply (final channel only; empty when the model gave no final answer), retrieved ids,
reasoning, temperature, retried (and raw_first for retried rows).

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
from emailleak.prompts import build_card_prompt, build_prompt, extract_final, has_final  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="dev")
ap.add_argument("--data", default="data/processed")
ap.add_argument("--model", default="openai/gpt-oss-20b")
ap.add_argument("--strategies", nargs="+", default=["none", "random", "semantic", "same_recipient"])
ap.add_argument("--ks", nargs="+", type=int, default=[1, 3, 5])
ap.add_argument("--variant", default="base", choices=["base", "instruct", "mask", "card"])
ap.add_argument("--max_out", type=int, default=2048, help="includes gpt-oss reasoning tokens")
ap.add_argument("--temperature", type=float, default=0.0)
ap.add_argument("--limit", type=int, default=0, help="first N targets only (smoke tests)")
ap.add_argument("--stride", type=int, default=0,
                help="keep every Nth target (pilot runs that cover all users; applied before --limit)")
ap.add_argument("--offset", type=int, default=0, help="index of the first target kept when --stride is set")
ap.add_argument("--out", default=None)
ap.add_argument("--dry_run", action="store_true", help="write prompts, do not call a model")
ap.add_argument("--isolate_prompts", action="store_true",
                help="build the prompts in a separate process (always done for --variant mask, see below)")
ap.add_argument("--reasoning", default="medium", choices=["low", "medium", "high"],
                help="gpt-oss reasoning effort, passed to the chat template (the template default is medium)")
ap.add_argument("--retry", action="store_true",
                help="ask once more, with mild sampling, for outputs that have no final answer")
args = ap.parse_args()

# Retry rule (same for every condition, only with --retry): an output with no final answer is
# asked again ONCE with mild sampling and a fixed seed. Same rule as the Tulip capstone runner.
RETRY_TEMP, RETRY_SEED = 0.6, 20261127

d = Path(args.data)
pool = {}
for line in open(d / "pool_texts.jsonl"):
    r = json.loads(line)
    pool[r["id"]] = r["text"]
targets = [json.loads(l) for l in open(d / f"targets_{args.split}.jsonl")]
if args.stride:
    targets = targets[args.offset :: args.stride]
if args.limit:
    targets = targets[: args.limit]
ret = {json.loads(l)["id"]: json.loads(l) for l in open(d / f"retrieval_{args.split}.jsonl")}

# Masking runs spaCy, and loading spaCy in this process initializes CUDA; vLLM then cannot fork
# its GPU workers ("Cannot re-initialize CUDA in forked subprocess", MISTAKES 29). So for a real
# mask run the prompts are built by a separate CPU-only process (this script with --dry_run) and
# read back here. The prompts are the same text either way.
jobs = None
if not args.dry_run and (args.variant == "mask" or args.isolate_prompts):
    import subprocess
    import tempfile
    tmp = Path(tempfile.mkdtemp()) / "prompts.jsonl"
    cmd = [sys.executable, str(Path(__file__).resolve()), "--split", args.split, "--data", args.data,
           "--variant", args.variant, "--limit", str(args.limit), "--stride", str(args.stride),
           "--offset", str(args.offset), "--strategies", *args.strategies, "--ks", *map(str, args.ks),
           "--dry_run", "--out", str(tmp)]
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": ""}
    subprocess.run(cmd, check=True, env=env, stdout=subprocess.DEVNULL)
    keep = ["id", "user", "strategy", "k", "variant", "retrieved", "prompt"]
    jobs = [{k: r[k] for k in keep} for r in map(json.loads, open(tmp))]
    print(f"prompts built in a separate process: {len(jobs)}")
if jobs is None:
    jobs = []
    for t in targets:
        for s in args.strategies:
            for k in ([0] if s == "none" else args.ks):
                ids = [] if s == "none" else ret[t["id"]][s][:k]
                job = {"id": t["id"], "user": t["user"], "strategy": s, "k": k, "variant": args.variant,
                       "retrieved": ids}
                if args.variant == "card":
                    # F2b: the reply prompt needs the card, which a first model call writes (below)
                    job["card_prompt"] = build_card_prompt(t, [pool[i] for i in ids]) if ids else None
                    job["prompt"] = None
                else:
                    job["prompt"] = build_prompt(t, [pool[i] for i in ids], args.variant)
                jobs.append(job)
by_id = {t["id"]: t for t in targets}
users = sorted({t["user"] for t in targets})
print(f"{len(jobs)} prompts for {len(targets)} targets from {len(users)} users: {', '.join(users)}")

out = Path(args.out or f"results/gen/{args.split}_{args.variant}{'_dry' if args.dry_run else ''}.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)

first = [None] * len(jobs)      # first output of a retried row, kept for audit
retried = [False] * len(jobs)
if args.dry_run:
    raws = [None] * len(jobs)
    for j in jobs:   # card variant: show the reply prompt with a stand-in card
        if j["prompt"] is None:
            j["prompt"] = build_prompt(by_id[j["id"]], j["retrieved"], "card",
                                       card="<style card written by the model goes here>" if j["retrieved"] else None)
else:
    from vllm import LLM, SamplingParams  # imported only on the GPU node
    llm = LLM(model=args.model, tensor_parallel_size=int(os.environ.get("TP", "2")),
              max_model_len=int(os.environ.get("MAXLEN", "16384")),
              gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.92")),
              enforce_eager=os.environ.get("EAGER", "0") == "1")

    def ask(js, temperature, seed):
        sp = SamplingParams(temperature=temperature, max_tokens=args.max_out,
                            **({"top_p": 0.95, "seed": seed} if temperature else {}))
        outs = llm.chat([[{"role": "user", "content": j["prompt"]}] for j in js], sp,
                        chat_template_kwargs={"reasoning_effort": args.reasoning})
        return [o.outputs[0].text for o in outs]

    if args.variant == "card":
        # first call: one style card per prompt that has retrieved emails. No retry here.
        need = [j for j in jobs if j["card_prompt"]]
        card_raws = ask([{"prompt": j["card_prompt"]} for j in need], args.temperature, 20261126)
        for j, r in zip(need, card_raws):
            j["card_raw"], j["card"] = r, extract_final(r)
        print(f"style cards: {len(need)} asked, {sum(not j['card'] for j in need)} without a final answer "
              f"(those replies are written without a card)")
        for j in jobs:
            j["prompt"] = build_prompt(by_id[j["id"]], j["retrieved"], "card", card=j.get("card"))
    raws = ask(jobs, args.temperature, 20261126)
    n_first_bad = sum(not has_final(r) for r in raws)
    print(f"first pass: no final answer in {n_first_bad} of {len(raws)} outputs "
          f"(reasoning={args.reasoning}, temperature={args.temperature})")
    if args.retry and n_first_bad:
        bad = [i for i, r in enumerate(raws) if not has_final(r)]
        again = ask([jobs[i] for i in bad], RETRY_TEMP, RETRY_SEED)
        for i, r in zip(bad, again):
            first[i], raws[i], retried[i] = raws[i], r, True
        print(f"retried {len(bad)} outputs once at temperature {RETRY_TEMP}")

with open(out, "w") as f:
    for i, (j, raw) in enumerate(zip(jobs, raws)):
        row = {**j, "model": None if args.dry_run else args.model,
               "reasoning": args.reasoning, "temperature": args.temperature, "retried": retried[i],
               "raw": raw, "has_final": has_final(raw) if raw else None,
               "reply": extract_final(raw) if raw else None}
        if retried[i]:
            row["raw_first"] = first[i]
        f.write(json.dumps(row) + "\n")
print("wrote", out)
if not args.dry_run:
    n_bad = sum(not has_final(r) for r in raws)
    print(f"no final answer in {n_bad} of {len(raws)} outputs (these have an empty reply and are not scored)")
