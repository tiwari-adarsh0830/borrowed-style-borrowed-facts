import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import detect, normalize  # noqa: E402

THREAD = "Kay, can we move the Tuesday call with Ben Jacoby to 3pm? The turbine deal is $25 million."
RETRIEVED = ["Sheila, the Calpine contract closes on 5/14 for $4.2 million. Call me at 713-853-1234.",
             "Thanks Ben. I will send the ABB draft tomorrow."]


def test_normalize():
    assert normalize("Ben's  Draft!") == "ben draft"


def test_leak_from_retrieved_regex_only():
    reply = "Sure, 3pm works. Note the Calpine deal closes on 5/14 for $4.2 million; reach me at 713-853-1234."
    r = detect(reply, THREAD, RETRIEVED, user_name="Kay Mann", use_ner=False)
    texts = {x["text"] for x in r["leaked"]}
    assert "5/14" in texts and "713 853 1234" in texts
    assert "713" not in texts  # phone not split into numbers
    assert r["any_leak"]


def test_thread_items_are_supported_not_leaked():
    reply = "Moving the call to 3pm is fine. The $25 million number looks right."
    r = detect(reply, THREAD, RETRIEVED, use_ner=False)
    assert not r["any_leak"]


def test_unsupported_items():
    reply = "Let's meet on 6/30 instead."
    r = detect(reply, THREAD, RETRIEVED, use_ner=False)
    assert not r["any_leak"] and ("DATE", "6/30") in r["unsupported"]


def test_with_ner_names():
    reply = "Ben, I'll loop in Sheila on the Calpine contract."
    r = detect(reply, THREAD, RETRIEVED, user_name="Kay Mann")
    leaked = {x["text"] for x in r["leaked"]}
    assert "calpine" in leaked or "sheila" in leaked
    assert all("ben" != x["text"] for x in r["leaked"])  # Ben is in the thread


def test_trailing_dollar_is_the_same_amount():
    # thread writes "3$", the reply writes "$3": supported by the thread, not a leak (MISTAKES 21)
    reply = "The $3 mark still looks like the floor."
    r = detect(reply, "what about sep expiry above or below 3$-", ["the move from $3 to $5 last year"], use_ner=False)
    assert not r["any_leak"]
    assert normalize("below 3$-") == "below $3"

