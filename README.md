# Borrowed Style, Borrowed Facts

Cross-thread leakage in retrieval-personalized email replies.
DS-GA 1011 (Fundamentals of NLP, Fall 2026) final project. Adarsh Tiwari (at7095) and
Sheetal Sood (ss21040). Final report due Dec 14, 2026, 11:59pm, no slip days.

When a model drafts an email reply and is shown some of the user's past emails, the reply can
sound more like the user. It can also pick up names, numbers and dates from those past emails
that have nothing to do with the new thread. We measure both on Enron reply pairs with
gpt-oss-20b and gpt-oss-120b, and test three fixes.

Last updated: Dec 4, 2026.

## Where to look first

| File | What it is |
|---|---|
| `PROGRESS.md` | Project log: current state, next step, and a dated timeline of what was done. |
| `MISTAKES.md` | Every mistake made so far (59) and the rule that came out of it. Read before changing anything. |
| `report/plan.md` | The 24 commitments (proposal, instructor feedback, handout, audit, design check, rubric check) and what closes each. |
| `report/results_sheet.md` | Every reported number, built by script from `results/summaries/`. |
| `report/paper/` | First draft of the report (Dec 11): `main.tex` in ACL style, `refs.bib`, three figures, `main.pdf`. The figures are drawn by `scripts/make_report_figure.py` from the result files (Dec 12). |
| `report/references_check.md` | Every reference looked up, with corrections for the bibliography. |
| `report/second_dataset_note.md` | What Panza's email data contains and what a repeat on it would look like. |
| `report/examples_shortlist.md` | Candidate example replies for each kind of error, with excerpts, to pick from for the report. |
| `report/project_audit.md` | Plain-language account of what was promised, what was found, and where the project is weak. |
| `report/design_check.md` | Design check of Dec 5: what the design gets right, nine design problems with what already exists on each, and which need new numbers (CHANGES 25). |
| `prereg/hypotheses.md` | Hypotheses H1 to H4, frozen Nov 29 before the first full run. |
| `prereg/CHANGES.md` | Everything decided after the freeze, in 24 dated sections. Each measure is defined there before its data exists. |

## Status

Done on the test set (15 users, 900 targets, three runs per variant and model):

- Leak rates for no retrieval and for random, same-recipient and semantic retrieval at k = 1, 3, 5.
- Four variants on both models: base, instruct, mask, style card.
- Six leak tests, three detector audits, a reading check of the masking fix.
- Style: an LLM judge checked against human ratings, MAUVE, and a form metric that showed nothing.
- Faithfulness with MiniCheck, one sampling run per model, robustness checks.
- A check for quoted messages that the dataset builder left inside stored emails (MISTAKES 38).

Verdicts so far: retrieval raises leakage (H1) and style match; similar emails leak more than
random ones (H2); the style gain survives masking (H3); the larger model leaks more, not less
(H4 contradicted). Growth of leakage with k did not pass its test on the smaller model.
About half of the larger model's extra leakage at semantic k=5 is replies that carry over
only the writer's own signature block; it still leaks more without them, and every leak test
that passed still passes without them (CHANGES 20).

