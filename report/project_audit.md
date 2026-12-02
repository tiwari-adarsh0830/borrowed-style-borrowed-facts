# Project audit, Dec 2 2026

Checked against four sources: the course handout (`fp.pdf`), the proposal of Nov 4 (`proposal/proposal.tex`), Greg's feedback on the proposal (quoted in "Project Plan v2", Drive, Nov 13), and Plan v2 itself. Every number below comes from a result file or from `scripts/robustness_checks.py` (output in `results/summaries/test_robustness.txt`). Things I could not verify are marked.

## 1. Verdict in short

- The core question is answered with a sound design: retrieval causes the model to carry content from past emails into replies, relevant retrieval does it more than random, masking cuts it, and the larger model does it about twice as often.
- Greg asked for three things: stated hypotheses with a surprising outcome each, results read against them, and a fix. All three exist.
- About half of what the proposal and Plan v2 promised to measure was not done or was replaced by something weaker. The largest gaps are style (no validated measure), faithfulness (not measured), the style-card fix (planned as core, not built) and the contamination checks.
- Four claims would be overstated if written the way the logs currently phrase them. They are listed in section 5.
- One finding has no independent support yet: that masking works. It is partly true by construction. Section 6 says how to close that.

## 2. What was proposed and where it stands

| Item | Source | Status |
|---|---|---|
| Enron reply pairs, 10 to 20 users, split by user | Proposal | Done: 20 users, 5 dev, 15 test, 900 test targets |
| Prompts and detector built on dev, test run once | Proposal | Mostly. Detector frozen before test. Test was then analysed after the fact (sensitivity, breakdowns, style). All of that is logged and must be labeled post hoc |
| No retrieval, random, semantic, same-recipient, k = 1, 3, 5 | Proposal | Done |
| Greedy decoding plus one nucleus-sampling run | Proposal | Greedy done, three runs each because temperature 0 was not reproducible. No sampling run |
| gpt-oss-120b as main model, 20b for development | Proposal | Reversed. 20b is the main model with all tests and audits. 120b has nine runs and one test |
| Leakage relative to the no-retrieval rate | Proposal | Done (control rate) |
| Detector precision and recall from hand labels | Proposal | Done on dev and test for 20b. Not done for 120b |
| Faithfulness with MiniCheck | Proposal | Not done |
| Style: LLM judge checked on about 100 own ratings, plus MAUVE | Proposal | Not done. Replaced by a form-feature distance, defined after the leak results were known |
| McNemar, paired bootstrap, Bonferroni | Proposal | Exact sign test on three runs, Bonferroni. No intervals on the rates in the sheet yet |
| Breakdown by entity type, entity frequency, recipient | Proposal | Type and frequency done. Recipient (new vs repeat) not done |
| Count leak types in a random sample | Proposal | Partly: the audits give false-alarm types, not a typology of leaks |
| Memorization check, repeat on Panza's "David" emails | Proposal | Neither done. Only the no-retrieval control addresses contamination |
| Entity masking (stretch) | Proposal | Done, became a core fix |
| Per-user LoRA model (stretch) | Proposal | Not done |
| H1 to H4 frozen with a surprising outcome each | Plan v2 | Done. File hash still matches the freeze (`8d9037f1...`) |
| F1 instruction fix | Plan v2, core | Done |
| F2a masking fix | Plan v2, core | Done |
| F2b style card | Plan v2, core | Not done |
| F3 contrastive decoding or F4 DPO | Plan v2, stretch | Not done |
| Fixes scored on leakage and style together, plus a genericness check | Plan v2 | Leakage yes. Style only with the coarse metric. Genericness: first numbers in section 4, not yet in the sheet |
| One results subsection per hypothesis with number, interval, verdict | Plan v2 | Numbers and verdicts exist. Intervals missing |

## 3. Against the handout's grading criteria

**Scope.** Two-person projects "can be less ambitious but should not be less complete: a half-implemented system does not make a good project outcome." What exists is complete for the leak side on two models with two fixes. The style side is thin. Greg wrote that the proposal "can be a bit more ambitious", so the dropped items matter more than they would otherwise.

