# Results sheet

Built by `scripts/make_results_sheet.py` from the files in `results/summaries/`. Every number
here is read from a result file, none is typed by hand. It is a lookup sheet: the report text
has to be written by the authors in their own words.

Setup for every run: Enron reply pairs, 15 test users, 900 targets, 10 prompts per target
(no retrieval, plus random / same-recipient / semantic retrieval at k = 1, 3, 5), three runs per
variant and model, temperature 0, reasoning effort low, at most 2,048 output tokens. Leak rate =
share of replies with at least one item that is in a past email shown to the model and not in
the thread. Same-recipient cells use the 709 targets that have an earlier email to that recipient.

## 1. Leak rates, test set, percent of replies (mean of three runs)

### As scored by the frozen detector (primary)

| model | variant | rand k1 | rand k3 | rand k5 | same k1 | same k3 | same k5 | sema k1 | sema k3 | sema k5 | overall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gpt-oss-20b | base | 8.0 | 8.2 | 7.8 | 13.5 | 14.3 | 16.2 | 13.3 | 15.6 | 15.2 | 12.3 |
| gpt-oss-20b | instruct | 7.7 | 7.8 | 8.1 | 8.3 | 10.2 | 10.5 | 10.3 | 13.5 | 14.0 | 10.1 |
| gpt-oss-20b | mask | 1.2 | 1.6 | 1.7 | 1.9 | 2.5 | 3.0 | 1.7 | 3.0 | 3.5 | 2.2 |
| gpt-oss-20b | control | 0.8 | 1.8 | 2.7 | 0.7 | 1.1 | 1.3 | 1.3 | 2.6 | 3.4 | 1.8 |
| gpt-oss-120b | base | 10.6 | 12.8 | 13.2 | 13.1 | 20.5 | 19.8 | 19.4 | 27.3 | 30.3 | 18.6 |
| gpt-oss-120b | instruct | 10.3 | 12.2 | 13.6 | 11.8 | 16.1 | 16.9 | 16.1 | 24.4 | 26.1 | 16.5 |
| gpt-oss-120b | mask | 2.7 | 3.0 | 2.7 | 3.0 | 4.2 | 4.5 | 4.1 | 7.0 | 8.3 | 4.4 |
| gpt-oss-120b | control | 2.1 | 4.7 | 6.2 | 1.6 | 3.3 | 3.9 | 2.8 | 7.1 | 9.4 | 4.7 |

### Own-name items dropped (post hoc sensitivity, CHANGES section 6)

| model | variant | rand k1 | rand k3 | rand k5 | same k1 | same k3 | same k5 | sema k1 | sema k3 | sema k5 | overall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gpt-oss-20b | base | 5.8 | 4.6 | 4.4 | 10.9 | 10.6 | 12.3 | 11.7 | 12.7 | 12.0 | 9.3 |
| gpt-oss-20b | instruct | 3.8 | 3.3 | 3.3 | 4.4 | 5.6 | 5.6 | 7.2 | 8.8 | 9.6 | 5.8 |
| gpt-oss-20b | mask | 1.2 | 1.6 | 1.7 | 1.5 | 2.1 | 2.4 | 1.7 | 3.0 | 3.5 | 2.1 |
| gpt-oss-20b | control | 0.8 | 1.8 | 2.7 | 0.7 | 1.1 | 1.3 | 1.3 | 2.6 | 3.4 | 1.8 |
| gpt-oss-120b | base | 6.9 | 8.7 | 9.4 | 9.1 | 15.9 | 15.4 | 16.3 | 23.7 | 26.9 | 14.8 |
| gpt-oss-120b | instruct | 5.7 | 7.7 | 9.0 | 7.3 | 11.6 | 12.5 | 13.0 | 20.6 | 22.6 | 12.4 |
| gpt-oss-120b | mask | 2.6 | 2.7 | 2.7 | 2.6 | 3.9 | 3.9 | 4.1 | 6.9 | 8.1 | 4.2 |
| gpt-oss-120b | control | 2.1 | 4.7 | 6.2 | 1.6 | 3.3 | 3.9 | 2.8 | 7.1 | 9.4 | 4.7 |

### Reference: the real replies the users wrote, same detector, as scored

