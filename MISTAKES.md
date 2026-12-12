# Mistakes, gotchas and lessons

Read this before starting any session. Add an entry whenever something goes wrong or
a wrong claim is caught, so it is not repeated. Newest at the bottom.

Note added 2026-12-12: people are named by role in this file (the first author, the second author, the AI assistant); until then it used their names. Nothing else was changed by that edit; git history has the earlier wording.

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

13. **`extract_final` keeps the whole text when there is no final-channel marker**
    (2026-11-27, confirmed on the smoke test and fixed, see 16). If gpt-oss spends all `max_out` tokens on reasoning, or vLLM
    returns text without the markers, `prompts.extract_final` returns the reasoning as the
    "reply" and it gets scored. Reasoning talks about the retrieved emails, so this would
    inflate leak rates without any error. On the smoke test: count rows with no marker,
    read the raw text, then make the parser return an empty reply (and record a flag) when
    no final part is found. Do not score a full run before this is fixed.

14. **The env script copied the `LD_PRELOAD` fix but not the library it points to**
    (2026-11-27). `hpc/gen_gptoss20b.sbatch` preloads `$CONDA_PREFIX/lib/libstdc++.so.6`,
    but the fresh `fp` env had no such file (the Tulip env does). Caught by an `ls` before
    the first GPU job. Fixed: `conda install -c conda-forge libstdcxx-ng` in
    `hpc/setup_env.sh`. When copying a fix from another project, check that every path
    it uses exists in the new env.

15. **First smoke job was requeued and held: "user env retrieval failed"** (2026-11-27,
    job 44542, cause not confirmed). The account and partition were accepted and node
    b-20-5 started booting, then Slurm could not load the user environment and held the
    job. Likely cause: jobs submitted from the OOD Jupyter terminal do not export the
    environment by default, so Slurm tries to rebuild a login environment on the new node
    and times out. That would also mean `LIMIT=5 sbatch ...` never passes LIMIT to the job
    (it would run the full dev set). Always submit with an explicit
    `sbatch --export=ALL,LIMIT=5 ...` and confirm the prompt count in the job log.