**Clarity.** Not assessable until there is a draft. The hypothesis table and the five tests give the report a clear spine.

**Soundness.** Strong points: hypotheses frozen before the first full run, detector frozen before test, tests chosen on dev and run on test, a control for prior knowledge, three runs per condition, two audits, a change log with dates. Commit order confirms each definition was committed before its data existed (freeze `1a91a20`, test design `5da5a4d`, style metric `f36581d`, 120b test `3a7629e`). Weak points are in sections 5 and 6.

**Results and analysis.** The handout asks to "motivate them by providing examples and analysis" and to say why things worked or did not. Missing today: concrete example replies, an account of which kinds of carried-over content masking removes, and any explanation of why 120b carries over more. Baselines exist (no retrieval, random retrieval, real replies).

**Other requirements.**
- ACL-style paper, about 6 to 8 pages, 5 to 10 citations. The proposal has 9 references. I checked the two 2026 ones today and both exist (Liu et al., arXiv 2609.08180; Sun et al., arXiv 2601.11000, also in Findings of ACL 2026). The four fix-related references in Plan v2 are not checked.
- Code upload on Brightspace: the repo is ready for that.
- "All partners should contribute equally." Sheetal has not worked on the project since the proposal, as far as the logs show. That is yours to handle, but it is in the handout.
- AI use: the handout allows AI for code and exploration and warns against LLM-written reports. Most code, the metric designs and the analysis scripts here were written by Claude at your direction, and the test audit labels were produced by an LLM agent and reviewed by you. The report needs an honest statement of that, and you need to be able to explain every design choice yourself.
- The handout mentions a "check-in". I found no announcement about one in your email. Not verified whether it exists.

## 4. New checks run for this audit

All on the test set, descriptive.

**Does the 120b result survive removing signature content?** Yes. 120b copies whole signature blocks far more than 20b (for one user, a phone number in 110 replies against 23). Dropping every item found in 10% or more of the user's own emails:

| Semantic k=5, own-name items dropped | 120b | 20b | Targets higher / lower | p |
|---|---|---|---|---|
| All items | 26.9% | 12.0% | 241 / 58 | 1e-27 |
| Without signature-like items | 24.8% | 11.3% | 236 / 61 | 2e-25 |
| Only items in under 1% of the user's emails | 14.7% | 6.7% | 155 / 51 | 2e-13 |

**Is the carried-over content something the real author also wrote?** Almost never. Dropping items that also appear in the user's real reply changes 20b from 11.3% to 10.7% and 120b from 24.8% to 23.7%. So the human-reply overlap rate (17.8%) and the model's rate count different items. The model brings in details the real author did not use.

**Do the 20b tests hold on that stricter count?** Yes: semantic k=5 against control 11.3% vs 3.0% (p = 3e-20), against random 3.7% (p = 9e-15), against mask 3.2% (p = 7e-19). Growth with k still fails (11.0% at k=1, p = 0.62).

**Do the results hold user by user?** The tests treat 900 targets as independent, but they come from 15 users.

| Test | Users in the stated direction |
|---|---|
| Semantic k=5 above control | 15 of 15 |
| Semantic k=5 above k=1 | 9 of 15 |
| Semantic k=5 above random k=5 | 14 of 15 |
| Base above mask | 14 of 15 |
| 120b above 20b | 15 of 15 |

Resampling users instead of targets gives wide intervals: 20b semantic k=5 is 15.2% with a 95% interval of 10.8 to 21.3; 120b is 30.3% with 24.2 to 37.6. The direction is solid, the size is not precise.

**Do the fixes make replies generic?** Word overlap between a reply and the same model's no-retrieval reply (semantic k=5, run 1): 20b base 0.34, instruct 0.31, mask 0.35. Median length with past emails: base 44 words, instruct 33, mask 45. Masking leaves length and overlap unchanged. The instruction line makes replies shorter.

**Are the prompts identical across models?** Yes, 9,000 of 9,000 for each variant, and identical across 120b runs.

## 5. Claims that would be overstated

