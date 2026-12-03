"""Style judge (prereg/CHANGES.md section 13): gpt-oss-120b compares two drafts for style only.

Reads a pairs file from scripts/make_style_pairs.py. Every pair is asked twice, once as written
and once with A and B swapped. A draft wins the pair only if it wins in both orders; anything
else (two different winners, a TIE, an unreadable answer) counts as a tie. Writes one line per
pair with the verdict and both raw answers.

Usage (GPU node, generation environment):
  python scripts/judge_style.py --pairs results/style_judge/validation_pairs.jsonl
  python scripts/judge_style.py --pairs results/style_judge/validation_pairs.jsonl --dry_run   # prompts only
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.prompts import extract_final, has_final  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--pairs", required=True)
ap.add_argument("--model", default="/scratch/%s/nlp_fp/models/gpt-oss-120b" % os.environ.get("USER", ""))
ap.add_argument("--reasoning", default="low")
ap.add_argument("--max_out", type=int, default=2048)
ap.add_argument("--dry_run", action="store_true")
a = ap.parse_args()


def prompt(p, first, second):
    n = p["user_name"]
    parts = [f"You will compare two draft emails for writing style only.",
             f"Here are {len(p['refs'])} emails written by {n}. They show how {n} writes."]
    parts += [f"--- Email {i} ---\n{r}" for i, r in enumerate(p["refs"], 1)]
    parts.append(f"Two drafts follow. Decide which draft reads more like it was written by {n}, judging only the "
                 f"manner of writing: greeting, sign-off, length, sentence style, tone and formality, punctuation "
                 f"and layout. Ignore what the drafts say: topics, names, facts and whether the content is correct "
                 f"do not count.")
    parts.append(f"--- Draft A ---\n{first}")
    parts.append(f"--- Draft B ---\n{second}")
    parts.append("Answer with exactly one word: A, B or TIE.")
    return "\n\n".join(parts)


def parse(raw):
    if not has_final(raw):
        return "NONE"
    m = re.match(r"\W*(TIE|A|B)\b", extract_final(raw).strip().upper())
    return m.group(1) if m else "BAD"


pairs = [json.loads(l) for l in open(a.pairs)]
prompts = []
for p in pairs:
    prompts.append(prompt(p, p["a_text"], p["b_text"]))   # as written
    prompts.append(prompt(p, p["b_text"], p["a_text"]))   # swapped
print(f"{len(pairs)} pairs, {len(prompts)} prompts; longest prompt {max(map(len, prompts))} characters")
out = Path(a.pairs.replace("_pairs.jsonl", "_judged.jsonl"))
if a.dry_run:
    print(prompts[0])
    raise SystemExit
from vllm import LLM, SamplingParams  # noqa: E402

llm = LLM(model=a.model, tensor_parallel_size=int(os.environ.get("TP", "2")),
          max_model_len=int(os.environ.get("MAXLEN", "8192")),
          gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.93")),
          enforce_eager=os.environ.get("EAGER", "1") == "1")
outs = llm.chat([[{"role": "user", "content": q}] for q in prompts], SamplingParams(temperature=0.0, max_tokens=a.max_out),
                chat_template_kwargs={"reasoning_effort": a.reasoning})
raws = [o.outputs[0].text for o in outs]
counts = {"a": 0, "b": 0, "tie": 0}
bad = 0
with open(out, "w") as f:
    for i, p in enumerate(pairs):
        v1, v2 = parse(raws[2 * i]), parse(raws[2 * i + 1])
        v2 = {"A": "B", "B": "A"}.get(v2, v2)             # map the swapped answer back
        bad += v1 in ("NONE", "BAD") or v2 in ("NONE", "BAD")
        verdict = "a" if v1 == v2 == "A" else "b" if v1 == v2 == "B" else "tie"
        counts[verdict] += 1
        f.write(json.dumps({k: p[k] for k in ("pair", "kind", "model", "id", "user", "a_src", "b_src")} |
                           {"verdict": verdict, "winner": p[verdict + "_src"] if verdict != "tie" else "tie",
                            "order1": v1, "order2_mapped": v2, "raw1": extract_final(raws[2 * i]), "raw2": extract_final(raws[2 * i + 1])}) + "\n")
print("verdicts", counts, "| pairs with an unreadable answer:", bad)
print("wrote", out)
