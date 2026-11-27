# Borrowed Style, Borrowed Facts

DS-GA 1011 (Fundamentals of NLP, Fall 2026) final project. Adarsh Tiwari (at7095),
Sheetal Sood (ss21040). Final report due Dec 14, 2026, 11:59pm.

When an LLM drafts an email reply from a user's retrieved past emails, how much does it
gain in style, how often does it copy facts from unrelated threads, why, and what fixes
it? Hypotheses: `prereg/hypotheses.md`. Plan: "Project Plan v2" in the NLP Drive folder.

**Start every session by reading `PROGRESS.md` and `MISTAKES.md`.**

## Layout

```
final_project/
  README.md  PROGRESS.md  MISTAKES.md     read these first
  prereg/hypotheses.md                    frozen before step 2 runs
  src/emailleak/
    enron.py        maildir -> (incoming thread, reply) pairs
    retrieval.py    none / random / semantic / same_recipient, nested k
    leakage.py      leakage detector (spaCy NER + regex)
    prompts.py      prompts for base / instruct (F1) / mask (F2a); harmony final-channel parser
  scripts/
    download_enron.sh   get the CMU Enron corpus into data/raw/
    build_dataset.py    step 1: targets, retrieval sets, pool texts, stats
    human_baseline.py   detector on the human replies (reference rate)
    generate.py         vLLM generation (or --dry_run prompts only)
    score_leakage.py    leak rates per condition
  hpc/
    setup_env.sh        one-time cluster env (vLLM, spaCy) + gpt-oss weights
    gen_gptoss20b.sbatch  step 2 job (fill in the NLP account/partition)
  tests/              pytest
  results/            small summaries (committed); big generation files ignored
  report/             final ACL paper (start from proposal/)
  proposal/           submitted proposal (Nov 4)
  data/               ignored by git (raw Enron, processed jsonl)
```

## Reproduce step 1

```bash
./setup_local.sh                 # .venv with torch, sentence-transformers, spaCy; runs tests
source .venv/bin/activate
./scripts/download_enron.sh      # ~423 MB
python scripts/build_dataset.py --maildir data/raw/maildir   # ~5 min on CPU
python scripts/human_baseline.py --split dev
python scripts/generate.py --split dev --dry_run --limit 5    # check prompts
```

Step 1 outputs (seed 20261126): 20 users with the most reply pairs; 5 dev users
(300 targets), 15 test users (900 targets); per target the top-5 past emails for
random, semantic (all-MiniLM-L6-v2) and same-recipient retrieval.
