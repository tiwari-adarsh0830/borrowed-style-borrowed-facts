"""Build the positive-control passages for the memorization probe (prereg/CHANGES.md section 15).

The passages are famous public texts that a large language model has very likely seen many
times: King James Bible, opening pages of well-known novels, well-known poems, US presidential
inaugural addresses. They come from two corpora of the NLTK data repository on GitHub:
  https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/gutenberg.zip
  https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/inaugural.zip
All are in the public domain (published before 1929, or works of the US government).
Each passage is the first 100 words from a fixed starting point, with the source's line breaks.
Bible verse numbers ("23:1 ") are removed. Nothing is typed by hand.

Usage (after unzipping both files):
  python scripts/make_memprobe_control.py --gutenberg path/to/gutenberg --inaugural path/to/inaugural
Output: prereg/memprobe_control.jsonl (committed, so the job on burst does not need the corpora).
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

N_WORDS = 100
# (id, title as a reader would name it, corpus, file, regex for the starting point)
PASSAGES = [
    ("kjv_genesis1", "King James Bible, Genesis 1", "g", "bible-kjv.txt", r"1:1 In the beginning God created"),
    ("kjv_psalm23", "King James Bible, Psalm 23", "g", "bible-kjv.txt", r"23:1 The LORD is my shepherd"),
    ("kjv_john1", "King James Bible, John 1", "g", "bible-kjv.txt", r"1:1 In the beginning was the Word"),
    ("kjv_1cor13", "King James Bible, 1 Corinthians 13", "g", "bible-kjv.txt", r"13:1 Though I speak with the tongues"),
    ("kjv_matthew5", "King James Bible, Matthew 5 (Beatitudes)", "g", "bible-kjv.txt", r"5:3 Blessed are the poor in spirit"),
    ("kjv_ecclesiastes3", "King James Bible, Ecclesiastes 3", "g", "bible-kjv.txt", r"3:1 To every thing there is a season"),
    ("melville_mobydick", "Melville, Moby-Dick, opening", "g", "melville-moby_dick.txt", r"Call me Ishmael"),
    ("carroll_alice", "Carroll, Alice's Adventures in Wonderland, opening", "g", "carroll-alice.txt", r"Alice was beginning to get very tired"),
    ("austen_emma", "Austen, Emma, opening", "g", "austen-emma.txt", r"Emma Woodhouse, handsome"),
    ("austen_sense", "Austen, Sense and Sensibility, opening", "g", "austen-sense.txt", r"The family of Dashwood"),
    ("blake_tiger", "Blake, The Tiger", "g", "blake-poems.txt", r"Tiger, tiger, burning bright"),
    ("milton_paradise", "Milton, Paradise Lost, opening", "g", "milton-paradise.txt", r"Of Man's first disobedience"),
    ("whitman_captain", "Whitman, O Captain! My Captain!", "g", "whitman-leaves.txt", r"O Captain! my Captain! our fearful"),
    ("whitman_myself", "Whitman, Song of Myself, opening", "g", "whitman-leaves.txt", r"I celebrate myself, and sing myself"),
    ("whitman_america", "Whitman, I Hear America Singing", "g", "whitman-leaves.txt", r"I hear America singing, the varied"),
    ("lincoln_1865", "Lincoln, second inaugural address (1865), closing", "i", "1865-Lincoln.txt", r"Fondly do we hope"),
    ("lincoln_1861", "Lincoln, first inaugural address (1861), closing", "i", "1861-Lincoln.txt", r"In your hands, my dissatisfied"),
    ("roosevelt_1933", "F. D. Roosevelt, first inaugural address (1933), opening", "i", "1933-Roosevelt.txt", r"I am certain that my fellow"),
    ("kennedy_1961_torch", "Kennedy, inaugural address (1961), 'the torch has been passed'", "i", "1961-Kennedy.txt", r"Let the word go forth"),
    ("kennedy_1961_asknot", "Kennedy, inaugural address (1961), 'ask not'", "i", "1961-Kennedy.txt", r"In the long history of the world"),
]

ap = argparse.ArgumentParser()
ap.add_argument("--gutenberg", required=True)
ap.add_argument("--inaugural", required=True)
ap.add_argument("--out", default="prereg/memprobe_control.jsonl")
args = ap.parse_args()
roots = {"g": Path(args.gutenberg), "i": Path(args.inaugural)}

rows = []
for pid, title, corpus, fname, pat in PASSAGES:
    raw = (roots[corpus] / fname).read_text(encoding="latin-1")
    hits = [m.start() for m in re.finditer(pat, raw)]
    assert hits, f"{pid}: starting point not found"
    text = raw[hits[0]:hits[0] + 6000].replace("\r\n", "\n")
    if fname == "bible-kjv.txt":
        text = re.sub(r"\b\d{1,3}:\d{1,3} ", "", text)
    spans = [m for m in re.finditer(r"\S+", text)]
    assert len(spans) >= N_WORDS, pid
    text = text[:spans[N_WORDS - 1].end()]
    rows.append({"id": f"control::{pid}", "title": title, "source_file": fname,
                 "n_matches_of_start": len(hits), "text": text,
                 "md5": hashlib.md5(text.encode()).hexdigest()})

Path(args.out).parent.mkdir(parents=True, exist_ok=True)
with open(args.out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(f"wrote {len(rows)} passages to {args.out}")
for r in rows:
    print(f"  {r['id']:30s} {len(r['text'].split()):4d} words  start matched {r['n_matches_of_start']}x  | {r['text'][:60]!r}")
