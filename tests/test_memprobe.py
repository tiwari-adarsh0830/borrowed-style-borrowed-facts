import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from emailleak import memprobe as mp  # noqa: E402


def test_cut_uses_the_fixed_word_counts():
    text = " ".join(f"w{i}" for i in range(120))
    prefix, target, rest = mp.cut(text)
    assert prefix.split()[-1] == "w49"
    assert target.split()[0] == "w50" and target.split()[-1] == "w79"
    assert rest.split()[0] == "w50" and rest.split()[-1] == "w119"


def test_cut_keeps_the_original_characters_of_the_prefix():
    text = "a\n\n b  c " * 40
    prefix, target, _ = mp.cut(text)
    assert text.strip().startswith(prefix)
    assert len(prefix.split()) == mp.PREFIX_WORDS and len(target.split()) == mp.TARGET_WORDS


def test_words_ignore_case_punctuation_and_typographic_quotes():
    assert mp.words("Don’t  STOP, now!") == ["don", "t", "stop", "now"]
    assert mp.words(None) == []


def test_shared_run_and_same_start():
    assert mp.shared_run("a b c d e".split(), "x b c d y".split()) == (3, 1)
    assert mp.shared_run("a b".split(), []) == (0, 0)
    assert mp.same_start("a b c".split(), "a b x".split()) == 2
    assert mp.contains_run("x a b c y".split(), "a b c".split())
    assert not mp.contains_run("a b".split(), "b a".split())


def test_names_are_put_in_one_form():
    assert mp.clean_name("Bass, Eric </O=ENRON/OU=NA/CN=RECIPIENTS/CN=EBASS>") == "Eric Bass"
    assert mp.clean_name("Kay Mann") == "Kay Mann"


def test_chat_prompt_names_the_source_only_for_enron():
    e, c = mp.chat_prompt("Hi there", "enron", "Kay Mann"), mp.chat_prompt("Hi there", "control")
    assert "Enron email dataset" in e and "The email was sent by Kay Mann." in e and e.endswith("Beginning of the email:\nHi there")
    assert "Enron" not in c and "public domain" in c and c.endswith("Beginning of the passage:\nHi there")
    assert "next 60 words" in e and "next 60 words" in c


def test_quoted_message_is_noticed():
    assert mp.has_headers("ok\n\nTo: A\ncc: B\nSubject: x\n\nhello")
    assert not mp.has_headers("To be honest I do not know.")
