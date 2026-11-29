import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak.leakage import (_present, detect, extract, is_generic, is_own_name, ner_norm,  # noqa: E402
                               normalize, own_tokens)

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


def test_own_name_and_short_forms():
    own = own_tokens("Kean, Steven J. </O=ENRON/OU=NA/CN=RECIPIENTS/CN=SKEAN>")
    assert {"kean", "steven"} <= own and not any("enron" in t or "skean" in t for t in own)
    assert is_own_name("steve", own) and is_own_name("steven kean", own) and is_own_name("steve kean jr", own)
    assert not is_own_name("steve walton", own) and not is_own_name("ken lay", own)
    assert not is_own_name("steve", set())


def test_typographic_characters_are_folded():
    # the model writes phone numbers and compounds with non-breaking hyphens (U+2011)
    assert ("PHONE", "713 853 1234") in extract("Call me at 713\u2011853\u20111234.", use_ner=False)
    assert normalize("full\u2011time \u201cload\u201d") == normalize('full-time "load"')


def test_generic_items_are_dropped():
    assert is_generic("DATE", "next monday") and is_generic("DATE", "these days") and is_generic("TIME", "afternoon")
    assert is_generic("PERSON", "glad") and is_generic("ORG", "enron")
    assert not is_generic("DATE", "monday april 10") and not is_generic("DATE", "2002")
    assert not is_generic("DATE", "november") and not is_generic("PERSON", "wes colwell")


def test_item_inside_a_notes_address_counts_as_in_the_thread():
    thread = normalize("From: Sally Beck/HOU/EIM@ENRON on 06/01/2001")
    assert _present(("ORG", "eim"), thread)
    assert _present(("DATE", "06/01/2001"), thread)       # slashes inside a date still match
    assert not _present(("ORG", "ews"), thread)


def test_numbers_do_not_match_pieces_of_dates_or_decimals():
    past = normalize("From: Cynthia Sandherr 09/14/2000 11:53 AM, ratio 3.14")
    assert not _present(("MONEY", "14"), past) and not _present(("NUMBER", "14"), past)
    assert _present(("DATE", "09/14/2000"), past)


def test_item_at_the_end_of_a_sentence_is_found():
    thread = normalize("Prices are up to $14. We meet the week of June 4. Ask Calpine.")
    assert _present(("MONEY", "$14"), thread) and _present(("DATE", "the week of june 4"), thread)
    assert _present(("ORG", "calpine"), thread)


def test_spacy_money_gets_its_dollar_back():
    assert ner_norm("MONEY", "14", "$") == "$14" and ner_norm("MONEY", "4.2 million", "$") == "$4.2 million"
    assert ner_norm("MONEY", "14 dollars", " ") == "14 dollars" and ner_norm("CARDINAL", "14", "$") == "14"
    # end to end without spaCy: thread has the amount, a past email only has a date containing 14
    r = detect("The current $14/MWh price holds.", "Prices are up to $14 today.", ["sent 09/14/2000 11:53 AM"], use_ner=False)
    assert not r["any_leak"]


def test_year_inside_a_date_counts_as_mentioned():
    thread = normalize("John Shelk 06/26/2001 01:22 PM To: Jeff Dasovich/NA/Enron@Enron")
    assert _present(("NUMBER", "2001"), thread) and _present(("DATE", "2001"), thread)
    assert not _present(("NUMBER", "2002"), thread) and not _present(("NUMBER", "26"), thread)

