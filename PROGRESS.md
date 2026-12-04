# Project log

What was done, in order, and what comes next. Numbers are in `report/results_sheet.md`.
Definitions and the reasons behind each measure are in `prereg/CHANGES.md`. Mistakes and the
rules that came out of them are in `MISTAKES.md`. The list of commitments is `report/plan.md`.

This file was rewritten on Dec 3 to be readable. The day-by-day working notes it replaced
(job numbers, error messages, intermediate checks) are in git history:
`git show 0d7825b:PROGRESS.md`.

## Current state (Dec 3, 2026)

- All planned runs on the test set are done for both models: four variants, three runs each,
  plus one sampling run per model.
- Leakage, style (judge and MAUVE), faithfulness, detector audits, robustness checks and the
  quoted-message check are computed and in the results sheet.
- The memorization probe is finished. It failed its own control on both models, so it is not
  a valid test of whether the emails are memorized. On the 1,684 test emails it found no
  email-specific text reproduced; every hit was read (CHANGES 15, results sheet 8c).
- Leak types are counted. The second-dataset repeat is defined and built; the runs are next.
- Not started: the explanation of why the larger model carries over more, the two stretch
  goals, the report.
- No second human labeler yet.

## Next step

1. Second dataset (CHANGES 19): commit the retrieval lists, smoke run on burst, six generation
   jobs, bring the results to the Mac, run `scripts/stats_panza.py`; then a 60-item detector
   audit on this data.
2. Leak typing: done.
3. Why the larger model carries over more, the stretch goals, a second full audit of every
   number. The report comes after that; examples are picked then.

At any point: Sheetal labels `results/labels/test_base_gptoss20b_rlow_run1_audit_sheet.csv`.

## Timeline

### Nov 26: data, detector, prompts

- Enron sent folders turned into reply pairs: 148 users, 83,568 sent emails, 22,679 usable
  pairs. The 20 users with the most pairs were kept: 5 dev users (300 targets) and 15 test
  users (900 targets), seed 20261126.
- For every target, the top five past emails under three retrieval rules: random, semantic
  (all-MiniLM-L6-v2) and same-recipient. Same-recipient has no email for 191 test targets.
- First version of the leak detector (spaCy `en_core_web_sm` plus regexes) with tests.
- Prompts for the base, instruct and mask variants; generation script; private GitHub repo.

### Nov 27: first model runs on the cluster

- Environment on NYU Cloud Bursting (vLLM 0.30.0), gpt-oss-20b on two A100 40GB cards.
- With the default reasoning effort the model gave no final answer in 23 of 50 outputs. With
  low reasoning effort it was 0 of 50, so every run uses low.
- A pilot of 10 dev targets gave the first replies to label.

### Nov 29: detector frozen, dev runs, test runs

- Adarsh labeled 50 pilot replies by hand. Reading the disagreements led to detector fixes
  (own short names, typographic characters, amounts, texts scored as shown to the model).
  The detector was then frozen at commit `41e1983`.
- `prereg/hypotheses.md` frozen at commit `1a91a20`.
- Dev runs with gpt-oss-20b: base, instruct, mask, and the base run a second time. The repeat
  showed that temperature 0 does not give the same output twice, so the design moved to three
  runs per variant with the target as the unit.
- Detector audit on dev: 100 replies labeled by Adarsh. Precision 0.94, miss rate 0.06.
- `prereg/CHANGES.md` sections 1 to 4 committed (`5da5a4d`): four primary tests and the
  test-set design, fixed before any test-set run.
- Test set, gpt-oss-20b: base, instruct and mask, three runs each. Tests 1, 3 and 4 passed.
  Test 2 (more leakage with five emails than with one) did not.

### Dec 1: test-set audit, first style metric, breakdowns

- Detector audit on the test set (100 replies, labeled by an LLM agent, reviewed by Adarsh).
  Precision dropped to 0.68. Almost all false alarms are the user's own nickname in the
  sign-off. The detector stayed frozen; a sensitivity analysis drops those items and every
  verdict is the same (CHANGES 6).
- A style metric based on form features (length, greeting, punctuation) was defined and run.
  It showed no reliable gain from retrieval (CHANGES 7).
- Breakdown of what is carried over, by type of item.
- Decision to run gpt-oss-120b as well.

### Dec 2: the larger model, the audit, the style card, MiniCheck

- gpt-oss-120b made to fit on two A100 40GB cards (settings in CHANGES 8). Nine test-set
  runs. H4 predicted less leakage from the larger model; it leaks about twice as much.
- Detector run on the real replies of the test set, as a human reference rate.
- Full audit of the project against the proposal, the instructor's feedback and the handout
  (`report/project_audit.md`), and a plan with every open commitment (`report/plan.md`).
- Robustness checks: per user, without signature-like items, rare items only, by recipient.
- Style card fix (CHANGES 10): the model sees a short description of the user's style and not
  the emails. Smoke-tested on dev, then three runs per model. It lowers flags on both models.
- One sampling run per model (CHANGES 11). The pattern holds.
- MiniCheck (CHANGES 12). As a measure of carry-over it failed its validation against the
  hand labels, so it is not used for that. Faithfulness against the thread is reported and
  does not differ much between conditions.

### Dec 3: style judge, MAUVE, remaining checks, memorization probe

- Style judge (CHANGES 13): gpt-oss-120b compares two drafts in both orders. Checked against
  100 pairs rated by Adarsh; it passed. On the test set every variant with past emails is
  preferred over the no-retrieval reply, on both models. H3 is supported.
