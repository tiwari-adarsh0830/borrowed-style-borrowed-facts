# Mistakes, gotchas and lessons

Read this before starting any session. Add an entry whenever something goes wrong or
a wrong claim is caught, so it is not repeated. Newest at the bottom.

1. **Python `hash()` is not reproducible across runs** (2026-11-26). The random
   retrieval seed first used `hash((seed, id))`, which changes every run
   (PYTHONHASHSEED). Fixed: md5-based seed in `scripts/build_dataset.py`. Never use
   `hash()` for seeds.

2. **Regexes double-counted numbers** (2026-11-26). A phone number 713-853-1234 was
   counted as the phone plus "713", "853", "1234". Fixed with span exclusion in
   `leakage.extract`; test added. Any new regex must go in the ordered list in
   `REGEXES` and respect covered spans.

3. **spaCy small model misses some names** (2026-11-26, open). `en_core_web_sm` does
   not tag "Per Sekse" as a person. Hurts both leakage recall and the masking fix (F2a).
   Decide sm vs trf vs LLM extractor on 50 hand-labeled replies before freezing.

4. **The detector flags names people mention all the time** (2026-11-26, open). On the
   human gold replies (dev), "leaks" were mostly colleagues and standing topics
   (Ken Lay, California, PUC), not copied facts. Human rates: random k5 6.0%,
   semantic k5 14.3%. Always compare model rates to the `none` condition and to the
   human baseline; plan a frequent-vs-rare entity split.

5. **Same-recipient retrieval often returns fewer than k emails** (2026-11-26). Only
   about half the targets have 5 earlier emails to the same recipient; ~14% have none
   (`data/processed/stats.json`). Do not compare same-recipient k5 to other strategies
   without handling this.

6. **gpt-oss needs the harmony chat format** (Tulip lesson, Oct 2026). A raw prompt
   gave garbage. Use `LLM.chat(...)`, not `LLM.generate(...)`, and keep only the final
   channel (`prompts.extract_final`). On the first real run, read 10 raw outputs to
   confirm the split works before scoring anything.

7. **Do not use the capstone Slurm account** (`ds_ga_1006_001-2026fa`). Ask the NLP TAs
   for this course's account and partition.

8. **gpt-oss-120b does not fit on 2x A100 40GB** (Tulip, Oct 3 2026). It loaded only
   with about 2,000 tokens of context. Use an 80GB GPU (NYU if available, else a
   rented H100). An earlier claim in chat that Tulip had run 120b fully was wrong; it
   was only a load test. Check source files before stating what was run.

9. **Enron is in The Pile** (contamination). Models may have memorized these emails.
   The `none` condition, a memorization check and the Panza "David" emails are the
   controls; the memorization check is not written yet.

10. **Proposal/Overleaf** (2026-11-04). The ACL .tex needs acl.sty, acl_natbib.bst and
    refs.bib next to it; a new Overleaf project compiles its own blank main.tex until
    the main document is switched.

11. **The Slurm account was already announced; session 1 said "ask the TAs"**
    (2026-11-26). It is `ds_ga_1011-2026fa`, in the Brightspace announcement "GPU access
    for coursework" (Oct 7). Before writing "unknown, ask someone" in PROGRESS.md, search
    the course announcements (they arrive by email from Brightspace).

12. **No coursework on Torch** (announcement Oct 7 2026). All final project jobs go on
    NYU HPC Cloud Bursting through OOD (https://ood.burst.hpc.nyu.edu/). Session 1 notes
    and `hpc/setup_env.sh` mentioned Torch as an option; that was wrong and is removed.
    Burst also shuts down instances after 20 minutes of low GPU utilization.
