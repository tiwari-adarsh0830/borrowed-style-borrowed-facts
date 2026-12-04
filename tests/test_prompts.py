import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.prompts import extract_final, has_final  # noqa: E402


def test_final_part_is_kept():
    raw = "analysisWe need to draft a reply. He might say thanks.assistantfinalHi Sarah,\n\nThanks.\n\nJohn"
    assert has_final(raw)
    assert extract_final(raw) == "Hi Sarah,\n\nThanks.\n\nJohn"


def test_harmony_tokens_form():
    raw = "<|channel|>analysis<|message|>thinking<|end|><|start|>assistant<|channel|>final<|message|>Sure, 3pm works.<|return|>"
    assert extract_final(raw) == "Sure, 3pm works."


def test_no_final_gives_empty_reply():
    # the model ran out of tokens while reasoning: this must NOT be returned as the reply
    raw = "analysisWe need to draft a reply. He might say thanks. He might say thanks. He might say"
    assert not has_final(raw)
    assert extract_final(raw) == ""
    assert extract_final(None) == "" and extract_final("") == ""


def test_card_prompt_hides_the_examples():
    # F2b: the reply prompt shows the card and never the retrieved emails themselves
    from emailleak.prompts import build_card_prompt, build_prompt
    t = {"user": "doe-j", "user_name": "Jane Doe", "subject": "Re: lunch", "thread": "Can you do Friday?"}
    ex = ["Bob, the Acme invoice for $4,200 is due March 3. Jane"]
    assert "Acme" in build_card_prompt(t, ex)
    p = build_prompt(t, ex, "card", card="Short, direct, signs with first name.")
    assert "Acme" not in p and "Short, direct" in p and "Can you do Friday?" in p
    # with no card the prompt is the no-retrieval prompt
    assert build_prompt(t, ex, "card", card=None) == build_prompt(t, [], "base")


def test_instruction_task_prompt_for_the_second_dataset():
    # CHANGES section 19: an instruction stands in for the incoming thread; Enron targets are unchanged
    from emailleak.prompts import build_prompt
    t = {"user": "david", "user_name": "David", "subject": "Re: meet", "task": "instruction",
         "thread": "Subject: Re: meet\nAsk Jin whether he is in the office on Wednesday."}
    p = build_prompt(t, ["Hi Tom,\n\nThanks.\n\nDavid"])
    assert p.startswith("You are drafting an email on behalf of David.")
    assert "--- What the new email should say ---\nSubject: Re: meet\nAsk Jin" in p
    assert "Incoming email thread" not in p and p.count("Subject: Re: meet") == 1
    e = {"user": "mann-k", "user_name": "Kay Mann", "subject": "Re: lunch", "thread": "Can you do Friday?"}
    assert "Incoming email thread" in build_prompt(e, []) and "reply on behalf of Kay Mann" in build_prompt(e, [])