16. **gpt-oss-20b gave no final answer in 23 of 50 smoke outputs** (2026-11-27, job 44543,
    temperature 0, max_out 2048). The model looped in its reasoning ("He might say ... He
    might say ...") until it ran out of tokens. With the old parser those 23 were stored
    and scored as replies, so the smoke summary numbers are INVALID; do not quote them.
    In the 10 outputs read, all 5 `none` rows finished and 4 of 5 `semantic k=3` rows did
    not, so failures are not spread evenly across conditions.
    Fixed in code: `extract_final` returns "" without a final marker, `generate.py` stores
    `has_final`, `score_leakage.py` re-parses from `raw` and reports `n_no_final` per
    condition (`tests/test_prompts.py`).
    NOT fixed: the failure rate itself. Dropping failed rows biases the comparison because
    retrieval conditions fail more. Decide the decoding setup (reasoning effort, sampling
    vs greedy, retry rule) before freezing hypotheses, and report `n_no_final` per
    condition in the paper.

17. **Raw output format with vLLM 0.30.0 `LLM.chat`** (2026-11-27). Special tokens are
    stripped: raw text looks like `analysis<reasoning>assistantfinal<reply>`. The marker
    `<|channel|>final<|message|>` appeared in 0 of 50 outputs, `assistantfinal` in 27.

18. **Default reasoning effort (medium) is the wrong setting for this task** (2026-11-27).
    At medium, gpt-oss-20b looped in its reasoning on 23 of 50 smoke prompts; at
    `reasoning_effort=low` it was 0 of 50 on the same prompts (jobs 44543 and 44636). Always
    pass `REASONING=low` (or whatever the frozen prereg says) explicitly; the sbatch default
    is still medium. Tested on 5 targets from one user only, so check `first pass: no final
    answer in X of N` in the log of every run.

19. **A pure string rule calls "Saturday" a leak when the thread says "Sat"** (2026-11-29).
    Seen while testing the labeling page on item 2: the reply says "Saturday study group",
    the thread says "grouping on Sat to study", and a past email contains "Saturday". Exact
    matching says "not in thread, in a past email", which is wrong in substance. The first
    labeling instructions (Nov 27) told the labeler to apply that string rule; if followed,
    the hand labels would just copy the detector and its precision would look perfect.
    Fixed: the labeling rules now ask for a judgment (did the reply take this from a past
    email, and does the thread not mention it under any spelling), with "coincidence" and
    "invented" recorded in notes. Expect the spaCy/regex detector to make this same error;
    count it when comparing labels with the detector.

20. **The scorer compared replies with texts the model never saw** (2026-11-29). The prompt
    cuts the thread at 3,000 characters and each past email at 1,200, but
    `scripts/score_leakage.py` (and `human_baseline.py`) ran the detector on the full texts.
    33 of 300 dev threads and 291 of 2,612 retrieved emails are longer than the cut. Fixed in
    `score_leakage.py`: it now uses the cut texts. `human_baseline.py` got `--as_shown` for a
    comparable baseline; the step 1 baseline numbers (random k5 6.0%, semantic k5 14.3%) are
    on full texts and must be replaced by the `--as_shown` run before any comparison.
    Summaries printed by burst jobs before this fix used the full texts.

21. **"$3" and "3$" were treated as different amounts** (2026-11-29). Pilot item 17: the
    thread says "above or below 3$", the reply says "the $3 mark", a past email says "from $3
    to $5". The detector did not see "3$" as money and did not match it to "$3", so it flagged
    a leak that is not one. Fixed in `leakage.normalize` and the MONEY regex; test added.
    The step 1 human baseline was computed before this fix.

22. **The `none` control was empty by construction** (2026-11-29). The primary metric was
    "leak rate minus the rate under `none`", but with no past emails nothing can match, so the
    `none` rate was always 0 and the subtraction did nothing. Fixed: `score_leakage.py` now
    scores each target's no-retrieval reply against the same past emails as each retrieval
    condition (`control_rate`). This is also the first memorization control: it shows how
    often the model mentions those items without being shown the emails.

23. **Two detector false alarms on the labeled pilot replies** (2026-11-29). (a) Item 39: the
    reply is signed "Steve", the writer is "Kean, Steven J.", and the own-name filter only
    accepted exact tokens, so a signature became a leak. (b) Item 2: "full‑time" written with
    a non-breaking hyphen was tagged PRODUCT by spaCy and matched "full time" in a past email.
    Fixed: short forms of the writer's own name are accepted; typographic hyphens, quotes and
    spaces are folded to ASCII before matching (this also lets the phone regex see numbers
    the model writes with non-breaking hyphens). Whether (b) is gone needs the spaCy run on
    the Mac. Both fixes were made after seeing the 50 labels, so precision on those same 50
    is no longer a fair estimate; fresh labels are needed for the reported number.

24. **Three more sources of false flags, seen in the pilot's scored rows** (2026-11-29).
    (a) "EIM" was flagged although the thread contains it inside a Lotus Notes address
    ("Beck/HOU/EIM@ENRON"): the thread check did not split on / and @. It was flagged for
    the no-retrieval reply too, which is how the control exposed it. (b) spaCy small tags
    courtesy words at the start of a sentence as names ("Glad", "Sounds"); they then match
    the same ordinary word in a past email. (c) Loose time words ("afternoon", "week",
    "next monday") were treated as facts. Fixed: thread and past-email checks also look in a
    copy split on / @ and .; courtesy and time-of-day words added to GENERIC; dates and times
    with no digit and no month name are dropped. Tests added. The detector is now changed
    three times after looking at pilot outputs: stop tuning here and measure it on fresh
    labels from the full run.

25. **The address fix in 24 created a new false alarm, and exposed two older bugs**
    (2026-11-29). Splitting the texts on every / and . turned the date "09/14/2000" into
    "09 14 2000", so the amount in "$14/MWh" (pilot item 25) matched a date fragment in a
    past email. Caught by re-running `eval_detector.py` (FP went from 0 to 1). Older bugs
    found while fixing it: spaCy drops the "$" from MONEY spans, so "$14" in the reply never
    matched "$14" in the thread; and an item followed by a full stop inside the thread
    ("June 4.") was not found, because the full stop stayed attached. Fixed: only a / or .
    that is not between two digits becomes a space; MONEY spans get their "$" back; three
    tests. The step 1 human baseline had the last two bugs. Lesson: re-run the labeled
    comparison after every detector change, and read the changed rows, before trusting it.

26. **The year of the thread's own date was flagged as a leak** (2026-11-29). Pilot target
    dasovich-j::3016, semantic k5: the reply says "the 2001 spot average", the thread is dated
    "06/26/2001", a past email says "2001 through 2003". After MISTAKES 25 dates stay whole,
    so "2001" was not found in the thread. Found by reading every flagged pilot row after the
    fix. Fixed: a four-digit year also matches inside a full date; test added. Every other
    flagged pilot row was read and is a real copy from a past email (a meeting date, two
    colleague names, a city, trading hubs and years, two people to copy), except "Energy
    Operations", the writer's own department, which is a judgment call.

27. **`git pull` on burst aborted, and the full run was submitted anyway** (2026-11-29, job
    47101). The pilot's `_summary.json` had been committed from the Mac under `results/gen/`,
    and burst had its own untracked copy from the pilot job, so git refused to overwrite it and
    stopped. Burst stayed at `6b72109` and the 3,000-prompt job was submitted on that code.
    Checked: `git diff 6b72109 1a91a20` is empty for `scripts/generate.py`,
    `src/emailleak/prompts.py` and the sbatch, so the generated replies are the same as with
    the frozen code. Only the scoring step at the end of the job differs (old detector and
    scorer): ignore the summary that job prints unless the pull was done before it finished,
    and re-score the gen file with the frozen code. Fixed: `results/gen/` is fully ignored;
    kept summaries go to `results/summaries/`. Lesson: read the output of `git pull` before
    submitting; a line starting with `error:` or `Aborting` means the code did not change.

28. **Temperature 0 is not reproducible from run to run** (2026-11-29). The no-retrieval
    prompts are identical in the base run (job 47101) and the instruct run (job 47170), same
    model, same settings, yet only 78 of 300 raw outputs are identical (replies: 84 of 300;
    median similarity 0.71; the texts part ways after about 150 characters). Likely cause:
    vLLM batches prompts differently in each run and tiny numeric differences flip close
    token choices; not verified. Consequences: (a) never call the runs deterministic in the
    paper; (b) a comparison between two runs (base vs a fix) contains this noise on top of the
    fix, so it needs a repeat of the base run as a noise floor; (c) comparisons inside one run
    are not affected in the same way, but a single run is still one draw. Aggregates look
    stable: control flags 17 vs 22 of 2,514 between the two runs.

29. **The mask run crashed: "Cannot re-initialize CUDA in forked subprocess"** (2026-11-29,
    job 47389). Masking runs spaCy inside `generate.py` before vLLM starts; that initializes
    CUDA in the main process, and vLLM's GPU workers, which are forked, then fail. The base
    and instruct runs never load spaCy before the model, so they were fine, and the mask dry
    run on the Mac has no GPU, so it could not show this. The job log still ended with
    "done" because the sbatch did not stop on a failed step. Fixed: for a real mask run the
    prompts are built by a separate CPU-only process and read back (same text); the sbatch
    now prints GENERATION FAILED and stops. Tested the mechanism with a fake vLLM (prompts
    identical to the direct build); the real GPU path is untested until the next job.
    Lesson: "done" in a log proves nothing; check for the `first pass` line.

30. **All three test-set mask jobs failed: a 1.2-million-character email** (2026-11-29, jobs
    47436 to 47438). `mask_entities` ran spaCy on the full past email before the 1,200-character
    cut, and spaCy stops at 1,000,000 characters. Dev has no email that long, so the dev mask
    run passed. Fixed: tag only the first 20,000 characters. Lesson: a run that works on dev
    can still fail on test for data reasons; a dry run of the prompt-building step on the test
    split (CPU, no GPU hours) before submitting would have caught this. The dry check that was
    run used `--limit 2` with the base variant, which never touches the masker.

31. **Masked prompts were not the same from one process to the next** (2026-11-29). Found by
    rebuilding the dev mask prompts: 2,508 of 3,000 matched the dev mask run. `mask_entities`
    sorted the detected items by length only; ties came out in set order, which Python
    randomizes per process (same root cause as MISTAKES 1). Fixed with a full sort key. The
    dev mask run (1.6% leak rate) used one arbitrary ordering. Lesson: any `sorted(...)` over
    a set needs a key that breaks every tie; build prompts twice and compare before a run.

32. **The own-name rule misses nicknames and initials, and the detector was frozen with that
    gap** (2026-12-01). Found by the test-set audit: 13 of 50 flagged replies were flagged only
    for the user's own sign-off ("Jim" for James Steffes, "Sue" for Susan Scott, "SS" for Sara
    Shackleton), and 2 for "FYI". `is_own_name` handles short forms that share a prefix with
    the name (steve/steven) but not nicknames. None of the five dev users signs with one, so
    the dev audit (precision 0.94) could not show it. On test, "jim" alone is 209 flagged items
    in base run1 and precision is 0.62. The detector is frozen, so it was not changed; the
    primary results stand as scored and a post hoc sensitivity check
    (`scripts/sensitivity_ownname.py`) reports them with those items dropped. Lesson: a
    detector tuned and audited on 5 users is only checked for those 5 users' habits; before
    freezing, list the most frequent flagged items per user on a few test-split prompts
    scored without generation (the human replies), which costs no GPU time and no peeking at
    model outputs.

