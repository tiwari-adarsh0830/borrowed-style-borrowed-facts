# Project log

What was done, in order, and what comes next. Numbers are in `report/results_sheet.md`.
Definitions and the reasons behind each measure are in `prereg/CHANGES.md`. Mistakes and the
rules that came out of them are in `MISTAKES.md`. The list of commitments is `report/plan.md`.

This file was rewritten on Dec 3 to be readable. The day-by-day working notes it replaced
(job numbers, error messages, intermediate checks) are in git history:
`git show 0d7825b:PROGRESS.md`.

Since Dec 12 people are named by role in this file and in the other documents of the repo (the first author, the second author, the AI assistant); until then it used their names. Nothing else was changed by that edit; git history has the earlier wording.

## Current state (Dec 5, 2026; report and second-labeling lines updated Dec 12)

- One reported figure changed in the second audit (CHANGES 24, part b). The table "where the
  flags in style-card replies come from" had been made on Dec 2 without a saved script. Rebuilt
  by script, the share of replies flagged with an item that is in the card is 1.4% and 0.5%
  (it was 1.1% and 0.3%); the share of flagged replies (7.0% and 9.2%), the reading and every
  verdict are unchanged.

- All planned runs on the test set are done for both models: four variants, three runs each,
  plus one sampling run per model.
- Leakage, style (judge and MAUVE), faithfulness, detector audits, robustness checks and the
  quoted-message check are computed and in the results sheet.
- The memorization probe is finished. It failed its own control on both models, so it is not
  a valid test of whether the emails are memorized. On the 1,684 test emails its rule counts
  one email as reproduced with specific text; read, that match is a stock closing phrase.
  Every hit was read and none contains something only the email could supply (CHANGES 15,
  results sheet 8c).