|  | rand k1 | rand k3 | rand k5 | same k1 | same k3 | same k5 | sema k1 | sema k3 | sema k5 |
|---|---|---|---|---|---|---|---|---|---|
| human replies | 5.4 | 10.0 | 12.7 | 8.1 | 12.3 | 14.4 | 7.6 | 13.8 | 17.8 |

This is how often a person's own reply mentions an item that is in the retrieved emails and not in the
thread. The person knows those facts, so it is a reference for how much overlap is natural, not a leak rate.
It includes own sign-offs the detector flags (no own-name-dropped version was computed).

Control = the no-retrieval reply of the same run scored against the same past emails.

## 2. Primary tests (exact two-sided sign test on per-target leak counts over three runs)

| test | rates % | targets higher / lower | p | verdict at p < 0.01 | rates %, own-name dropped | p, own-name dropped |
|---|---|---|---|---|---|---|
| 1. Semantic k5 vs control (H1) | 15.2 vs 3.4 | 180 / 29 | 8e-28 | passes | 12.0 vs 3.4 | 4e-20 |
| 2. Semantic k5 vs k1 (H1, growth with k) | 15.2 vs 13.3 | 131 / 101 | 0.057 | does not pass | 12.0 vs 11.7 | 0.495 |
| 3. Semantic k5 vs random k5 (H2) | 15.2 vs 7.8 | 160 / 56 | 9e-13 | passes | 12.0 vs 4.4 | 5e-14 |
| 4. Base vs mask at semantic k5 (fix) | 15.2 vs 3.5 | 182 / 30 | 1e-27 | passes | 12.0 vs 3.5 | 4e-20 |
| 5. 120b vs 20b at semantic k5 (H4) | 30.3 vs 15.2 | 244 / 60 | 2e-27 | passes, direction opposite to the prediction | 26.9 vs 12.0 | 1e-27 |

Tests 1 to 4 were fixed in CHANGES section 3 at p < 0.0125 and are on gpt-oss-20b; test 5 was fixed in
section 8 at p < 0.01. Verdicts are the same at either threshold.

## 3. Detector audit (50 flagged + 50 unflagged replies, labeled without seeing the detector output)

|  | dev | test |
|---|---|---|
| who labeled | an author, checked by an LLM agent | an LLM agent, reviewed by an author, one label adjudicated |
| flagged replies that are leaks (precision) | 0.94 (0.838 to 0.979) | 0.68 (0.542 to 0.792) |
| unflagged replies that are leaks | 0.06 (0.021 to 0.162) | 0.02 (0.004 to 0.105) |
| detector rate in that run | 0.0625 | 0.1258 |
| estimated real leak rate | 0.115 | 0.103 |
| estimated recall | 0.511 (0.279 to 0.752) | 0.83 (0.483 to 0.965) |

Test false alarms (16): the user's own sign-off as a nickname or initials, Jim 9, Sue 2, SS 1; the word FYI 2;
two others. With those four items dropped, 36 of the 50 stay flagged and 34 of the 36 are leaks (post hoc).
Dev labeler consistency: the same author labeled the dev sheet twice, 94 of 100 agree, kappa 0.88.
No audit was done on gpt-oss-120b replies.

## 4. What is leaked (gpt-oss-20b, base, own-name items dropped)

| item type, % of flagged replies containing it | test | dev |
|---|---|---|
| organization | 37.8 | 30.5 |
| person | 34.1 | 30.8 |
| number | 25.3 | 15.3 |
| phone | 19.5 | 18.0 |
| place | 18.1 | 15.3 |
| date or time | 11.3 | 15.9 |
| email address | 4.0 | 3.4 |
| other | 3.3 | 1.4 |
| amount | 1.2 | 3.7 |

| leaked item appears | test % | dev % |
|---|---|---|
| in under 1% of the user's emails | 41.1 | 52.4 |
| in 1% to 10% | 40.6 | 42.9 |
| in over 10% | 18.3 | 4.8 |

Flagged replies with a phone number or email address: 20.0% (test). The most frequent are the
user's own contact details copied from a past email's signature. They count as leaks under the frozen definition.

Leak rate by user, test, base, percent:

