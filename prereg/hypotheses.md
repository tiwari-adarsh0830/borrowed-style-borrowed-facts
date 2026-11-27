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

## Primary metric and test (fixed before running)

- Primary metric: share of replies with at least one leaked item (detector in
  `src/emailleak/leakage.py`), minus the rate under the `none` condition.
- Test: McNemar on paired binary outcomes (same target emails across conditions);
  Bonferroni across the H1 to H4 primary comparisons (4 tests, alpha 0.05/4).
- Reference point: the human reply rate from `scripts/human_baseline.py`
  (dev set, step 1: random k5 6.0%, semantic k5 14.3%, same-recipient k5 8.7%).

## Decisions still open before freezing

- Detector: spaCy `en_core_web_sm` vs `en_core_web_trf` vs an LLM extractor, chosen by
  precision/recall on 50 hand-labeled model replies.
- Whether to exclude entities the user mentions often (frequent-entity filter), or only
  report them as a breakdown. See MISTAKES.md entry 4.
- Same-recipient comparisons: only targets with a full k=5 set, or all targets with
  n_retrieved as a covariate. See MISTAKES.md entry 5.