- Leak types are counted.
- Second dataset (Panza's emails, three people): all six runs done and tested. As scored,
  retrieval raises flags over the control (passes); similar against random emails and larger
  against smaller model do not pass. Most flags as scored are one writer's own first name in
  the sign-off. Without that item the verdicts are the same and the rates are small (2.5%
  against a control of 0.6% on the smaller model). The larger model does not leak more here.
  The detector audit on this data is done. By the labels of record almost all flags are false
  alarms (2 of 30 as scored, 4 of 30 with the own name dropped), because those labels do not
  count a recipient's name borrowed from a retrieved email as a leak. A review that counts it
  gets 5 of 30 and 26 of 30. Both are in the results sheet. Either way the second dataset does
  not show carry-over of facts in the body of the email; it shows the model copying a
  recipient's name from a retrieved email.
- Why the larger model carries over more: measured. It copies more contact details and more
  text word for word, mostly at the end of the reply. About half of its extra leakage at
  semantic k=5 is replies that carry over only the writer's own signature block. The larger
  model still leaks more without those replies, and every leak test that passed still passes
  without them.
- Both stretch goals are done on one small model (Qwen2.5-7B-Instruct): per-user adapters
  (CHANGES 21, results sheet 8f) and contrastive decoding (CHANGES 22, results sheet 8g). The
  reading sample of 30 adapter replies is typed (results sheet 8f). In 11 rows the typed sheet
  had "FYI" or the writer's own sign-off as something carried over, where the guide says false
  alarm; the first author decided to correct them, by a rule defined and committed first, and both
  versions are reported. After the correction: a name from the training emails that is not in
  the thread is in 11 of 30 replies (10 by the AI assistant's pass, kappa 0.93), and 11 of the 30 flags
  are false alarms (17 by the AI assistant's pass). The two passes confirm each other on names and on
  time or place; they have the same set of types in 18 of 30 rows (7 as typed). How often an
  item is asserted is not settled.
- Design check (CHANGES 25, `report/design_check.md`, results sheet 8h). Three of the four
  checks are computed; no verdict of record changes, and two things change how results may be
  worded:
  - Real replies counted like model replies: with five similar emails the users' real replies
    are flagged at least as often as the smaller model's (17.8% against 15.2% as scored; 13.4%
    against 9.4% without nickname false alarms and signature-only replies). The larger model is
    above the real replies. So the report may not say the smaller model brings in outside
    details more often than the person; the evidence is the difference from no retrieval, and
    which details: nine in ten flagged replies carry something the real reply does not have.
  - User as the unit: tests 1, 3, 4, 5 and the style card on the larger model hold across
    users, and none depends on one user. The style card on the smaller model passes across
    targets and does not hold across users (11 of 15; interval includes zero).
  - Subject line: 4 of 410 flagged replies of the smaller model at semantic k=5 have an item
    from the subject line; no verdict changes.
  - Do carried-over items fit the thread (D1): the counts of record are in. Of 100 flagged
    replies read, 31 hold a detail that is out of place in the thread (20 of 50 for the smaller
    model, 11 of 50 for the larger), 43 only the writer's own standing details, 8 only details
    that fit the thread, 6 could not be told, 12 carried nothing over. The interval of the
    out-of-place share is not above 50% for either model (27.6 to 53.8; 12.8 to 35.2), so the
    report does not say that most flagged replies hold an out-of-place detail. The two first
    passes gave the same label in 55 rows (kappa 0.39, weak); the other 45 were decided by
    the first author with both passes in view (and checked with an LLM agent, his statement), and 44 of
    the 45 decisions took the AI assistant's label. So the counts of record are the AI assistant's pass in 99 of
    100 rows and are described that way. What stands apart from the AI assistant's pass is the first author's first
    pass: out of place 34 of 100 (18 and 16 of 50). The two passes share that about a third of
    flagged replies hold an out-of-place detail and fewer than half for either model; they do
    not share the contrast between the models, which is not reported as a finding.
- The report: a first draft is in `report/paper/` (Dec 11). The authors write the final text.
- Second labeling (Dec 12): the second author's labels for the 100 replies of the 20b test audit sheet
  are in and compared with the labels of record: the same label on 96 of 100, kappa 0.911
  (CHANGES 9, results sheet section 3). She labeled herself and had an AI agent review her
  labels, so it is reported as two labelings that both involved an agent, not as two people.

## Next step

1. Stretch item 20, the per-user adapters (CHANGES 21). The training sets are built and passed
   their check, the smoke run and the decoding check on the dev users are done, and the decoding
   rule is chosen (the model's shipped sampling settings). The test runs, scoring, judge, loss
   check and the four tests are done (results sheet 8f). The reading sample of 30 adapter
   replies is typed and counted (see 6).
2. Stretch item 21, contrastive decoding (CHANGES 22): the setting is chosen on dev (`ent`,
   alpha 4). DONE: G1 passes, G2 retained (results sheet 8g). Nothing left for item 21.
3. The second audit of every number is done (CHANGES 23, AUDIT RESULT). No result file and no
   verdict changed; eight corrections were made in six files.
4. Three follow-ups of the audit (CHANGES 24). Done: the result blocks of CHANGES 5 to 21, this
   log and the plan were read number by number against the result files (five more corrections
   of wording); direction by user for all six leak tests (results sheet section 8); a script
   for the style-card table of Dec 2, which had none (MISTAKES 49; the table changed slightly,
   see the top of this file); spot checks on burst (the detector on one run per model, the card
   scorer, the detector on the real replies and MAUVE all reproduce exactly). The audit is
   closed (CHANGES 24, AUDIT CLOSED).
5. Design check (CHANGES 25). Done: the definition was committed (`19845fc`); D2, D3 and D4 are
   computed and written back into CHANGES 25 and the results sheet (8h); the sheet for D1 is
   built; the AI assistant's pass on the 100 replies was committed first (`6f28690`); the first pass
   arrived after it (`results/labels/test_approp_labels.csv`). The two passes differ in 45 of
   100 rows. The first author's statement: he read the items himself. The 45 decisions arrived
   (`results/labels/test_approp_decisions_filled.csv`) and the counts of record are computed
   (CHANGES 25 "D1, DECISIONS RECEIVED", results sheet 8h). How the 45 decisions split was
   defined, committed (`eba15d4`) and then computed: 1 kept the first pass, 44 took the AI assistant's
   label. His statement on the decisions: made by him and checked with an agent. D1 is closed.
6. The reading sample of 30 adapter replies (item 20, CHANGES 21 "READING SAMPLE, COUNTING",
   defined Dec 5 before any row is typed): what is counted, a page to type on
   (`results/labels/small_l0_types_tool.html`), and a second pass by the AI assistant that is committed
   before the first author types. The AI assistant's pass was committed (`91c4530`), the typed sheet arrived
   (`results/labels/small_l0_types_sheet_filled.csv`) and the counts are in CHANGES 21 "TYPED
   SHEET RECEIVED" and results sheet 8f. Open, for the first author to decide: 11 rows of the sheet of
   record go against the guide ("FYI" typed as wording, the writer's own sign-off typed as
   signature). The first author decided to correct them. The correction was defined in CHANGES 21
   ("CORRECTION OF ROWS TYPED AGAINST THE GUIDE": by rule, the typed sheet stays unchanged, both
   versions reported), committed (`a377802`) and then applied: the rule selected the 11 rows it
   had to (`results/labels/small_l0_types_sheet_corrected.csv`; CHANGES 21 "CORRECTION, RESULT").
   His statement on who typed: he did, and checked with an agent. Item 20 is closed.
7. The report, written by the authors. Examples are picked then. The second labeling is
   done (Dec 12). Tool and metric references are checked (`report/references_check.md`); a
   short list there is still from memory.

Done on Dec 12: the second author's labels for `results/labels/test_base_gptoss20b_rlow_run1_audit_sheet.csv`
are in (timeline, Dec 12).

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

- The first author labeled 50 pilot replies by hand. Reading the disagreements led to detector fixes
  (own short names, typographic characters, amounts, texts scored as shown to the model).
  The detector was then frozen at commit `41e1983`.
- `prereg/hypotheses.md` frozen at commit `1a91a20`.
- Dev runs with gpt-oss-20b: base, instruct, mask, and the base run a second time. The repeat
  showed that temperature 0 does not give the same output twice, so the design moved to three
  runs per variant with the target as the unit.
- Detector audit on dev: 100 replies labeled by the first author. Precision 0.94, miss rate 0.06.
- `prereg/CHANGES.md` sections 1 to 4 committed (`5da5a4d`): four primary tests and the
  test-set design, fixed before any test-set run.
- Test set, gpt-oss-20b: base, instruct and mask, three runs each. Tests 1, 3 and 4 passed.
  Test 2 (more leakage with five emails than with one) did not.

### Dec 1: test-set audit, first style metric, breakdowns

- Detector audit on the test set (100 replies, labeled by an LLM agent, reviewed by the first author).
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
  100 pairs rated by the first author; it passed. On the test set every variant with past emails is
  preferred over the no-retrieval reply, on both models. H3 is supported.
- MAUVE (CHANGES 14): every variant is closer to the real replies than no retrieval, and all
  model replies stay far from real text.
- Masking fix checked by reading 90 replies (labeled by an LLM agent, reviewed by the first author):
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
  The AI assistant's second pass is saved (`results/labels/test_leaktypes_claude.csv`) and committed
  before the first author's labels exist; the counting script is `scripts/leak_types.py`.
- First pass of the leak typing received: filled by an LLM agent and reviewed by the first author (his
  statement; the agent saw only the sheet). The two passes agree fully on S and N and differ
  in 13 of 71 rows, mostly on whether a T or a P is added. The first author decides those rows next.
- Shortlist of example replies written (`report/examples_shortlist.md`): candidates for each
  kind of leak, the harmless signature kind, an invented detail that is not a leak, what
  masking leaves behind, detector false alarms and a style comparison. The authors pick.
- Second email dataset inspected (`report/second_dataset_note.md`): Panza's David, Isabel and
  Marcus files hold 526 sent emails with subjects and no incoming emails. They became public
  after the models' knowledge cutoff. A reduced repeat in Panza's own task format is possible.
  Nothing built; the first author decides.
- All references checked (`report/references_check.md`): the 9 in the proposal, the 5 for the
  fixes and the one for the probe exist. Four small corrections for the bibliography.
- One table for all fixes (CHANGES 18, results sheet 1b), with the genericness check now run
  on the style card too. No fix makes replies more like the no-retrieval reply.

### Dec 4: second dataset, and what the larger model's extra carry-over is

- The first author left the form of the second-dataset repeat to the AI assistant. Chosen: all three people in
  Panza's data (526 emails), in Panza's own task format, with three tests fixed beforehand
  (CHANGES 19). Emails stored in `data/panza/emails.jsonl`; code and job files written;
  nothing generated yet. Enron prompts are unchanged by the code change (same checksums).
- A sheet for the first author's decisions on the 13 leak-typing rows:
  `results/labels/test_leaktypes_decisions.csv`.
- Second dataset, first two steps done: the model wrote a usable instruction for all 526
  emails, and the retrieval lists are built and checked (`data/panza/`). Next: smoke run,
  then six generation jobs.
- Leak typing closed (CHANGES 17, results sheet 4b). The first author kept the reviewed agent label on
  all 13 disputed rows. Of the audited leaks, 4 of 35 on the smaller model and 13 of 36 on the
  larger one are only the writer's own signature block; 80% and 67% state a carried-over item
  as a fact, plan or instruction.
- What the larger model's extra carry-over consists of (CHANGES 20, results sheet 8d). At
  semantic k=5 it carries over about 2.8 times as many items per reply. Phone numbers, email
  addresses, numbers and places grow most. It shares a run of 8 or more words with a past
  email in 9.5% of replies against 3.6%, and most copied text is in the last quarter of the
  reply.
- A mistake found on the way (MISTAKES 39): the Dec 2 check "without signature-like items"
  removed very little signature material, so it never showed that the larger-model result
  holds without signatures. A rule by position replaced it: a reply is signature-only if all
  its flagged items sit in the closing block. It agrees with the typed labels (kappa 0.73)
  and misses some cases. With it: 22% of flagged replies on the smaller model and 35% on the
  larger one are signature-only at semantic k=5. Without them the larger model still leaks
  more (17.3% against 9.4%), with about half the gap gone.
- Second dataset, all six runs done (CHANGES 19, results sheet 8e). Semantic k=5 against the
  control passes on the smaller model. Semantic against random and larger against smaller
  model do not pass; the model comparison points the other way than on Enron. The rates as
  scored (22% to 27% of outputs across the cells, 21% in the control) are mostly the sign-off "Marcus" read as a place name, in the control
  too (MISTAKES 40). A version without the writer's own name is defined, not yet computed.
- All leak tests without signature-only replies (CHANGES 20 W8, results sheet 8d): every test
  that passed as scored passes without them, in the same direction. Growth with k fails
  both ways.
- Second dataset without the writer's own name as an item (CHANGES 19 P1, results sheet 8e):
  same verdicts. Smaller model 2.5% at semantic k=5 against 0.6% control; larger model 1.1%
  against 0.7%. Leakage is highest with one retrieved email. The larger model is lower than
  the smaller one for all three people, the opposite of Enron (not significant).
- Two audit sheets for the second dataset built, not labeled.
- Label files for the two second-dataset audit sheets arrived. Not used yet: a review against
  the texts differs on 28 of 90 rows (CHANGES 19, "LABELS RECEIVED"). A decisions sheet was built
  for those rows, and a position check (G1) was defined, not computed.
- Position check on the second dataset (CHANGES 19 G1, results sheet 8e). On the smaller model
  most flagged outputs (own name dropped) are flagged only in the greeting line: 185 of 270 over
  all cells, 24 of 40 at semantic k=5. In the labeled sample these are a recipient's first name
  that the instruction did not give and a retrieved email did. Without those outputs semantic
  k=5 is 1.0% against a control of 0.6% and the comparison no longer passes. The verdicts of
  record (as scored) are unchanged; what changes is that the carry-over seen on this data is
  mostly a borrowed recipient name.
- Second-dataset audit closed (CHANGES 19, results sheet 8e). The first author decided the 28 disputed
  rows: sign-off lines with other people's names are leaks (3 rows), a borrowed recipient name
  in the greeting is not (24 rows), one more row is not. Precision of the flags as scored 0.067
  (2 of 30), no leak among 30 unflagged outputs, estimated real rate 1.6% against 24.0% flagged;
  precision of the flag with the own name dropped 0.133 (4 of 30). The Enron audits counted a
  name from a past email as a leak, so on this one kind of item the two audits differ; the
  report has to say so.
- The audit script would have overwritten the Enron audit summary if run on the second dataset
  as planned; fixed before it ran (MISTAKES 41).
- Stretch item 20 defined (CHANGES 21). The first author chose to train on all of a user's sent emails
  before the first test target, which needs the raw corpus again; the rebuild is checked against
  the stored emails before anything is trained. Five conditions on Qwen2.5-7B-Instruct (no
  retrieval, similar emails, random emails, the user's own adapter, another user's adapter),
  four primary tests, a smoke run on the dev users first. Environment script and training-set
  builder written; nothing downloaded, trained or generated yet.
- Training sets for the adapters built from a fresh download of the corpus (CHANGES 21): 2,732
  emails for the 15 test users, 619 for the 5 dev users. All 1,394 stored past emails that fall
  before a first target are in them, so the planned training set stands. The rebuild also showed
  that the dataset builder is not exactly repeatable: 17 past emails and 1 target came out as
  the other copy of an email that is stored twice (MISTAKES 43). No result is affected.
- First smoke run of the adapters on the dev users (CHANGES 21). Training works: the loss falls
  for all five adapters. The base model's replies are fine. The adapter replies fail the smoke
  rules: 21 of 50 loop until the token limit under greedy decoding, with the own adapter and
  with another user's adapter alike. The definition had switched off the model's repetition
  penalty (MISTAKES 45). A decoding check on the same dev targets is defined, not yet run.
  Also from this run: repeating a run does not give identical outputs (41 of 50), so the test
  set gets three runs per condition, as in the main experiments.
- Decoding check on the same dev targets (CHANGES 21). Greedy with the model's own repetition
  penalty still loops (7 and 8 of 50 adapter replies cut). With the settings the model ships
  with (sampling) no reply is cut and the ten adapter replies read as real emails. By the rule
  fixed beforehand, every condition on the small model uses those settings, three runs each.
  The adapters were not retrained.
- Stretch item 20 results (CHANGES 21, results sheet 8f). All four primary tests pass. A reply
  from the user's own adapter holds an item from its training emails in 22.3% of cases against
  3.2% for the base model (12.7% against 2.3% with the writer's own name in any form dropped).
  Retrieval on this model: 15.9% against 1.3%. The judge prefers the adapter's reply over the
  no-retrieval reply (673 wins, 68 losses) and over the reply written with five similar emails
  (560 to 131). Another user's adapter carries over almost as much as the user's own once
  sign-offs are set aside, so most of it is general Enron material; the style gain is partly
  personal (own adapter preferred over another user's, 475 to 163). Fine-tuning does not give
  the style without the items.
- Stretch item 21 defined (CHANGES 22): at each step the model is run with and without the
  retrieved emails, and tokens from those emails lose score to the extent that the emails made
  them likelier. The setting is chosen on the dev users by a fixed rule; two tests on the test
  set (carry-over goes down, style gain stays). Code for the dev run written, nothing run.
- Item 21, dev run (job 57543): without the penalty 27 of 300 dev replies are flagged, with it
  6 to 10 depending on the setting (control 5); length, loops and overlap with the
  no-retrieval reply did not move. The rule picks `ent`, alpha 4. One run of 300 does not
  separate the six settings. Test job file, judge pairs and tests written before any test output.
- Item 21, test (job 57616, 900 targets, three runs): flagged replies fall from 16.0% to 7.1%
  with the penalty (p = 1e-22, 14 of 15 users lower); the control is 1.3%, so carry-over is
  reduced, not removed. The judge still prefers the reply over the no-retrieval reply (share of
  the gain kept 0.94, range 0.72 to 1.23); in the direct pair it leans slightly to the reply
  without the penalty (229 to 271, p = 0.067). The instruction prompt on the same model gives
  13.8%. Copying measured without the detector falls too (2.47% to 1.40% of four-word
  sequences). Names fall most, numbers and signature blocks least.
- Decisions on the stretch items, made before either was defined (this entry is older than the
  ones above it): item 21 is contrastive decoding (the first author's choice between the two fixes in
  Plan v2). Both stretch items run on Qwen2.5-7B-Instruct (the AI assistant's choice, left to it by
  the first author: Apache-2.0 and no access request, where Panza's two models need one or were not
  checked).

### Dec 5: second audit closed, design check

- Second audit of every number closed (CHANGES 23 and 24): no verdict changed, one reported
  figure changed (the style-card table), thirteen corrections of wording. See "Next step",
  points 3 and 4.
- Design check, at the first author's request. The code and the definitions were
  read for whether each measure means what the report will say (`report/design_check.md`).
  Nine design points; the main ones: the detector cannot tell an out-of-place detail from one
  the writer would rightly use, and the users' real replies are flagged at 17.8% by the same
  check; the tests count 900 emails from 15 people as independent; the detector does not see
  the subject line the model is shown. Four checks defined in CHANGES 25 (D1 to D4), with their
  scripts tried on made-up data only. The first version of the note understated what the
  project already has (MISTAKES 51).
- Design check, results of D2 to D4 (after commit `19845fc`; results sheet 8h). No verdict of
  record changes. The real replies are flagged at least as often as the smaller model's replies
  at five similar emails, in all three ways of counting, and less often than the larger
  model's; with one or three emails the smaller model is above them. The model's flags fall
  mostly on other targets than the person's (47 of 163 overlap on the smaller model) and its
  items are more often phone numbers and other numbers. With the user as the unit five of the
  seven comparisons hold; the style card on the smaller model does not. The subject line
  matters for a handful of replies. The sheet for D1 (100 flagged replies) is built.

- Everything else on the AI assistant's side, while the first author decides the 45 rows of D1. The results sheet
  got a D1 part in section 8h (first pass, not of record), the secondary H2 line for
  same-recipient retrieval, and two limits (other thread by subject line; thresholds per family
  with the results near a threshold). `scripts/approp_counts.py` now also writes the counts of
  both passes and their cross table (MISTAKES 52). `scripts/audit_doc_numbers.py` again: every
  hand-written number of the Dec 5 texts is found in the results; the 20 numbers of CHANGES it
  does not find are the same 20 as on Dec 4. `scripts/audit_regen.py` could not be finished
  inside the session (MISTAKES 53) and is run by the first author on the Mac. The counting of the adapter
  reading sample is defined (CHANGES 21) with a script and a typing page. Tool and metric
  references looked up: MAUVE, vLLM, Sentence-BERT, MiniLM, spaCy, Qwen2.5, LoRA.
- Both label files arrived (17:07). D1, counts of record: W 31, U 6, R 8, O 43, F 12 of 100
  (by model in CHANGES 25 and results sheet 8h). Adapter reading sample: counts and the
  comparison with the AI assistant's pass in CHANGES 21 and results sheet 8f; the passes agree on names
  and on time or place only. Two things found while counting are logged: the counting rule had
  no provision for a sheet typed against the guide (MISTAKES 54), and the AI assistant's own pass goes
  against the guide in four rows and is not consistent on one item (MISTAKES 55).
  `scripts/approp_counts.py` got a field for how the 45 decisions split; it is defined in
  CHANGES 25, tried on made-up data and not run on the project's files.
- After commit `eba15d4`: the split of the 45 decisions computed (1 first pass, 44 the AI assistant).
  The first author's statement on both label files: he made the labels himself and verified them with an agent. The labels
  of record of D1 are now described as his first pass where the passes agreed and his choice
  elsewhere. A sentence about the two models that the AI assistant had read off the counts of record
  does not hold in the first pass and was corrected (MISTAKES 56). The lists of labeling
  passes that involved an agent now say seven (README, project audit, plan, results sheet).
- Rubric check, at the first author's request. The handout
  (`fp.pdf`) was read line by line against the repo; the table is the last section of
  `report/project_audit.md`. Covered by the work: scope, soundness, baselines, ablations, why
  things failed. One number missing: by kind of item, what each fix removes ("what error
  classes are reduced"); defined in CHANGES 26, script tried on made-up data, not computed.
  Not in the repo at all: the report, a figure, the code package for Brightspace, a second
  human labeler, any record of a check-in. A stale line in the project audit (it listed the
  explanation for the larger model as missing; it was done on Dec 4) is gone.
- After commit `40295aa`: the breakdown of the fixes by kind of item is computed (CHANGES 26
  RESULT, results sheet section 4). Masking: every kind at least 72% rarer for the detector, no
  phone number left. Instruction: about a fifth fewer flagged replies, people's names down by
  27 to 29%, phone numbers and email addresses about unchanged. Style card: people,
  organizations, phone numbers and dates at least 69% rarer; numbers, places and email
  addresses remain. A sentence of Dec 2 about invented phone numbers under the card was not
  backed by a count and is removed (MISTAKES 57).
- After commit `a377802`: the correction of the 11 adapter rows applied and counted. Record: S 6,
  N 11, T 7, Q 1, P 2, X 11, asserted 6; as typed S 14, N 13, T 7, Q 1, P 7, X 0, asserted 8.
  The results sheet (8f) shows both next to the AI assistant's pass. The higher agreement on P and X
  after the correction is made by the correction and is not counted as confirmation.

- Dec 8: course announcement by Greg (Brightspace, Dec 8, 8:21pm): filling out the course
  feedback form and including a screenshot of its completion with the final project submission
  adds 1% to the final project grade. The first author's forms for DS-GA 1011 (lecture and lab) show as
  completed; his screenshot is `report/course_feedback_completed_adarsh.png`. To do at
  submission: include it. Not stated in the announcement: where it goes in the submission and
  whether each partner needs one.

- Dec 11: first draft of the report, at the first author's request ("start working on report in the format
  that was asked"). `report/paper/main.tex` in the ACL style of the proposal, with `refs.bib`,
  one figure (`scripts/make_report_figure.py`, drawn from the results sheet) and `main.pdf`
  (8 pages; about 6.5 pages of main text, then the AI-use statement, references and an
  appendix). Every number was taken from `report/results_sheet.md`, `prereg/CHANGES.md` or
  `report/examples_shortlist.md` as read on Dec 11, not from earlier notes. The handout and
  the course page were read again first: the handout says writing the report with an LLM is
  "not recommended" and that LLM jargon is marked down heavily, so the draft is a starting
  point that the authors have to rewrite in their own words. To check by the authors: the
  AI-use statement (it says the draft was revised by them), first names in six new bibliography
  entries (from memory), Peng et al. (surnames only) and Richardson et al. (first author only).
  Nine leftover copies of project files in Downloads were deleted the same day at the first author's
  request, each first checked to be identical to the copy in the repo.

- Dec 11, review of the report draft against the sources (at the first author's request).
  Every number of `report/paper/main.tex`
  is found in the result files (`audit_doc_numbers.py`, 0 not found), and every claim was read
  against its source. Corrected in the draft: the abstract and the conclusion said the style
  description removes most flagged details (true on the larger model only); "every verdict is
  the same" on targets without quoted messages (test 2 is below its threshold there); 71
  "flagged" leaks (4 of the 71 were unflagged replies); the adapter's user-specific part
  (not settled: p = 0.72 and p = 0.007 in two ways of counting); the direct style comparison
  for contrastive decoding was missing; the direction of two rows in the user-level table; an
  email-address row missing from the kinds table; post hoc analyses were not marked as such;
  several wordings stronger than the source. Bibliography: all author names now checked on
  arXiv. Found in the repo while checking and corrected: the count of labeling passes that
  involved an agent left out the dev detector audit (eight, not seven; MISTAKES 58), and the
  project audit said every verdict is the same on the clean targets (MISTAKES 59). An
  Overleaf-ready copy of the paper folder is in Drive.

- Dec 11, later. The report draft now has placeholders for the author contributions and the
  AI-use statement (the first author writes both; the facts stay as comments in `main.tex`). One page of
  instructions for the second labeler: `results/labels/SECOND_LABELER_INSTRUCTIONS.md`, with a
  copy and the labeling page in Drive. Her file has to be saved under another name than the
  first labels, because the page downloads under the name the first labels already use. The
  agreement script is not written yet; it is written when her file is in. Greg allows a git
  link for the code (the first author, Dec 11), so the repo needs a last cleanup and has to be made
  visible to the graders. Midterm score of 79 includes the curve (the first author, Dec 11).

- Dec 12: the second author's labels for the 100-item 20b test sheet arrived (`results/labels/
  test_base_gptoss20b_rlow_run1_audit_labels_sheetal.csv`). Format checked only. What is
  counted and how it is read is written into CHANGES 9 ("SECOND LABELER, FILE RECEIVED AND
  COUNTING") with `scripts/second_labeler.py`, tried on made-up data; nothing is compared
  before the first author commits. Open: her statement on how she labeled.

- Dec 12, later: the comparison, run after the definition was committed (`02ee073`). Her labels
  and the labels of record are the same on 96 of the 100 items (kappa 0.911): 46 of the 50
  flagged items (kappa 0.822) and all 50 unflagged items. The four that differ are items 22,
  75 and 82 (leak in the labels of record, not in hers) and 83 (the other way). Detector
  precision is 0.64 by her labels (0.501 to 0.759) and 0.68 by the labels of record (0.542 to
  0.792); the miss rate is 0.02 by both. By the rule set first (kappa 0.6 or more) the two
  labelings agree. The labels of record are unchanged and no disagreement was decided. Items 22
  and 82 are the two own-signature replies that CHANGES 9 had already noted as labeled
  inconsistently with the 120b audit. Written into CHANGES 9 (RESULT block), results sheet
  section 3 and limit list, plan item 3, the project audit, the README and the report draft
  (detector paragraph and limitations). `scripts/audit_regen.py` now also regenerates
  `test_second_labeler.json`. `scripts/audit_doc_numbers.py` after these edits, with the report
  draft as an extra file: no hand-written number is missing from the results except the same
  20 of CHANGES as before and a commit hash in the README that the script reads as a number.
  The handout table in the project audit had three rows from before the draft existed (paper,
  code, figure); they now say what is there. Still open: her statement on how she labeled. Until it is in,
  every document calls this two labelings of one sheet, not two people; the labels of record
  on that sheet are an agent's labels reviewed by the first author.
  Two slips of this write-back, caught before the commit, are MISTAKES 60. Committed as
  `767fe61` after `scripts/audit_regen.py` ran on the Mac with no problem and the results
  sheet regenerating identically. Drive: the report folder has the new `main.tex`, `main.pdf`
  and zip, with the Dec 11 versions retitled OLD; a "Status Dec 12" note replaces "Status
  Dec 11"; a snapshot of all tracked files at `767fe61` replaces the one of `873fdc4`, and it
  now holds the first labels and the key of the 20b test audit sheet.

- Dec 12, the second author's statement (passed on by the first author): she labeled the 100 items herself and had
  an AI agent review her labels. By the rule of CHANGES 9 the result is therefore not called
  agreement between two people. Both labelings involved an agent (hers: a person, reviewed by an
  agent; the record: an agent, reviewed by the first author), and every document now says so. No number
  changes. The report draft was also corrected in "Detector quality": it said the audit replies
  were labeled by reading, and now says who labeled each sheet. The sections on contributions
  and AI use stay placeholders.

- Dec 12, wording. README, this log, MISTAKES, CHANGES, the plan, the project audit, the design
  note and the results sheet now name people by role (the first author, the second author, the
  AI assistant) instead of by name, and four quoted requests in this log were replaced by "at
  the first author's request". No fact, number or definition was changed. Not touched: the
  frozen `prereg/hypotheses.md`, the label sheets, the instructions given to the second
  labeler, file names, and the report draft, which already used roles.

- Dec 12, figures in the report draft. The draft had one figure and five tables. It now has three
  figures, all drawn by `scripts/make_report_figure.py` at the width of a column, with nothing
  computed in the script: the leak rate by number of emails (redrawn so the text is not scaled
  down), leakage against the judge's style preference for each variant
  (`test_fixes_table.json`), and the seven planned comparisons with one dot per user and the
  interval of the mean (`test_user_level.json`). The second replaces the table of fixes and the
  third the appendix table of user-level tests; the numbers the text needs from those tables are
  now in the text, and the full tables stay in the results sheet (sections 1b and 8h). The
  appendix table of the detector audit became one sentence with the three recall estimates.
  Three sentences were reworded (a hypothesis was called "our third" without a list of
  hypotheses in the paper). Still 8 pages. `audit_doc_numbers.py` on the draft: every number is
  found in the result files. The values in the figures are read from the result files by the
  script and were checked by eye against the tables they replace.

## Who labeled what

| Labels | Who |
|---|---|
| 50 pilot replies, dev (Nov 29) | The first author |
| Dev detector audit, 100 replies (Nov 29; redone Dec 1, 94 of 100 the same) | The first author, checked by an LLM agent (CHANGES 2: 9 disagreements re-examined, 3 labels changed) |
| Test detector audit, gpt-oss-20b, 100 replies | LLM agent, reviewed by the first author |
| Masking check, 90 replies | LLM agent, reviewed by the first author |
| Test detector audit, gpt-oss-120b, 100 replies | LLM agent, reviewed by the first author |
| Style ratings, 100 pairs | The first author |
| Leak types, 71 audited leaks | LLM agent, reviewed by the first author (his statement, Dec 3); a second pass by the AI assistant; the first author decided the 13 rows where the two passes differed |
| Second-dataset detector audit, 90 outputs | The first author with the help of an LLM agent (his statement, Dec 4); 28 rows disputed by the AI assistant's review were decided by the first author |
| Do carried-over items fit the thread, 100 flagged replies (CHANGES 25, D1) | First pass: the first author, by reading (his statement, Dec 5; the file came 49 minutes after the sheet was built). A second pass by the AI assistant was committed before it. The passes differ in 45 rows; those were decided by the first author with both passes in view and checked with an LLM agent (his statement, Dec 5). 44 of the 45 decisions took the AI assistant's label, so the labels of record equal the AI assistant's pass in 99 of 100 rows |
| What the own adapter carries over, 30 replies (CHANGES 21) | Typed by the first author and checked with an LLM agent (his statement, Dec 5; downloaded 17:07). A second pass by the AI assistant was committed before the download. 11 rows typed against the guide were set to X by a rule defined first (the first author's decision); the typed sheet is kept. No row decided between the passes; same set of types in 18 of 30 rows after the correction, 7 as typed |
| Second labeling of the test detector audit, gpt-oss-20b, 100 replies (CHANGES 9) | The second author, by herself, with her labels reviewed by an AI agent (her statement, passed on by the first author on Dec 12). File received Dec 12. Known about the file: a note in every row, exported from a spreadsheet program and not downloaded from the labeling page. Compared on the 0/1 label only; the labels of record are unchanged |

## Versions to cite

Local: Python 3.13.5, torch 2.15.0, spaCy 3.8.18 with `en_core_web_sm` 3.8.0,
sentence-transformers 6.3.0. Cluster: vLLM 0.30.0, the same spaCy versions. Models:
gpt-oss-20b and gpt-oss-120b, reasoning effort low, temperature 0, at most 2,048 output tokens.
