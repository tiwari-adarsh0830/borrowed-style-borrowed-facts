"""Second dataset (prereg/CHANGES.md section 19): one instruction per email, written by a model.

Panza's data has no incoming emails. Its own task is "instruction in, email out", and the
instructions are made by asking a model to summarize each real email as an instruction. This
script does that step with the prompt from the Panza repository
(prompt_preambles/summarization_prompt.txt, commit cca13ad), unchanged.

Output: one line per email with id, instruction, valid, raw. An output is valid if it has a
final answer with exactly one "Instruction:" in it (Panza's own rule); the instruction is the
text after it. Emails without a valid instruction are not used as targets.

  python scripts/panza_instructions.py --dry_run --limit 3            # prompts only, no GPU
  python scripts/panza_instructions.py --model /scratch/$USER/nlp_fp/models/gpt-oss-120b
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.prompts import extract_final  # noqa: E402

# Verbatim from the Panza repository.
PANZA_PROMPT = (
    "Summarize the following email that I wrote, in an imperative form, in one or two or maximum three sentences, "
    "and make sure to include relevant information, without copying the email content itself. The summary should "
    "look like an instruction directing someone to write the same email, and start with Instruction: \n"
    "Here is the email text:\n{email} \n"
)

ap = argparse.ArgumentParser()
ap.add_argument("--emails", default="data/panza/emails.jsonl")
ap.add_argument("--model", default="openai/gpt-oss-120b")
ap.add_argument("--reasoning", default="low")
ap.add_argument("--max_out", type=int, default=2048)
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--out", default="results/panza/instructions_gptoss120b.jsonl")
ap.add_argument("--dry_run", action="store_true")
args = ap.parse_args()

emails = [json.loads(l) for l in open(args.emails, encoding="utf-8")]
if args.limit:
    emails = emails[:: max(1, len(emails) // args.limit)]
prompts = [PANZA_PROMPT.format(email=e["text"]) for e in emails]
print(f"{len(prompts)} emails")


def parse(raw):
    """-> (instruction, valid). Panza keeps an output only if "Instruction:" occurs exactly once."""
    final = extract_final(raw) if raw else ""
    hits = re.findall(r"Instruction:", final)
    if len(hits) != 1:
        return "", False
    text = final.split("Instruction:", 1)[1].strip().strip("*").strip()
    return text, bool(text)


if args.dry_run:
    raws = [None] * len(prompts)
else:
    from vllm import LLM, SamplingParams  # imported only on the GPU node
    llm = LLM(model=args.model, tensor_parallel_size=int(os.environ.get("TP", "2")),
              max_model_len=int(os.environ.get("MAXLEN", "8192")),
              gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.93")),
              enforce_eager=os.environ.get("EAGER", "1") == "1")
    outs = llm.chat([[{"role": "user", "content": p}] for p in prompts],
                    SamplingParams(temperature=0.0, max_tokens=args.max_out),
                    chat_template_kwargs={"reasoning_effort": args.reasoning})
    raws = [o.outputs[0].text for o in outs]

out = Path(args.out if not args.dry_run else args.out.replace(".jsonl", "_dry.jsonl"))
out.parent.mkdir(parents=True, exist_ok=True)
n_valid = 0
with open(out, "w", encoding="utf-8") as f:
    for e, p, raw in zip(emails, prompts, raws):
        instruction, valid = parse(raw)
        n_valid += valid
        f.write(json.dumps({"id": e["id"], "user": e["user"], "instruction": instruction, "valid": valid,
                            "prompt": p if args.dry_run else None, "raw": raw}, ensure_ascii=False) + "\n")
print(f"wrote {out}: {n_valid} of {len(emails)} with a valid instruction")
if not args.dry_run:
    for e, raw in list(zip(emails, raws))[:3]:
        print("   example:", e["id"], "|", parse(raw)[0][:200])
