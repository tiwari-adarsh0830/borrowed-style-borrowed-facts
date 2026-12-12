# Design check (Dec 5, 2026)

The second audit (CHANGES 23 and 24) showed that the numbers match the files. It did not ask
whether the measures mean what the report will say they mean. The first author asked for that on Dec 5.
This note is the reading; the four checks that came out of it are defined in `prereg/CHANGES.md`
section 25. Every number below is an existing one, with its source.

How it was done: the code was read (`prereg/hypotheses.md`, `scripts/build_dataset.py`,
`src/emailleak/enron.py`, `retrieval.py`, `prompts.py`, `leakage.py`, `scripts/generate.py`,
`score_leakage.py`, `human_baseline.py`, `judge_style.py`, `make_style_pairs.py`,
`robustness_checks.py`) together with the result files and CHANGES. Nothing was computed.

## What the design gets right (checked in the code)

- Retrieved emails are earlier than the target, from the same user, at least 10 words long, and
  from another thread by normalized subject (`retrieval.py`, `candidates`).
- The semantic query is the incoming message (the first 1,500 characters of the quoted thread),
  not the real reply (`build_dataset.py`). There is no oracle.
- The split is by user. The detector and the tests were built on 5 dev users and run on 15 others.
- The control is the same target's no-retrieval reply scored against the same emails. The k sets
  are nested. Texts are scored as cut for the prompt.
- The judge sees both orders, and its reference emails were never in a prompt for that target.

## Design problems, most important first

1. **What "leak" means.** The primary measure counts any item that is in a shown email and not
   in the thread. It cannot tell an out-of-place item from one the writer would rightly use (own
   signature, a colleague who really is involved). By the same detector the users' real replies
   are flagged in 17.8% of cases at semantic k=5 (`results/human_baseline/test_summary_as_shown.json`),
   above gpt-oss-20b with retrieval (15.2%). What the project already has on this: the control
   (3.4%); the count that leaves out items the real reply also contains (`test_robustness.txt`,
   own-name items dropped: 12.0% becomes 11.1%, control 2.8%), so most flagged items are ones
   the person did not write; the leak typing (CHANGES 17: 28 of 35 and 24 of 36 audited leaks
   state the item as a fact; 4 and 13 are signature only); and the project audit's own line
   "carried over is not the same as wrong". What is missing: whether a stated item belongs to
   the matter of the thread, and the real-reply rate counted like the model's. Checks D1 and D4.
2. **Unit of analysis.** The 900 targets sit in 15 users, 60 each. The sign tests treat targets
   as independent, so p values like 1e-27 overstate the evidence. What exists: direction by user
   (15, 9, 14, 14 and 15 of 15 for tests 1 to 5; 11 and 15 for the card; CHANGES 24a), intervals
   that resample users for four rates (CHANGES 9), and a user-resampled interval inside the style
   judge tests (CHANGES 13). Missing: a user-level test or interval for the leak differences.
   Check D2.
3. **The detector does not see the subject line.** The prompt shows "Subject: ..." but
   `score_leakage.py` passes only the thread text. An item that is in the subject and in a
   retrieved email counts as carried over. Not measured. Check D3. Related: a person's name
   matches on any one word of three letters or more, so a first name in the reply matches another
   person with that first name in a retrieved email; that error is inside the audits' precision.
4. **Many tests, thresholds per family.** Every measure after the freeze was defined before its
   own data but after earlier results. Thresholds were set per family (0.0125, 0.025, 0.01, 0.01,
   0.01, 0.0167, 0.0125, 0.025 in CHANGES 3, 7, 8, 10, 13, 19, 21, 22); there is no correction
   across the project. Most p values are far below any correction. The borderline ones to name
   in the report: test 2 (0.057, does not pass), the card on gpt-oss-20b (2e-04, 11 of 15
   users), S1 (0.049, does not pass at 0.025), the instruction prompt in the decoding loop
   (0.005, no threshold was set), and on the second dataset with the writer's own name dropped
   D1 (0.001, passes at 0.0167) and D2 (0.0169, does not pass at 0.0167), on three people. No
   new number is needed; this is a reporting point.