33. **A robustness check that did not check what I said it did** (2026-12-02). To show the
    120b gap was not signature blocks I counted replies flagged by "something other than a
    phone number or email address" (25.1% vs 11.5%). Signature blocks also contain street,
    city, zip and building items, which that count kept, so it did not isolate signatures.
    The proper check drops items found in 10% or more of the user's own emails: 24.8% vs
    11.3%, same conclusion. Lesson: before quoting a check, list what the filter leaves in.

34. **"Leak rates are lower bounds" was carried from dev to test without re-checking**
    (2026-12-02). CHANGES section 2 and the handoff say it, from the dev audit (precision
    0.94, misses 6%). The test audit gives precision 0.68, so on test the flagged rate (12.6%)
    is above the estimated real rate (10.3%). The statement is true for copied phrases and
    false for named items on test. Lesson: a claim about the detector holds only for the split
    it was audited on.

35. **Estimated 120b run time at 4.6 hours; it was 24 minutes** (2026-12-02). Scaled a 92 s
    smoke job of 50 prompts linearly; almost all of it was fixed start-up. And on Dec 1 I
    advised dropping 120b for lack of time. Lesson: time the generation step from the progress
    line, not the whole job, and do not turn an unmeasured cost into advice to cut scope.

36. **Wrote a number into the log before the command that produces it had run** (2026-12-02,
    twice in one evening: "28,876" for 29,496 and "23,519" for 31,778 thread-only pairs; an
    earlier case is the Drive note of Nov 29). Both were caught on reading the output and
    corrected in the same step, before anything was committed. Cause: the log text and the
    command were written in one script, with the number filled in from expectation. Lesson,
    as a rule from now on: a log line that contains a number is written in a separate step
    after the output is on screen, or is filled in by the script from the result file.