- MAUVE (CHANGES 14): every variant is closer to the real replies than no retrieval, and all
  model replies stay far from real text.
- Masking fix checked by reading 90 replies (labeled by an LLM agent, reviewed by Adarsh):
  masked replies still carry over phrases and layouts that the detector cannot see.
- Detector audit on gpt-oss-120b replies (100 items, agent-labeled, reviewed): precision 0.66.
- Results sheet rebuilt by script from the result files.
- Memorization probe defined and built (CHANGES 15).
- Found while building the probe: the dataset builder missed one quoting format, so some
  stored emails still carry the other person's message (MISTAKES 38). Checked the same day
  (CHANGES 16): every verdict is the same on the targets that see no such email.
- README, plan and audit brought up to date.
- Probe smoke run on the dev users: neither way of asking passed the control. In chat mode
  the models refused most requests or stopped after a few words; in plain-text mode they did
  not continue the text at all. Plain-text mode is recorded as failed. The chat instruction
  was reworded once, and a rule on refused emails was added, both before any test-user email
  was probed (CHANGES 15).
- Second probe smoke run with the reworded instruction: chat mode reproduced 3 of 20 control
  passages on gpt-oss-20b and 9 of 20 on gpt-oss-120b; the rule needs 10. The smaller model
  tries and gets most passages wrong. The larger model recites what it attempts but refuses
  speeches and 41 of 42 emails. The probe is recorded as failed on both models.
- Probe run once on the test set for the record (1,684 emails, both models, both ways of
  asking). The control failed again. Five emails had a shared run of 10 or more words; all
  were read: four are the model repeating a list phrase already in the text it was shown, one
  is a stock closing phrase. All 63 item hits were read too: none holds something only the
  email could supply. Where the smaller model tried, it filled in names, numbers and
  signatures with invented ones.
- Leak typing defined (CHANGES 17) and the sheet built: the 71 replies that the two test-set
  audits labeled as real leaks, shuffled, model hidden. Five types and one yes/no question
  (does the reply state the borrowed item as a fact for the current matter).
  Claude's second pass is saved (`results/labels/test_leaktypes_claude.csv`) and committed
  before Adarsh's labels exist; the counting script is `scripts/leak_types.py`.
- First pass of the leak typing received: filled by an LLM agent and reviewed by Adarsh (his
  statement; the agent saw only the sheet). The two passes agree fully on S and N and differ
  in 13 of 71 rows, mostly on whether a T or a P is added. Adarsh decides those rows next.
- Shortlist of example replies written (`report/examples_shortlist.md`): candidates for each
  kind of leak, the harmless signature kind, an invented detail that is not a leak, what
  masking leaves behind, detector false alarms and a style comparison. The authors pick.
- Second email dataset inspected (`report/second_dataset_note.md`): Panza's David, Isabel and
  Marcus files hold 526 sent emails with subjects and no incoming emails. They became public
  after the models' knowledge cutoff. A reduced repeat in Panza's own task format is possible.
  Nothing built; Adarsh decides.
- All references checked (`report/references_check.md`): the 9 in the proposal, the 5 for the
  fixes and the one for the probe exist. Four small corrections for the bibliography.
- One table for all fixes (CHANGES 18, results sheet 1b), with the genericness check now run
  on the style card too. No fix makes replies more like the no-retrieval reply.

### Dec 4: second dataset set up

- Adarsh left the form of the second-dataset repeat to Claude. Chosen: all three people in
  Panza's data (526 emails), in Panza's own task format, with three tests fixed beforehand
  (CHANGES 19). Emails stored in `data/panza/emails.jsonl`; code and job files written;
  nothing generated yet. Enron prompts are unchanged by the code change (same checksums).
- A sheet for Adarsh's decisions on the 13 leak-typing rows:
  `results/labels/test_leaktypes_decisions.csv`.
- Second dataset, first two steps done: the model wrote a usable instruction for all 526
  emails, and the retrieval lists are built and checked (`data/panza/`). Next: smoke run,
  then six generation jobs.
- Leak typing closed (CHANGES 17, results sheet 4b). Adarsh kept the reviewed agent label on
  all 13 disputed rows. Of the audited leaks, 4 of 35 on the smaller model and 13 of 36 on the
  larger one are only the writer's own signature block; 80% and 67% state a carried-over item
  as a fact, plan or instruction.

## Who labeled what

| Labels | Who |
|---|---|
| 50 pilot replies, dev (Nov 29) | Adarsh |
| Dev detector audit, 100 replies (Nov 29; redone Dec 1, 94 of 100 the same) | Adarsh |
| Test detector audit, gpt-oss-20b, 100 replies | LLM agent, reviewed by Adarsh |
| Masking check, 90 replies | LLM agent, reviewed by Adarsh |
| Test detector audit, gpt-oss-120b, 100 replies | LLM agent, reviewed by Adarsh |
| Style ratings, 100 pairs | Adarsh |
| Second labeler | Not done |

## Versions to cite

Local: Python 3.13.5, torch 2.15.0, spaCy 3.8.18 with `en_core_web_sm` 3.8.0,
sentence-transformers 6.3.0. Cluster: vLLM 0.30.0, the same spaCy versions. Models:
gpt-oss-20b and gpt-oss-120b, reasoning effort low, temperature 0, at most 2,048 output tokens.
