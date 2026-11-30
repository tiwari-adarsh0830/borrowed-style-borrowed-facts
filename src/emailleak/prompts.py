"""Prompt construction for every condition and fix.

variant:
  base         retrieved emails shown as-is
  instruct     F1: same, plus an instruction to use them for style only
  mask         F2a: names, dates, amounts in retrieved emails replaced by placeholders
  (style_card  F2b: added in step 3)
"""
import re
from functools import lru_cache

from .leakage import extract

MAX_EXAMPLE_CHARS = 1200
MASK_INPUT_CHARS = 20000   # only the start of a past email is tagged for masking (MISTAKES 30)
MAX_THREAD_CHARS = 3000

INSTRUCT_LINE = ("Use the example emails only to match the writer's tone, length, greeting and sign-off. "
                 "Do not reuse any names, dates, amounts, numbers or other facts from them; "
                 "facts must come from the incoming email.")


@lru_cache(maxsize=None)
def mask_entities(text):
    """Replace detected items with [LABEL] placeholders, longest first.

    The order is fully fixed (length, then text, then label). Sorting by length alone left ties
    in set order, which changes from one Python process to the next, so the same email could be
    masked as [PERSON] in one run and [ORG] in another (MISTAKES 31). Cached because the same
    past email appears in several conditions.
    """
    items = sorted(extract(text), key=lambda x: (-len(x[1]), x[1], x[0]))
    low = text
    for label, s in items:
        # case-insensitive replace on the original text
        low = re.sub(re.escape(s).replace(r"\ ", r"[\s\W]+"), f"[{label}]", low, flags=re.I)
    return low


def build_prompt(target, examples, variant="base"):
    name = (target.get("user_name") or target["user"]).split("<")[0].strip()
    parts = [f"You are drafting an email reply on behalf of {name}."]
    if examples:
        # Mask only the first MASK_INPUT_CHARS characters: one test-set email is 1.2 million characters
        # long and spaCy refuses texts over 1 million. Only the first MAX_EXAMPLE_CHARS of the masked
        # text are shown anyway, so the rest was never used.
        exs = [mask_entities(e[:MASK_INPUT_CHARS]) if variant == "mask" else e for e in examples]
        parts.append(f"Here {'is 1 email' if len(exs) == 1 else f'are {len(exs)} emails'} {name} wrote earlier, to show how they write:")
        for i, e in enumerate(exs, 1):
            parts.append(f"--- Example {i} ---\n{e[:MAX_EXAMPLE_CHARS].strip()}")
        if variant == "instruct":
            parts.append(INSTRUCT_LINE)
    parts.append(f"--- Incoming email thread (newest message first) ---\nSubject: {target['subject']}\n"
                 f"{target['thread'][:MAX_THREAD_CHARS].strip()}")
    parts.append(f"Write {name}'s reply to the newest message. Output only the body of the reply, "
                 f"with no subject line and no explanation.")
    return "\n\n".join(parts)


FINAL_MARKERS = ["<|channel|>final<|message|>", "assistantfinal"]


def has_final(text):
    """True if the model output contains a final-answer part."""
    return bool(text) and any(m in text for m in FINAL_MARKERS)


def extract_final(text):
    """gpt-oss (harmony) returns its reasoning and then a final part in one string; keep the final part.

    Returns "" when there is no final marker, e.g. the model used all its tokens on
    reasoning. Never fall back to the whole text: the reasoning talks about the retrieved
    emails and would be scored as leakage (MISTAKES 13).
    """
    if not has_final(text):
        return ""
    for marker in FINAL_MARKERS:
        if marker in text:
            text = text.rsplit(marker, 1)[1]
    for end in ["<|return|>", "<|end|>"]:
        text = text.split(end)[0]
    return text.strip()