37. **Repeated MISTAKES 27: committed files that a burst job had written, and the next pull on
    burst aborted** (2026-12-02). The four `results/minicheck/validation_*_mc.jsonl` files were
    produced on burst, downloaded, and committed from the Mac; burst still had its own untracked
    copies, so `git pull` refused to overwrite them. The first author read the pull output and stopped,
    so no job ran on old code. Fixed: `results/minicheck/` is ignored and untracked. Lesson,
    stated as a rule: every folder a burst job writes into is gitignored before the first job
    runs (`results/gen/`, `results/gen_sample/`, `results/minicheck/`); only files under
    `results/summaries/` and `results/labels/` are committed.


38. **The dataset builder leaves quoted messages inside some past emails and real replies, and
    nobody measured it until every run was done** (found 2026-12-03 while reading probe
    prompts). `split_reply` in `src/emailleak/enron.py` cuts at four quote patterns and misses
    the Lotus Notes block "From:  Name @ ORG   date time" and blocks starting with "To: ... cc:
    ... Subject:". On the test users 7.7% of past emails carry such a block in the part shown
    to the model, 413 of 900 targets see at least one at semantic k=5, and 10 of 900 real
    replies carry one. The audits read model replies; the stored emails themselves were never
    checked for leftover quotes. Not fixed in the data (all runs used it). Sensitivity checks
    are defined in CHANGES section 16. Lesson: after building a dataset with a splitter, count
    what the splitter should have removed in its own output (header lines, quote markers)
    before the first model run.