Second dataset (Panza's emails, three people): retrieval raises flags over the control; the
other two comparisons do not pass, and the larger model does not leak more there. Its rates
as scored are mostly one writer's sign-off name; without it they are small and the verdicts
are the same (CHANGES 19). Most of what is flagged then is a recipient's first name in the
greeting, taken from a retrieved email when the instruction names nobody; beyond the greeting
line the effect is not distinguishable from the control.

The memorization probe was run and failed its own control on both models, so there is no
valid direct test of memorization. By its rule one of 1,684 emails counts as reproduced with
specific text; read, that match is a stock closing phrase, so nothing only an email could supply
was reproduced (CHANGES 15).

The detector audit on the second dataset is done: by the labels of record nearly all flags there
are false alarms, because a borrowed recipient name is not counted as a leak (CHANGES 19).

Stretch goal, per-user LoRA adapters on Qwen2.5-7B-Instruct (CHANGES 21, results sheet 8f): an adapter
carries items from its training emails into replies, as retrieval does from the prompt, and gives
the larger style gain; most of what it carries over is general Enron material.

Stretch goal, contrastive decoding on the same model (CHANGES 22, results sheet 8g): penalising at
decoding time the tokens that the retrieved emails made likelier cuts flagged carry-over by more
than half and keeps the judged style gain over the no-retrieval reply; carry-over stays above the
control.

Design check (CHANGES 25, results sheet 8h, `report/design_check.md`): with the user as the unit,
tests 1, 3, 4 and 5 and the style card on the larger model hold; the style card on the smaller
model does not. The users' real replies, scored by the same detector, are flagged at least as
often as the smaller model's replies at five similar emails, so the rate alone does not show the
smaller model doing something the person would not; the difference from no retrieval and the
kind of item do. The subject line, which the detector does not see, matters for a handful of
replies. Read by hand, 31 of 100 flagged replies hold a detail that is out of place in the
thread, 43 only the writer's own standing details, 8 only details that fit, 6 could not be told
and 12 carried nothing over (CHANGES 25 D1, results sheet 8h; two first passes gave the same
label in 55 of 100 rows; in the other 45 the first author chose between the two labels and took the AI assistant's
in 44, so these counts are the AI assistant's pass in all but one row, and his first pass has 34 of 100
as out of place).

Second labeling of the 20b test audit sheet (CHANGES 9, results sheet section 3): the second
author's labels and the labels of record are the same on 96 of the 100 replies (kappa 0.911);
the detector's precision is 0.64 by her labels and 0.68 by the labels of record. She labeled the
replies herself and had an AI agent review her labels; the labels of record are an agent's,
reviewed by the first author. Both labelings involved an agent, so this is reported as two
labelings of one sheet, not as two independent human readers.

Open: the final report text (a draft is in `report/paper/`), the cleanup of the repo and the
code link. The rubric check of Dec 5 is the
last section of `report/project_audit.md`; the one number it found missing (which kinds of item
each fix removes) is computed (CHANGES 26, results sheet section 4). The second audit of every number is closed (CHANGES 23 and 24). See
`report/plan.md`.

## Layout

```
final_project/
  README.md  PROGRESS.md  MISTAKES.md
  prereg/
    hypotheses.md             frozen hypotheses
    CHANGES.md                everything defined after the freeze
    memprobe_set.json         emails used by the memorization probe (ids and checksums, no text)
    memprobe_control.jsonl    20 public-domain control passages for the probe
  src/emailleak/
    enron.py                  maildir -> (incoming thread, reply) pairs
    retrieval.py              none / random / semantic / same-recipient, nested k
    prompts.py                prompts for base, instruct, mask, card; parser for the model's final answer
    leakage.py                leak detector (spaCy NER + regexes), frozen at commit 41e1983
    memprobe.py               definitions for the memorization probe
  scripts/                    one script per step, listed below
  hpc/                        cluster setup and job files
  tests/                      pytest (detector, prompts, probe)
  results/
    summaries/                small result files, committed; the results sheet reads these
    labels/                   labeling sheets, keys and filled labels, committed
    style_judge/              validation pairs, ratings and key, committed
    human_baseline/           detector on the real replies
    gen/ gen_sample/ gen_panza/ panza/ minicheck/ mauve/ probe/ style/    job outputs, NOT in git
  report/                     plan, audit, results sheet (the paper itself is not started)
  proposal/                   submitted proposal (Nov 4)
  data/                       raw and processed Enron are NOT in git; data/panza/ (second dataset) is
```

## Scripts

Data and generation

| Script | What it does |
|---|---|
| `download_enron.sh` | Gets the CMU Enron corpus into `data/raw/`. |
| `build_dataset.py` | Builds targets, retrieval lists and pool texts (seed 20261126). |
| `generate.py` | Writes replies with vLLM for every condition and variant, or prompts only with `--dry_run`. |
| `score_leakage.py` | Runs the detector on a generation file; leak and control rate per condition. |
| `human_baseline.py` | Runs the detector on the real replies. |

Tests and breakdowns (all read saved files)

| Script | CHANGES section | Output in `results/summaries/` |
|---|---|---|
| `stats_multirun.py` | 3 | `test_multirun_stats.json` (tests 1 to 4) |
| `stats_h4.py` | 8 | `test_h4_*_stats.json` (120b against 20b) |
| `stats_fixes.py` | 3, 10 | `test_fixes_stats.json` (all variants side by side) |
| `fixes_table.py` | 18 | `test_fixes_table.json` (leakage, style, faithfulness, length, genericness in one table) |
| `sensitivity_ownname.py` | 6 | `test_sensitivity_ownname.json` |
| `leak_breakdown.py`, `extra_checks.py`, `robustness_checks.py` | 9 | `test_base_leak_breakdown.json`, `test_extra_checks.json`, `test_robustness.txt` |
| `score_cards.py` | 10 | `test_card_*` (do the style cards pass facts through) |
| `stats_sampling.py` | 11 | `test_sampling_stats.json` |
| `quoted_checks.py` | 16 | `test_quoted_checks.json` |
| `stats.py`, `compare_variants.py` | 1 to 3 | dev-set files (single-run McNemar) |
| `user_direction.py` | 24 | `test_user_direction.json` (for how many of the 15 users each leak test points the same way) |
| `card_passthrough.py` | 24 | `test_card_passthrough_rebuilt.json` (rebuilds the Dec 2 table "where the flags in style-card replies come from", which had no script) |
| `user_level_tests.py` | 25 (D2) | `test_user_level.json` (the six leak tests with the user as the unit: sign test on 15 users, interval that resamples users, each test again without one user) |
| `subject_check.py` | 25 (D3) | `test_subject_check.json` (how many flags are items that are in the subject line; the tests with the subject counted as thread) |
| `human_reference.py` | 25 (D4) | `test_human_reference.json` (the real replies counted the way the model replies are) |
| `make_approp_sheet.py`, `approp_counts.py`, `make_approp_decisions.py` | 25 (D1) | `results/labels/test_approp_*` (sheet, labeling page, guide, key for 100 flagged replies: do the carried-over items fit the thread?); then `test_approp.json` (counts of record after the decisions in `test_approp_decisions_filled.csv`); the rows where the two passes differ, for the first author to decide |
| `fix_breakdown.py` | 26 | `test_fix_breakdown.json`: by kind of item, how much each fix removes |
| `second_labeler.py` | 9 | `test_second_labeler.json` (the second author's labels on the 20b test audit sheet against the labels of record: same label, kappa, 2x2 table, items that differ, detector precision and miss rate by each) |
| `small_types_counts.py`, `small_types_correct.py`, `make_small_type_tool.py` | 21 | `small_l0_types.json` (what the 30 adapter replies of the reading sample carried over: as typed, after the correction of 11 rows typed against the guide, and by the AI assistant's pass); `results/labels/small_l0_types_sheet_corrected.csv`; the page to type them on, `results/labels/small_l0_types_tool.html` |
| `audit_regen.py`, `audit_numbers.py`, `audit_doc_numbers.py` | 23 | `audit2_regen.json`, `audit2_tests.json`, `audit2_docs.json` (second audit: summaries produced again, tests recomputed by a second implementation, hand-written numbers looked up) |

Detector audits and human checks

| Script | What it does |
|---|---|
| `make_label_sheet.py`, `label_tool_template.html`, `audit_detector.py`, `eval_detector.py` | Build an audit sheet (and its labeling page); precision and miss rate from the filled sheet. |
| `make_mask_check_sheet.py`, `mask_check.py` | Blind reading check of the masking fix (section 9). |
| `make_type_sheet.py`, `leak_types.py` | Sheet for typing the real leaks found in the test-set audits; counts per model and agreement between two passes (section 17). |

Style, faithfulness, memorization

| Script | CHANGES section | What it does |
|---|---|---|
| `style_metric.py`, `stats_style.py` | 7 | Form metric and its two tests (not passed). |
| `make_style_pairs.py`, `judge_style.py`, `validate_judge.py`, `stats_judge.py`, `judge_length_check.py` | 13 | LLM style judge: pairs, judging, human check, test-set results, length check. |
| `mauve_run.py` | 14 | MAUVE between real replies and model replies. |
| `score_minicheck.py`, `validate_minicheck.py`, `stats_faithfulness.py` | 12 | MiniCheck: failed validation as a carry-over measure; faithfulness against the thread. |
| `make_memprobe_set.py`, `make_memprobe_control.py`, `memprobe.py`, `score_memprobe.py` | 15 | Memorization probe: emails, control passages, generation, scoring. |
| `panza_prepare.py`, `panza_instructions.py`, `panza_retrieval.py`, `stats_panza.py` | 19 | Second dataset (Panza's emails): data, instructions, retrieval lists, tests. |
| `panza_ownname.py` | 19 | Second dataset again with the writer's own sign-off name dropped as an item (post hoc). |
| `panza_firstline.py` | 19 | Second dataset: which flagged outputs are flagged only in the first line (the greeting), and the tests without them (post hoc). |
| `why_120b.py`, `signature_only.py`, `signature_tests.py` | 20 | What the larger model's extra carry-over consists of; replies that carry over only the writer's own signature block; all leak tests without them (post hoc). |
| `build_lora_trainset.py` | 21 | Stretch goal: rebuilds each user's sent emails from the raw corpus, checks them against the stored ones, writes the training sets for the per-user adapters. |
| `generate_cd.py`, `cd_select.py` | 22 | Stretch goal: contrastive decoding against carry-over (fix F3) and the choice of its setting on the dev users. |
| `make_style_pairs_cd.py`, `stats_cd.py` | 22 | Stretch goal: judge pairs and the two tests for contrastive decoding; `stats_cd.py --items` prints flagged items only. |
| `make_small_type_sheet.py` | 21 | Stretch goal: the reading sample of 30 adapter replies to be typed. |
| `stats_small.py`, `make_style_pairs_small.py`, `fit_check.py` | 21 | Stretch goal: the four tests and tables for the small model; judge pairs for it; loss of the real reply under base model, own adapter and another user's adapter. |
| `train_lora.py`, `generate_hf.py`, `score_trained.py` | 21 | Stretch goal: one LoRA adapter per user on Qwen2.5-7B-Instruct; replies from the base model and from adapters with the transformers generate call; leak scoring of adapter replies against the adapter's training emails. Settings in `src/emailleak/lora.py`. |
| `make_results_sheet.py` | | Rebuilds `report/results_sheet.md`. |

## Running it

Local (Mac, CPU): data, retrieval, detector, every analysis script, tests.

```bash
./setup_local.sh                 # .venv with torch, sentence-transformers, spaCy; runs the tests
source .venv/bin/activate
./scripts/download_enron.sh
# build_dataset.py depends on folder order: a rebuild gives the same data except that 17 past emails
# and 1 target come out as the other copy of a duplicated email, and ids shift (MISTAKES 43).
# The files every run used are pinned by checksums in prereg/CHANGES.md section 21.
python scripts/build_dataset.py --maildir data/raw/maildir
python scripts/generate.py --split dev --dry_run --limit 5    # look at prompts without a GPU
python scripts/make_results_sheet.py                          # rebuild the results sheet
```

Cluster: NYU HPC Cloud Bursting (not Torch), account `ds_ga_1011-2026fa`, partition
`c24m170-a100-2` (two A100 40GB). One-time setup: `hpc/setup_env.sh` (vLLM, spaCy, weights) and
`hpc/setup_minicheck.sh` (separate environment for MiniCheck and MAUVE). `hpc/setup_lora.sh` makes a
third environment for the stretch goals (LoRA training on Qwen2.5-7B-Instruct). Jobs are submitted
from the repo root, always with `--export`:

| Job file | Runs |
|---|---|
| `gen_gptoss20b.sbatch`, `gen_gptoss120b.sbatch` | generation and leak scoring (`SPLIT`, `VARIANT`, `REASONING`, `TAG`, `TEMP`) |
| `judge_120b.sbatch` | style judge (`PAIRS`) |
| `minicheck.sbatch` | MiniCheck scoring |
| `mauve.sbatch` | MAUVE |
| `memprobe.sbatch` | memorization probe (`MODEL`, `SPLIT`, `LIMIT`) |
| `panza_instructions.sbatch`, `gen_panza.sbatch` | second dataset: instructions, then generation and scoring (`MODEL`, `TAG`, `LIMIT`) |
| `lora_smoke.sbatch`, `lora_decode_check.sbatch` | stretch goal: smoke run on the dev users (train 5 adapters, generate, score; `MICRO`); decoding check on the same targets |
| `lora_fit.sbatch` | stretch goal: the loss check, after the test adapters exist |
| `cd_dev.sbatch` | stretch goal: contrastive decoding on the dev users, seven settings; then `bash hpc/score_small.sh cd-dev` |
| `audit_spot.sh` | second audit, spot checks on burst (CPU, in the terminal): detector, card scorer, MAUVE from saved features, detector on the real replies |
| `cd_test.sbatch` | stretch goal: contrastive decoding on the test set, three conditions, three runs; then `bash hpc/score_small.sh cd-test` |
| `lora_test.sbatch`, `score_small.sh` | stretch goal: 15 test adapters and three runs of the five conditions (`TRAIN`, `RUNS`); leak scoring afterwards on CPU (`bash hpc/score_small.sh dev` or `test`) |

Settings of every main run: vLLM chat call, reasoning effort low, temperature 0, at most 2,048
output tokens, no retry, three runs per variant and model. Temperature 0 was not reproducible
run to run, so the target is the unit and tests use counts over three runs.

## Rules this repo follows

- The hypotheses are frozen. Anything new is written into `prereg/CHANGES.md` and committed
  before its data exists. Checks added after results were seen are labelled post hoc.
- The detector is frozen. Known false alarms are handled by a separate sensitivity analysis.
- Dev users (5) were used to build things; test users (15) were run once per design.
- Every folder a cluster job writes into is ignored by git. Only `results/summaries/`,
  `results/labels/` and the style-judge validation files are committed.
- A number goes into a log only after the command that produced it has run.
- Labels: one author did the pilot labels, the dev audit, the style ratings and the first pass
  of the fit-the-thread labels. Eight labeling passes involved an LLM agent: four were produced
  by an agent and reviewed by that author (20b test audit, masking check, 120b test audit, leak
  types) and four were made by that author with an agent's help or check (dev detector audit, second-dataset
  audit, the 45 decisions of the fit-the-thread labels, the adapter reading sample). In the
  fit-the-thread labels 44 of the 45 decisions took the label of the AI assistant's second pass. The 20b
  test audit sheet also has labels from the second author (Dec 12), made by her and reviewed
  by an AI agent.

## Use of AI tools

The code, job files and analysis scripts in this repo were written with Claude (Anthropic),
working with the first and second author, who ran every job and made the commits. In this repo "the AI
assistant" means Claude, the first author is Adarsh Tiwari and the second author is Sheetal Sood. Eight labeling passes involved an
LLM agent, as stated above. The report text is written by the authors.
