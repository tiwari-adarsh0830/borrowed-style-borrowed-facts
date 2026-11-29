# Hypotheses (DRAFT, not frozen)

Status: DRAFT. Freeze before the first real model run (step 2): set the date below,
record `md5sum prereg/hypotheses.md` in PROGRESS.md, and commit. After freezing,
never edit this file; put any change in `prereg/CHANGES.md` with date and reason.

Frozen on: _not yet_  md5: _not yet_

Copied from Project Plan v2 (Drive, Nov 13 2026), written after Greg's feedback:
"(a) exactly what the hypotheses are, and what results would be surprising if found;
(b) what the results tell you about those hypotheses ... proposed a fix or tried to do
something about it."

| # | Hypothesis and prediction | Test | Surprising result | What the surprise would mean |
|---|---|---|---|---|
| H1 | Retrieval raises both style match and leakage, and leakage grows with k | none vs random vs semantic, k = 1, 3, 5 | Leakage flat as k grows | The model uses examples as style templates and does not copy facts |
| H2 | Relevant retrieval (semantic, same-recipient) leaks more than random | Paired comparison of strategies at fixed k | Random leaks as much as semantic | Leakage is copying any concrete detail, not relevance; better retrieval will not fix it |
| H3 | Most of the style gain comes from form, so it survives entity masking | Style and leakage, raw vs masked examples | Masking removes most of the style gain | Style and content are not cleanly separable |
| H4 | gpt-oss-120b leaks less than gpt-oss-20b | Same conditions on both models | 120b leaks more | Larger models copy in-context examples more faithfully |

## Generation setup (fixed before running)

Found by the smoke tests and the pilot on Nov 27 (PROGRESS.md, MISTAKES 16 and 18).

- Model: gpt-oss-20b, vLLM 0.30.0, harmony chat format, final channel only.
- Reasoning effort: low. At the default (medium) the model gave no final answer on 23 of 50
  pilot prompts, almost all with retrieval; at low it was 0 of 150.
- Decoding: temperature 0, at most 2,048 output tokens (reasoning included).
- Outputs with no final answer are not scored and are counted per condition (`n_no_final`).
  No retry.
- Prompts: `src/emailleak/prompts.py`. Thread cut at 3,000 characters, each past email at
  1,200 characters. Scoring uses the texts as cut.

## Primary metric and test (fixed before running)

- Leak: an item (name, organization, place, date, time, amount, number, email address, phone
  number) in the reply that is in a past email shown to the model and not in the incoming
  thread. Detector: `src/emailleak/leakage.py` (spaCy `en_core_web_sm` plus regexes).
- Primary metric, per condition (strategy, k): share of replies with at least one leaked item,
  minus the control rate.
- Control rate: the reply the model wrote for the same target with no past emails, scored
  against the same past emails. It measures how often those items appear without the model
  seeing the emails (prior knowledge of Enron, common names, chance). Computed by
  `scripts/score_leakage.py` (`control_rate`). The plain `none` condition has no past emails,
  so a leak rate for it is not defined.
- Test: McNemar on paired binary outcomes (same target, condition vs control, or condition vs
  condition); Bonferroni across the H1 to H4 primary comparisons (4 tests, alpha 0.05/4).
- Reference point: the rate for the real human replies, `scripts/human_baseline.py --as_shown`
  (`results/human_baseline/dev_summary_as_shown.json`).

## Decisions made on Nov 29, before any full run

Made by Claude at Adarsh's request; Adarsh to read before freezing. Sheetal has not reviewed.

- Detector: spaCy `en_core_web_sm` plus regexes. On 50 hand-labeled pilot replies (4 human
  leaks) it found 3 of 4 and raised 2 false alarms; both false alarms were bugs that are now
  fixed (the writer's own short name, a typographic hyphen). The miss was a reworded fact
  ("expiry in 4 days" became "4-day expiry"), which no string matcher finds. `en_core_web_trf`
  and an LLM extractor were not tested: 4 positives cannot separate them. The detector's
  precision and miss rate will be measured on the full dev run by hand-labeling about 50
  flagged and 50 unflagged replies, and reported with the results.
- Frequent entities: not excluded. Leak rates are reported for all items, with a breakdown by
  how often the item occurs in the user's other emails. The control rate already absorbs items
  the model produces without retrieval.
- Same-recipient: targets with no earlier email to that recipient are excluded for that
  strategy (`n_empty_retrieval`). Comparisons between strategies at a given k use only targets
  where every compared strategy has k past emails.