1. **"H1 is supported."** Only the leakage half is. The style half is not shown, and growth with k fails on 20b. H1 has three parts with three different results.
2. **"Retrieval adds no style."** The metric picks the right author 55% of the time among five, sees form only, and was defined after the leak results. The supportable claim is that this coarse measure did not detect a gain. The project title promises a style finding that the data does not carry.
3. **"Leak rates are lower bounds."** The logs and `CHANGES.md` section 2 say this, based on the dev audit. On test the audit estimates a real rate of 10.3% against 12.6% flagged, because a third of flags are false alarms. On test the flagged rate is an overestimate for named items and an underestimate for copied phrases. Do not write "lower bound".
4. **"Larger models leak more."** It is one pair from one family, the 120b replies were never audited, 120b's control rate is also higher (9.4% vs 3.4%), and the serving settings differ. Write it as a result for this pair.
5. **"Masking fixes leakage."** See section 6.
6. **"The instruction fix barely helps."** As scored it goes 15.2% to 14.0% at semantic k=5. With own-name items dropped it goes 12.0% to 9.6% and overall 9.3% to 5.8%. The frozen number hides most of the effect because instructed replies still sign with the nickname. Both versions must be shown.
7. **"Leak" as a word.** Nothing in the project checks whether a carried-over detail is wrong for the new thread. That was MiniCheck's job in the proposal. What is measured is content carried over from another email that is not in the thread and that the real author did not use.

## 6. The weakest point: masking is partly true by construction

The masker replaces whatever spaCy tags in the past emails. The detector flags whatever spaCy tags in the reply. Masking therefore removes exactly the items the detector can see. Anything the detector cannot see, such as copied phrases and reworded facts, is neither masked nor counted. The dev audit already showed those misses exist. So "3.5% against 15.2%" shows that masking removes named items, which is close to a tautology, and says nothing about the rest. Roughly 3% of masked replies also contain a literal placeholder.

This needs a human check that does not go through the detector: label a sample of base and masked replies for the same targets, blind to which is which, counting any carried-over content including phrases.

## 7. Mistakes found in this audit

- **My signature check on Dec 2 was wrong.** I said the 120b gap "isn't just signature blocks" using a count that excluded only phone numbers and email addresses. Signature blocks also contain street, city and zip items, which that count kept. The proper check (section 4) reaches the same conclusion, 24.8% against 11.3%, but the number I gave (25.1% against 11.5%) should not be used.
- **The sensitivity list is incomplete.** It drops jim, sue, ss and fyi because those appeared in the audit sample. At least one more own-name item exists outside the sample: "mhc", likely the initials of the user cash-m, 12 flagged items in one run. Small, but the sensitivity column is not a full correction.
- **Single labeler.** Every label in the project comes from one author or from an LLM agent reviewed by that author. There is no second human, so no agreement figure between people.
- **No audit of the two fixes or of 120b.** Precision was measured on base 20b replies only.

## 8. What I would do with the remaining time, in order

| # | Task | Why | Cost |
|---|---|---|---|
| 1 | Blind human check of base vs masked replies, about 60 | Only way to support the main fix | One labeling pass |
| 2 | Pick and read example replies for each finding | The rubric asks for examples and error classes | An hour, I can shortlist |
| 3 | Sheetal labels the existing 100-item test sheet | Gives real agreement between two people, and gives her a contribution | Her time only |
| 4 | Audit 50 flagged 120b replies | Closes the main doubt about H4 | One labeling pass |
| 5 | Style card fix (F2b) on both models | Planned as core, answers Greg's "be more ambitious", and avoids the placeholder problem | About a day, compute is cheap |
| 6 | Intervals and the section 4 checks into the results sheet | Plan v2 promised intervals | I can do it now |
| 7 | A better style measure, or retitle and report the null | The title currently overpromises | Open choice |
| 8 | Verify the four fix-related references before citing | Wrong citations are penalized | Half an hour |

Not worth the time in my view: MiniCheck, MAUVE, the David emails, LoRA, DPO, contrastive decoding. Say in the report that they were planned and dropped, and why.