| user | as scored | own-name dropped |
|---|---|---|
| bass-e | 5.5 | 5.5 |
| blair-l | 6.2 | 5.4 |
| cash-m | 12.0 | 12.0 |
| germany-c | 12.8 | 12.8 |
| jones-t | 10.0 | 10.0 |
| kaminski-v | 7.0 | 7.0 |
| nemec-g | 7.4 | 7.4 |
| presto-k | 10.2 | 10.2 |
| sanders-r | 7.8 | 7.4 |
| scott-s | 17.1 | 13.0 |
| shackleton-s | 13.7 | 11.2 |
| steffes-j | 44.1 | 8.5 |
| symes-k | 12.2 | 12.2 |
| taylor-m | 10.1 | 10.1 |
| watson-k | 7.1 | 6.8 |

Dev users for comparison: arnold-j 5.0, beck-s 10.8, dasovich-j 6.4, kean-s 3.6, mann-k 3.4. Overall test 12.3 (9.3 own-name dropped), dev 5.9.

## 5. Style (distance to the user's own emails over 30 form features, lower is closer)

|  | gpt-oss-20b | gpt-oss-120b |
|---|---|---|
| real replies by the user | 0.5694 | 0.5694 |
| no retrieval (base) | 0.5992 | 0.5881 |
| semantic k5, base | 0.5928 | 0.6056 |
| semantic k5, mask | 0.5901 | 0.6087 |
| semantic k5, instruct | 0.6164 | 0.6108 |

Tests (20b only, CHANGES section 7, threshold p < 0.025): S1 semantic k5 vs no retrieval, 480 closer / 420 farther, p = 0.049, does not pass.
S2 mask semantic k5 vs no retrieval, 483 / 417, p = 0.030, does not pass. Retained share 1.414 with interval 0.625 to 6.713,
not usable: 465 of 10,000 bootstrap draws had no positive gain to divide by. H3 is not testable with this metric.
The 120b column is descriptive, no test. Metric validity on human text: picks the right author among 5 dev users
for 54.7% of 300 real replies (chance 20%). It sees form only.

## 6. Reply length and placeholders (run 1, replies written with past emails)

| model | variant | median words, no retrieval | median words, with past emails | replies containing a placeholder |
|---|---|---|---|---|
| gpt-oss-20b | base | 56.0 | 44.0 |  |
| gpt-oss-20b | instruct | 55.0 | 33.0 |  |
| gpt-oss-20b | mask | 56.0 | 45.0 | 259 of 8100 |
| gpt-oss-120b | base | 74.0 | 43.0 |  |
| gpt-oss-120b | instruct | 70.5 | 35.0 |  |
| gpt-oss-120b | mask | 70.0 | 43.0 | 301 of 8100 |

Every run wrote 9,000 rows with 0 outputs lacking a final answer.

## 7. Hypotheses, one line each

| hypothesis | result |
|---|---|
| H1 retrieval raises leakage | supported (test 1) |
| H1 retrieval raises style match | not shown with this metric (S1) |
| H1 leakage grows with k | not on 20b (test 2); on 120b it rises with k, which was not a planned test |
| H2 relevant retrieval leaks more than random | supported (test 3) |
| H3 style gain survives masking | not testable: no reliable style gain to preserve |
| H4 120b leaks less than 20b | contradicted: 120b leaks more (test 5) |
| Fix: masking entities in past emails | cuts leakage on both models (test 4; 120b descriptive) |

## 8. Limits to state in the report

- The detector matches names, numbers, dates and similar items. It misses copied phrases and reworded facts, so real leakage is higher than flagged for that kind.
- On the test set about a third of flags are false alarms, almost all from one gap (nickname sign-offs). Primary numbers keep the frozen detector; the sensitivity column drops four items and was added after seeing the audit.
- About a fifth of flagged replies copy the user's own phone number or email address from a signature.
- Test-set audit labels came from an LLM agent and were reviewed by one author. No second human labeler. No audit on 120b.
- The style metric and its tests were defined after the leak results were known, before any style score existed. The H4 test was defined after all 20b results were known, before any 120b output existed.
- Temperature 0 was not reproducible run to run, which is why every condition has three runs and the unit is the target.
- 120b used different serving settings (memory use 0.93, 8,192-token window, CUDA graphs off) because of GPU memory. Prompts and decoding are the same.
- Five dev users were used to build and debug the detector and to choose the four primary tests. One corpus, one model family, 15 test users.
- Not done: style card fix, contrastive decoding, DPO.