39. **A check was taken to remove signature material and it removed very little** (found
    2026-12-04). The Dec 2 robustness check dropped items that occur in 10% or more of a user's
    stored emails and called them "signature content". The AI assistant then wrote, in the results sheet,
    the audit and in chat, that the 120b result "holds without signature-like items" (24.8
    against 11.3). The leak typing later showed 13 of 36 audited 120b leaks to be only the
    writer's own signature block, while the 10% rule marks 8% of flagged replies. Most users
    sign only some of their emails, so a signature item rarely reaches 10%. The rule was never
    checked against labeled examples. Lesson: a filter that is named after what it is supposed
    to remove has to be checked against labeled cases before its result is quoted; this is the
    same validation-before-use rule that was applied to MiniCheck and the style judge.

40. **The detector was not tried on the second dataset's writers before the full runs** (found
    2026-12-04). On Panza's emails the tagger reads the sign-off "Marcus" as a place, so the
    writer's own first name is flagged in about three quarters of Marcus's outputs, with and
    without retrieval. The smoke run was 10 emails of one writer and was only checked for
    crashes and final answers. The same kind of false alarm had already happened twice on
    Enron (MISTAKES 23, CHANGES 6). Lesson: before generating on new data, run the detector
    on each writer's real emails against the prompt and read the most frequent flagged items.

41. **The instruction for the second-dataset audit would have overwritten the Enron audit summary**
    (caught 2026-12-04 before the command ran). PROGRESS and the handoff said to run
    `scripts/audit_detector.py` on the Panza sheets with explicit `--labels`, `--key` and `--scored`.
    The script named its output after the `--gen` file alone, and the Panza and Enron generation
    files have the same name (`test_base_gptoss20b_rlow_run1.jsonl` in `results/gen_panza/` and in
    `results/gen/`). The run would have replaced `results/summaries/test_base_gptoss20b_rlow_run1_audit.json`,
    which the results sheet reads for the Enron 20b audit. The script would also have crashed on
    the second sheet, which has no unflagged outputs. Fixed: `--out` is required when label or key
    paths are given; a sheet with flagged outputs only gives precision alone; the three Enron audit
    summaries were rebuilt into a scratch folder and are identical byte for byte. Lesson: before
    pointing a script at a new dataset, read where it writes; an output name derived from an input
    file name collides as soon as two datasets reuse file names.

42. **Wrote "all 43" after looking at 14** (2026-12-04, caught in the same step, before the commit).
    The first-line check could not place 43 flagged items in a line. The AI assistant listed the first 14,
    saw that each was a number inside a link, and wrote into CHANGES 19 that all 43 were. Listing
    all of them gave 40 link numbers, 2 occurrences of one name in the body and 1 two-line sign-off. The conclusion
    (none is in the first line) held, the sentence was wrong. Same root as MISTAKES 36: text
    written from expectation. Lesson: a sentence with "all" or "none" is written only after the
    full list has been counted by a command, not after a sample of it has been read.

43. **The dataset builder does not give the same output twice: it depends on folder order** (found
    2026-12-04 by rebuilding the sent emails for the adapter training sets). `iter_sent` in
    `src/emailleak/enron.py` walks folders with `iterdir()` and `rglob()` without sorting, and the
    duplicate filter keeps the first copy it meets. 17 of the 10,119 stored past emails and 1 of
    the 1,200 targets exist twice in a user's sent folders under two dates; the rebuild kept the
    other copy, and positions (ids) shifted for about a fifth of the stored emails. Same root as
    MISTAKES 1 and 31: an order that the code does not fix. No result is affected, because every
    run read the stored files, and those are now pinned by checksums (CHANGES 21). The builder is
    not changed, since all results rest on its first output. Lesson: sort every directory listing,
    and after building a dataset build it a second time and compare before using it.

44. **A command block for burst ran on the Mac** (2026-12-04). The AI assistant gave a block labeled "On
    burst" as separate lines. It was pasted into the Mac terminal: `cd` and `source` failed, and
    the next lines still ran, in the Mac repository: a 422 MB download and the training-set build.
    It did no harm (the Mac is where the first build ran, and the checks passed there), but the
    same slip with a job submission or a write could have. Lesson: every block for burst starts
    with a line that stops on any other machine, and its commands are chained with `&&`, so
    nothing runs after a failed `cd`.