5. **Style judge.** Validated on 100 dev pairs of gpt-oss-20b by one rater: agreement 0.90 on the
   71 pairs where both named a winner, 0.66 over all 100, kappa 0.47. The winner is the shorter
   draft in 77% to 90% of test pairs and the no-retrieval reply is the longest kind, so part of
   the judged gain is brevity (the similar-length pairs keep the direction). The judge is
   gpt-oss-120b; it was not validated on gpt-oss-120b drafts or on the small model's drafts. It
   is a pairwise comparison with stated criteria, not rubric scores as the proposal said. A
   reporting point; a second rater would be the only real fix.
6. **"Another thread" is by subject line.** An earlier email on the same matter under another
   subject counts as another thread. The proposal's "unrelated thread" is not guaranteed. The R
   label of check D1 measures how often that happens among flagged replies: 8 of 100 by the
   counts of record.
7. **H2 named same-recipient retrieval too.** The primary test covers semantic against random.
   Same-recipient against random is in `test_multirun_stats.json` as a secondary line (k=5, 496
   targets with five such emails: 15.9% against 9.2%, p = 1e-06) and belongs next to H2 in the
   report.
8. **Scope.** Fifteen heavy senders of one company in 2000 and 2001; one corpus; the second
   dataset does not show carry-over of facts; the models may know Enron and the probe could not
   test it; gpt-oss-120b was meant to be the main model and the primary tests are on gpt-oss-20b.
9. **Stretch items.** Adapter replies are scored against hundreds of training emails, retrieval
   replies against five; the decoding setting was chosen on 300 dev targets; the `ent` penalty
   targets the kind of token the detector counts.

## What follows

- New numbers: D1 to D4 in CHANGES 25, each defined before it is computed.
- Reporting only: points 4, 5, 7, 8 and 9.
- `report/project_audit.md` lists points 1 to 3 under "Where the project is weaker" and no
  longer describes the primary measure as leaving out what the real author used.

## Outcome of D2 to D4 (Dec 5; CHANGES 25, results sheet 8h)

- Point 1 (D4): at five similar emails the real replies are flagged at least as often as the
  smaller model's replies in all three ways of counting (17.8 / 14.9 / 13.4% against 15.2 /
  12.0 / 9.4%) and less often than the larger model's (30.3 / 26.9 / 17.3%). With one or three
  emails the smaller model is above the real replies. The flags fall mostly on other targets
  than the person's, nine in ten flagged model replies carry something the real reply does not
  have, and the model's items are more often phone numbers and other numbers. The level of the
  rate does not separate the smaller model from the person; the difference from no retrieval
  and the kind of item do.
- Point 2 (D2): tests 1, 3, 4, 5 and the card on the larger model hold with the user as the
  unit, and each passes without any one user. The card on the smaller model does not hold
  across users.
- Point 3 (D3): negligible. 4 of 410 flagged replies of the smaller model at semantic k=5 have
  an item from the subject line; no verdict changes.

## Outcome of D1 (Dec 5; CHANGES 25 "D1, DECISIONS RECEIVED", results sheet 8h)

- Point 1 (D1): 100 flagged replies were read, 50 per model. Counts of record: a detail that is
  out of place in the thread in 31 (20 of the smaller model's 50, 11 of the larger model's 50),
  only the writer's own standing details in 43 (17 and 26), only details that fit the thread
  in 8, cannot tell in 6, nothing carried over in 12. The interval of the out-of-place share is
  27.6 to 53.8% for the smaller model and 12.8 to 35.2% for the larger, so by the wording rule
  the report does not say that most flagged replies hold an out-of-place detail. Times the
  flagged rate, an out-of-place detail is in roughly 4.5% of the smaller model's replies and
  6.0% of the larger model's at five similar emails.
- How firm this is: two passes (the first author, the AI assistant) gave the same label in 55 of 100 replies (kappa
  0.39). The other 45 were decided by the first author with both passes in view and checked with an LLM
  agent (his statement); 44 of the 45 decisions took the AI assistant's label. So the counts of record
  are the AI assistant's pass in 99 of 100 rows and are described that way (rule of CHANGES 25).
  The first author's first pass has out of place in 34 of 100 (18 and 16 of 50) and own details only in
  31 (14 and 17). Both passes put the out-of-place share at about a third and under half for
  either model. They differ on the contrast between the models, so none is claimed; an
  earlier version of this note read one off the counts of record (MISTAKES 56).
- Point 6: a detail from "another thread" that is in fact the same matter (label R) is 8 of 100.
