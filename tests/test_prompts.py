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
