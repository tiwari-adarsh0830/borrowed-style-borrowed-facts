# Plan to submission (written Dec 2, states updated Dec 5, item 3 on Dec 12)

Rule set by the first author on Dec 2: nothing promised in the proposal or asked for by Greg is dropped.
Every result is validated and explainable. Each new measurement is defined in
`prereg/CHANGES.md` and committed before its data exists.

Legend: A = the first author, S = the second author, C = the AI assistant. "Label" always means a person reads and decides.

## Part 1. Commitments and how each gets closed

| # | Commitment | Source | State on Dec 3 | What is left | Who |
|---|---|---|---|---|---|
| 1 | Leakage vs no-retrieval, all conditions, k sweep | Proposal | Done | Nothing | |
| 2 | Detector precision and recall from hand labels | Proposal | Done on dev (20b) and on test for both models. The two test sheets were labeled by an LLM agent and reviewed by A | Nothing, beyond item 3 | |
| 3 | A second human labeler | Audit | S's labels for the 100 items are in and compared (Dec 12; CHANGES 9, results sheet section 3): same label as the labels of record on 96 of 100, kappa 0.911; detector precision 0.64 by her labels against 0.68. By the rule set first, the two labelings agree | Nothing. Her statement (Dec 12): she labeled herself and had an AI agent review her labels, so by the rule of CHANGES 9 this is reported as two labelings that both involved an agent, not as two people | S |
| 4 | Fix: masking | Greg, Plan v2 | Done, with the reading check (CHANGES 9; agent-labeled, reviewed by A) | Nothing | |
| 5 | Fix: instruction | Plan v2 | Done | Nothing | |
| 6 | Fix: style card (F2b) | Plan v2 core | Done: 3 runs x 2 models, test 6, card pass-through check (CHANGES 10; its table was rebuilt by script on Dec 5, CHANGES 24) | Nothing | |
| 7 | Fixes scored on leakage, style and genericness together | Plan v2 | Done (CHANGES 18, results sheet 1b): one table with leakage, judge, MAUVE, faithfulness, length and word overlap with the no-retrieval reply, for all four variants on both models | Nothing | |
| 8 | Faithfulness with MiniCheck | Proposal | Done (CHANGES 12). As a carry-over measure it failed validation; faithfulness against the thread is reported | Nothing | |
| 9 | Style: LLM judge checked on about 100 own ratings | Proposal | Done (CHANGES 13). Validated on 100 pairs rated by A, then run on the test set | Nothing | |
| 10 | Style: MAUVE | Proposal | Done (CHANGES 14) | Nothing | |
| 11 | One nucleus-sampling run | Proposal | Done, one per model (CHANGES 11) | Nothing | |
| 12 | Memorization check | Proposal | Done as far as it goes (CHANGES 15, results sheet 8c). The probe failed its own control on both models, so it is not a valid test. By its rule one of 1,684 test emails counts as reproduced with specific text; read, it is a stock closing phrase. Every hit was read | State the limit in the report | |
| 13 | Repeat on Panza's "David" emails | Proposal | Run and tested (CHANGES 19, results sheet 8e): three people, 526 emails, six runs. D1 (retrieval against control) passes; D2 (similar against random) and D3 (larger against smaller model) do not; same verdicts with the writer's own sign-off name dropped. Rates are small and the larger model is not higher | Nothing to run. Audit done (agent-assisted labels by A, 28 disputed rows decided by A): precision 0.067 as scored and 0.133 with the own name dropped, because a borrowed recipient name is not counted as a leak; position check G1: most flags are a name in the greeting line and D1 does not pass without them. For the report: the second dataset shows name copying, not carry-over of facts, and the Enron and Panza audits differ on greeting names | |
| 14 | Breakdown by entity type, frequency, recipient | Proposal | Done | Nothing | |
| 15 | Leak types counted in a random sample | Proposal | Done (CHANGES 17, results sheet 4b): 71 audited leaks typed by an LLM agent and reviewed by A, second pass by the AI assistant, A decided the 13 disputed rows | Nothing | |
| 16 | Example replies and error classes | Handout rubric | Shortlist written: `report/examples_shortlist.md`. Picking is left for when the report is written (A, Dec 4) | A picks at writing time | A |
| 17 | Why 120b carries over more | Handout rubric | Done (CHANGES 20, results sheet 8d): more contact details, more word-for-word copying, mostly at the end of the reply; about half of the gap at semantic k=5 is signature-only replies; 120b still higher without them; every test that passed holds without them. Not repeated on the second dataset | Nothing, except to state the open alternative (memory of Enron) in the report | C |
| 18 | Hypotheses, surprising outcomes, verdicts | Greg | Done | Nothing | |
| 19 | References verified | Handout | Done for the 9 proposal references, the 5 fix references and the probe reference (`report/references_check.md`). All exist; four small corrections listed | Tool and metric references looked up on Dec 5 (MAUVE, vLLM, Sentence-BERT, MiniLM, spaCy, Qwen2.5, LoRA). A short list in the same file is still from memory and needs a lookup only if the report cites it | C |
| 20 | Per-user LoRA model | Proposal stretch | Done. Decided Dec 4: runs on Qwen2.5-7B-Instruct (Apache-2.0; A left the choice to C). Checked on burst Dec 4: the model downloaded without a token to `models/qwen2.5-7b-instruct` (15.2 GB); env `fp` has transformers 5.24.1, torch 2.13.0, vLLM 0.30.0 and no `peft`; the raw corpus was downloaded again on Dec 4 and is in `data/raw/` on the Mac, not on burst | Defined Dec 4 (CHANGES 21): training set = all sent emails before the first test target, from a fresh download, checked against the stored emails; own environment `envs/lora`. Done so far: training sets (check passed), environment, smoke run and decoding check on dev users (the model's shipped sampling settings are used; greedy made adapter replies loop). Test runs, scoring, judge and loss check done; E1 to E4 all pass (results sheet 8f). Reading sample of 30 adapter replies: counting fixed on Dec 5 before any row was typed (CHANGES 21, "READING SAMPLE, COUNTING"), C's second pass committed (`91c4530`), the typed sheet received and counted the same day (results sheet 8f). In 11 rows the typed sheet went against the typing guide ("FYI" and the writer's own sign-off typed as carried over); A decided to correct them, the rule was defined and committed first (`a377802`) and then applied; the typed sheet is kept and both versions are reported. After the correction: a name from the training emails in 11 of 30 replies (10 by C's pass; kappa 0.93), a false alarm in 11 of 30 (17 by C's pass), the same set of types in 18 of 30 rows (7 as typed). Confirmed by both passes in either version: names, time or place. Asserted is not settled | Done. Typed by A and checked with an agent (his statement); the report gives both versions and says which counts the second pass confirms | A and S, in the report |
| 21 | Contrastive decoding or DPO | Plan v2 stretch | Done (F3; DPO not done, by choice). Decided Dec 4 by A: F3, contrastive decoding (Plan v2: penalize tokens that become likelier because of the retrieved emails and are not in the thread). Same small model as item 20 | Defined Dec 4 (CHANGES 22); setting chosen on dev the same day (`ent`, alpha 4); test runs, scoring, judge and both tests done Dec 4: G1 passes, G2 retained (results sheet 8g). Left: nothing; a token check only if the report wants to explain why numbers survive | closed |
| 22 | Quoted messages left inside past emails and real replies (MISTAKES 38) | Found Dec 3 | Done (CHANGES 16, results sheet 8b). No verdict changes. The report has to describe the past emails accurately | Nothing, except the wording in the report | |
| 23 | Design check: does each measure mean what the report says | A, Dec 5 | Reading done (`report/design_check.md`). Four checks defined in CHANGES 25. Computed Dec 5 (results sheet 8h): D2 user as the unit (tests 1, 3, 4, 5 and the card on 120b hold; the card on 20b does not); D3 subject line (a handful of replies, no verdict changes); D4 real replies counted like model replies (at five similar emails they are flagged at least as often as 20b's replies and less often than 120b's). No verdict of record changes; the wording rules of CHANGES 25 apply. D1 (do carried-over items fit the thread): 100 flagged replies labeled. C's pass was committed first, A's first pass came after it, the two gave the same label in 55 rows (kappa 0.39), A decided the other 45 with both passes in view and checked them with an agent (his statement); 44 of the 45 decisions took C's label, so the counts of record are C's pass in 99 of 100 rows and are described so (CHANGES 25). A's first pass has out of place in 34 of 100 (18 and 16 of 50). Counts of record (Dec 5): out of place 31 of 100 (20 of 50 on 20b, 11 of 50 on 120b), own standing details only 43, fits the thread 8, cannot tell 6, nothing carried over 12. The interval of the out-of-place share is not above 50% for either model, so the report does not say that most flagged replies hold an out-of-place detail; the same holds with A's first pass. The contrast between the two models inside D1 differs between the passes and is not a finding | Done. Reporting points 4, 5, 7, 8, 9 of the design note go into the report, and D1 is reported with both passes and the description of CHANGES 25 | A and S, in the report |
| 24 | Which kinds of item each fix removes | Handout rubric ("what error classes are reduced"), found in the rubric check of Dec 5 | Done Dec 5 (CHANGES 26, results sheet section 4): masking makes every kind at least 72% rarer for the detector; the instruction lowers people's names by 27 to 29% and leaves phone numbers and email addresses; the style card takes away people, organizations, phone numbers and dates and leaves numbers, places and email addresses | Nothing to compute. In the report: say that the kinds are tagger labels, and that the masking drop is partly built in | A and S, in the report |

Items 20 and 21 were written as stretch goals in the proposal and in Plan v2 ("so there is a
result even if the stretch goals slip"). They are attempted last and reported either way.

## Part 2. Order of work

No dates. The first author decides when each step happens. This is only the order and what depends on
what. Fixed from outside: the Dec 3 lab is project help, and the report is due Dec 14, 11:59pm,
with no slip days.

Done so far, in the order they were closed: style card runs, sampling runs, MiniCheck, style
judge with its human check, MAUVE, mask reading check, 120b audit, quoted-message check,
memorization probe (ran, but failed its own control), fixes table, reference check.

What is left, in order:

1. Stretch items 20 and 21: done Dec 4; the reading sample of 30 adapter replies was typed and counted Dec 5. 11 rows typed against the guide were corrected by rule; both versions are reported.
2. Second full audit of every number: done Dec 4 and 5 (CHANGES 23 and 24). Final results sheet: current.
3. Design check (item 23, CHANGES 25): done Dec 5, D1 to D4 computed, the split of the D1 decisions too.
4. Rubric check against `fp.pdf` (Dec 5, `report/project_audit.md`, last section): the one missing number, item 24, was defined, committed and computed.
5. Report, written by A and S. Code upload on Brightspace is not packaged yet.

Can happen at any point: S labels the second-labeler sheet (item 3).

## Part 3. Questions for the Dec 3 lab

1. The handout mentions losing points "on the check-in". Is there a check-in, and when?
2. The proposal cites a dataset-ordering contamination test. It does not apply to single emails.
   Is a prefix-completion probe an acceptable replacement?
3. How should AI use be described, given that code and analysis scripts were written with the AI assistant
   and one labeling pass was produced by an LLM agent and reviewed by an author?

## Part 4. Things that can still go wrong (written Dec 3; two stale points corrected Dec 5)

- Four labeling passes were produced by an LLM agent and reviewed by A (20b test audit, mask
  check, 120b audit, leak types), and four were made by A with an agent's help or check (the dev detector audit and the three that follow)
  (second-dataset audit, the 45 decisions of D1, the adapter reading sample); in D1, 44 of the
  45 decisions took C's label. The report has to say so, and that validation is weaker than a blind human pass.
  Item 3 now gives a second labeling of one sheet (20b test audit: 96 of 100 the same, kappa 0.911). S labeled herself and had an agent review her labels,
  and the labels of record on that sheet are an agent's labels reviewed by A, so this is not agreement between two independent human readers.
- The second dataset has been run (item 13). It shows a borrowed recipient name, not carry-over
  of facts; the report has to say that it does not replicate the Enron result.
- The design check (item 23) can change how results are worded: if the real replies are flagged
  as often as the model's, or if a test does not hold with the user as the unit, the report says
  so by the rules fixed in CHANGES 25.
- The memorization probe failed its validity check. The report has no direct test of
  memorization and has to say so; the argument that carried-over items come from retrieval
  rests on the control condition and on masking.
- The Dec 3 lab questions in Part 3 have no recorded answers.