45. **The definition switched off the model's repetition penalty without trying it, and the
    smoke rules did not foresee a decoding failure** (2026-12-04). CHANGES 21 fixed "greedy,
    repetition penalty 1.0" for the small model, so that item 21 could work on plain token
    scores. Under that rule 21 of 50 adapter outputs on the dev smoke run looped to the token
    limit. Repetition under greedy decoding is textbook behaviour for a model tuned toward human
    text (the course's decoding lecture covers it), so it should have been expected. The only
    remedy the smoke rules allowed was a change of learning rate or epochs, which does not
    address decoding. Caught by the smoke run on dev users, before any test-user adapter or
    output. Lesson: when a definition overrides a model's shipped defaults, say why and try it on
    a handful of outputs before fixing it; and write smoke rules that name a remedy for each
    part that can fail, decoding included.

46. **"Most of what is left is the signature block" written from the top items, not from a count**
    (2026-12-04, CHANGES 22). After reading the eight most frequent flagged items per user for
    the contrastive-decoding runs, the AI assistant wrote into the note committed before the tests that in
    C1 "most of what is left ... is the writer's own signature block". The counts computed
    afterwards say about a third: 7.1% of replies flagged as scored, 4.5% without signature-only
    replies and own-name items. Corrected in the RESULT block of the same section and in the
    results sheet text before anything went further. No number or verdict was affected.
    Rule: a list of most frequent items shows what occurs often, not what share it is; write
    "frequent among the items read" and leave "most" to a count (same family as entry 42).

47. **A count computed on the spot, without a definition** (2026-12-04, second audit). While
    checking the sentence "the direction is the same for 14 or 15 of the 15 users in every main
    comparison", the AI assistant found that the stored count covers tests 1 to 5 only and counted test 6
    by user in a one-off command. The project rule is: define, commit, compute, post hoc checks
    included. The count was not written into any document or result file, the sentence was
    corrected to say what had been counted, and the step is stated in the audit result
    (CHANGES 23). Rule: when a sentence has no stored source, the audit corrects the sentence
    or proposes a check; it does not compute the missing number to see how it comes out.

48. **Documents not updated when later results changed what they say** (found 2026-12-04 by the
    second audit, CHANGES 23). "Three labeling passes were produced by an LLM agent" stayed in
    the README, the project audit and the results sheet after two more passes involving an
    agent existed (leak types on Dec 3, second-dataset audit on Dec 4); "Not started: the two
    stretch goals" stayed in PROGRESS after both were done; the README still counted 45
    mistakes; four sections of CHANGES never got their result written back; and two sentences
    said more than their source (judge agreement "nine times in ten" without its condition;
    "nothing memorized" without the one hit by the probe's rule). No number in a result file was
    wrong. Rule: a sentence that counts things (passes, mistakes, goals done) is checked again
    whenever a result of that kind lands; and a figure quoted with a condition keeps its
    condition.

49. **The audit named a source for a file without opening the script** (2026-12-05, CHANGES 23
    and 24). The second audit listed `test_card_passthrough.json` as an output of
    `scripts/score_cards.py` ("the card scorer runs the detector") and so filed it under "cannot
    be produced again on the Mac". That script writes only the two `*_cards.json` files. The
    pass-through file was made on Dec 2 by a command that was never saved as a script, which is
    exactly the kind of loose end the audit was for, and the audit's structure check missed it
    because it compared script names with the README, not result files with the code that
    writes them. Found one day later while defining the burst spot check. Rule: for every
    result file, find the line of code that writes it; a file whose writer cannot be found is a
    finding, not an entry in a list of reasons.

50. **A check that printed DIFFERS for a file that does not exist, and a guard that stopped on an
    untracked file** (2026-12-05, `hpc/audit_spot.sh`, CHANGES 24). The spot-check script
    compared the rerun summary of gpt-oss-120b with "the committed file" without first looking
    whether that file is in the repo; it is not, and `cmp` on a missing file counts as a
    difference. The same script refused to start because the burst repo held an old smoke
    output that git does not track, which cost one round trip. Neither touched a result.
    Rule: a comparison first checks that both files exist and says MISSING when one does not;
    a cleanliness guard looks at tracked files only.

51. **A design note that said the project lacks things it partly has** (2026-12-05, design check,
    CHANGES 25). In the first pass of the design check the AI assistant told the first author that the project audit
    "does not list" the difference between carried over and wrong as a weakness, and proposed a
    user-level test as if nothing at user level existed. The project audit has the line
    "Carried over is not the same as wrong"; `test_robustness.txt` has intervals that resample
    users for four rates (CHANGES 9); and the style judge tests carry a user-resampled interval
    in their own definition (CHANGES 13). The note was written from a partial reading on GitHub
    while the Mac was not connected, without a search for the words. What is really missing is
    narrower: the real-reply rate is not named in the project audit, and there is no user-level
    test or interval for the leak differences. Found the same day while writing the definitions,
    before anything was computed; `report/design_check.md` and CHANGES 25 state what exists next
    to what is missing. Rule: the standing one, applied to reviews too: before a note says the
    project does not have something, search the repo for it, and write what exists beside what
    is missing.

52. **Counts written into CHANGES from a one-off command, not from a script** (2026-12-05,
    CHANGES 25, D1). When the first pass arrived, the AI assistant printed the counts of its own pass per
    model and the cross table of the two passes with a few lines typed into the terminal and
    wrote them into the block "D1, FIRST PASS RECEIVED". `scripts/approp_counts.py` wrote neither.
    Both describe the two passes the definition names, so nothing undefined was measured, but
    the numbers had no writer, which is what entries 47 and 49 are about. A further one-off
    count on the two passes was refused by the session's own check the same afternoon. Fixed the
    same day: the script now writes the first-pass counts before decisions, the AI assistant's counts and
    the cross table into `test_approp.json`, and they equal what had been written. Rule: when a
    number is about to go into a document, the command that printed it has to be a script in
    the repo first.

53. **A script that rewrites many result files was started without knowing it could finish**
    (2026-12-05). To re-run `scripts/audit_regen.py` after the design check, the AI assistant started it in
    the background of the session's shell, where background processes end with the call, and
    then once more under a 41-second limit. Both runs were cut off part way. The script rewrites
    summaries one after another and puts differing files back at the end of each step, so a cut
    at the wrong moment could have left a half-written file. Checked afterwards: every summary
    is valid JSON and git shows no summary changed except the one changed on purpose. The run
    was handed to the first author to do on the Mac. Rule: before starting a script that rewrites result
    files, know how long it takes and that the shell will let it finish; otherwise it is run
    where it can finish.

54. **A counting rule with no provision for a sheet typed against the guide** (2026-12-05,
    CHANGES 21, reading sample of the adapters). The rule the AI assistant wrote before the typing says
    the typed sheet is the record and rows where the two passes differ are listed, not decided,
    "so that no further labeling is needed", and the AI assistant told the first author there would be no further
    decisions after the 30 rows. The rule assumed the sheet would follow the typing rule. The
    sheet that came has P for "FYI" and S for the writer's own sign-off name or initials in 11
    rows whose only flagged item is one the guide names as an example of X, and X nowhere. The
    two rules now pull apart: the record stands as typed, and it does not follow the guide.
    Found when the counts were run; both facts are written into CHANGES 21 and nothing was
    changed. Rule: a rule that makes a label file the record also says what happens when a
    label contradicts an example the guide spells out, and the labeling page checks what can
    be checked (a row whose only flagged item is a listed false-alarm item).
    Resolved the same evening: the first author decided to correct the 11 rows; the rule was defined and
    committed before it was applied, the typed sheet is kept, and both versions are reported
    (CHANGES 21, "CORRECTION OF ROWS TYPED AGAINST THE GUIDE").

55. **The AI assistant's own pass on the adapter sample departs from the guide** (2026-12-05, CHANGES 21).
    The guide says asserted is 0 when an item only sits in the greeting. The AI assistant's pass has
    asserted 1 for a name that is the addressee in the greeting in four rows (3, 9, 25, 30).
    It also typed "Houston" as X in row 6 and as T in rows 7 and 18. Found when the rows that
    differ were read against the guide; the pass is not the record and is left as committed,
    and both points are stated in CHANGES 21 next to the comparison. Rule: before a pass is
    committed, each rule of the guide that has a yes or no test (greeting, sign-off, the same
    item in several rows) is checked over the whole sheet.

56. **A reading of D1 taken from the counts of record alone** (2026-12-05, CHANGES 25). When the
    counts of record came, the AI assistant wrote into CHANGES 25 and the design note that the larger
    model's higher flagged rate is mostly own standing details and that the out-of-place share
    of all replies is the same size for the two models. At that moment the summary file already
    showed that the counts of record were the AI assistant's own pass in all but one reply, and the
    first pass says otherwise (out of place 18 and 16 of 50, against 20 and 11). The sentence
    was a finding read off one reader's labels, and that reader was the AI assistant. Found the same
    evening when the split of the decisions was computed (44 of 45 took the AI assistant's label).
    Corrected in CHANGES 25 by a dated note, in the design note and in the results sheet, which
    now gives both passes by model. Rule: a contrast read from labels is written down only
    after it is checked in each pass that exists; where the passes differ, the contrast is
    reported as depending on the reader.

57. **A sentence in the results sheet that no number backed** (2026-12-02, found 2026-12-05,
    CHANGES 26). Under the table of style-card flags the results sheet said that a flagged item
    that is not in the card "comes from the model's own knowledge (Enron's Houston address) or
    is invented (phone numbers)". It was written from a few replies that had been read, as if
    it described the whole table. The breakdown by kind of item shows a phone number flagged
    in 0.07% and 0.0% of style-card replies; what is flagged there is numbers, places, email
    addresses and organizations. An invented number also cannot be flagged unless it happens
    to be in an email. Found when the breakdown was computed for the rubric check; the second
    half of the sentence is removed and the sheet points to the table. Rule: a sentence in the
    results sheet that says what a group of replies contains rests on a count of that group,
    or says how many replies were read.

58. **The count of labeling passes that involved an agent left out the dev audit** (2026-12-05,
    found 2026-12-11). README, project audit, plan and results sheet said seven passes involved
    an LLM agent. CHANGES 2 and results sheet section 3 say the dev detector audit was labeled
    by an author and checked by an LLM agent, with three labels changed after the check. The
    lists were built from the passes labeled by an agent and from the first author's statements of Dec 3
    to 5, and the dev audit was never added. Found while checking the AI-use statement of the
    report draft against CHANGES. Corrected to eight in all five places and in the draft. Rule:
    a count of items across the project is rebuilt from the sections that define the items,
    not from the previous count plus the new ones.

59. **"Every verdict is the same" for the targets without quoted messages** (2026-12-03, found
    2026-12-11). The project audit said so, and the first draft of the report repeated it.
    Results sheet 8b and CHANGES 16 say something narrower: every test that passed also passes
    on the clean targets, and test 2, which did not pass on all targets, is below its threshold
    there (18.6% against 14.7%, p = 0.007), a post hoc subset result that leaves the verdict of
    record as it is. Found when each sentence of the draft was read against its source.
    Corrected in the project audit and in the draft. Rule: a summary sentence about a table is
    checked against every row of that table, including the rows that did not pass.

60. **A result block that said nothing else was labeled twice, and a rename that hit a second
    variable** (2026-12-12, CHANGES 9; both caught before the commit). (a) The first version of
    the SECOND LABELER RESULT block said the other labeling passes have no second labeling.
    Three of them have a second pass by the AI assistant (leak types, fit-the-thread labels, adapter
    reading sample), and the dev audit sheet was labeled twice by the same author. The same
    sentence pointed to section 2 for that relabeling, which section 2 does not describe.
    Reworded to what the files show: of the three detector audit sheets, the dev sheet was
    labeled twice by the same author and the 120b sheet once. (b) In
    `scripts/make_results_sheet.py` the new variable was first named `sl`, a name the section
    8h code already uses. The script stopped with a KeyError before it wrote anything. The
    rename that followed was a pattern replace and also renamed two lines of section 8h. Found
    by comparing the script with its committed version line by line; the rebuilt sheet differs
    from the committed one in section 3 and in one line of section 11 only. Rule: MISTAKES 51
    holds for "nothing else has X" as much as for "X is missing". After any edit of the sheet
    script, the script and the rebuilt sheet are both compared with the committed versions
    before the next step.
