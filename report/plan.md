# Plan from Dec 2 to submission

Rule set by Adarsh on Dec 2: nothing promised in the proposal or asked for by Greg is dropped.
Every result is validated and explainable. Each new measurement is defined in
`prereg/CHANGES.md` and committed before its data exists.

Legend: A = Adarsh, S = Sheetal, C = Claude. "Label" always means a person reads and decides.

## Part 1. Commitments and how each gets closed

| # | Commitment | Source | State on Dec 2 | What closes it | Who |
|---|---|---|---|---|---|
| 1 | Leakage vs no-retrieval, all conditions, k sweep | Proposal | Done | Intervals added to the sheet | C |
| 2 | Detector precision and recall from hand labels | Proposal | 20b done | Audit of 120b replies (100 items) | A labels |
| 3 | A second human labeler | Audit | Missing | S labels the 100-item test sheet; agreement reported | S |
| 4 | Fix: masking | Greg, Plan v2 | Done, unvalidated | Blind check, 90 items, CHANGES section 9 | A labels |
| 5 | Fix: instruction | Plan v2 | Done | Nothing more | |
| 6 | Fix: style card (F2b) | Plan v2 core | Not built | Build, 3 runs x 2 models, same tests | C builds, A runs |
| 7 | Fixes scored on leakage, style and genericness together | Plan v2 | Partly | One table once 6, 9, 10 exist | C |
| 8 | Faithfulness with MiniCheck | Proposal | Not done | Score every saved reply against its thread | C builds, A runs |
| 9 | Style: LLM judge checked on about 100 own ratings | Proposal | Not done | A rates 100 pairs, judge validated, then run | A rates |
| 10 | Style: MAUVE | Proposal | Not done | Model replies vs real replies per condition | C builds, A runs |
| 11 | One nucleus-sampling run | Proposal | Not done | One base run per model | A runs |
| 12 | Memorization check | Proposal | Defined Dec 3 (CHANGES section 15), not run | Prefix-completion probe on 1,684 test-user emails with a positive control; smoke run on dev first | C built, A runs |
| 13 | Repeat on Panza's "David" emails | Proposal | Not done | Depends on what that data contains, not yet checked | C checks first |
| 14 | Breakdown by entity type, frequency, recipient | Proposal | Done today | In the sheet | C |
| 15 | Leak types counted in a random sample | Proposal | Not done | A types the true leaks found in the audits | A labels |
| 16 | Example replies and error classes | Handout rubric | Not done | Shortlist from the labeled sheets | C shortlists, A picks |
| 17 | Why 120b carries over more | Handout rubric | Not done | Analysis after 2, 8 and 12 | C |
| 18 | Hypotheses, surprising outcomes, verdicts | Greg | Done | Nothing more | |
| 19 | References verified | Handout | 2 of 13 checked | Open each one | C |
| 20 | Per-user LoRA model | Proposal stretch | Not done | Attempt after 1 to 19 | later |
| 21 | Contrastive decoding or DPO | Plan v2 stretch | Not done | Attempt after 20, one of the two | later |
| 22 | Quoted messages left inside past emails and real replies (MISTAKES 38) | Found Dec 3 | Check defined (CHANGES section 16), not computed | Recompute the six leak tests on clean targets, locate every flagged item, redo judge stats without 10 targets | C, from saved files |

Items 20 and 21 were written as stretch goals in the proposal and in Plan v2 ("so there is a
result even if the stretch goals slip"). They are attempted last and reported either way.

## Part 2. Order of work

No dates. Adarsh decides when each step happens. This is only the order and what depends on
what. Fixed from outside: the Dec 3 lab is project help, and the report is due Dec 14, 11:59pm,
with no slip days.

1. Labeling that can start any time, in any order: mask check (A, 90 items), second labeler on
   the 20b test sheet (S, 100 items), 120b audit (A, 100 items).
2. Style card fix: definition in CHANGES section 10, code, smoke test on dev, then three runs
   per model on test. Needs GPU.
3. Sampling runs, one base run per model. Needs GPU. Independent of everything else.
4. MiniCheck on every saved reply, including the style card runs, so it comes after step 2.
5. Style judge: needs A's ratings of about 100 pairs first, then validation, then the run.
   MAUVE alongside. After step 2 so the style card replies are included.
6. Memorization probe. Independent.
7. Leak typing: needs the labels from step 1.
8. David emails: C inspects the data first and reports what is possible.
9. Fixes table (leakage, faithfulness, style, genericness): needs steps 2, 4, 5.
10. Why 120b carries over more: needs steps 1, 4, 6.
11. Stretch items 20 and 21, after everything above is closed.
12. Second full audit of every number, final results sheet, examples.
13. Report, written by A and S. Setup and method sections can be drafted as soon as step 2 is
    defined, since they no longer change.

## Part 3. Questions for the Dec 3 lab

1. The handout mentions losing points "on the check-in". Is there a check-in, and when?
2. The proposal cites a dataset-ordering contamination test. It does not apply to single emails.
   Is a prefix-completion probe an acceptable replacement?
3. How should AI use be described, given that code and analysis scripts were written with Claude
   and one labeling pass was produced by an LLM agent and reviewed by an author?

## Part 4. Things that can still go wrong

- Labeling load on A: about 370 judgments (90 + 100 + 100 ratings + about 80 leak types). If an
  agent labels any of it, the report has to say so and the validation is weaker.
- MiniCheck, MAUVE and the David data have not been installed or inspected yet. Each could turn
  out harder than planned. That is reported when it is found, not at the end.
