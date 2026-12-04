# Plan to submission (written Dec 2, states updated Dec 3)

Rule set by Adarsh on Dec 2: nothing promised in the proposal or asked for by Greg is dropped.
Every result is validated and explainable. Each new measurement is defined in
`prereg/CHANGES.md` and committed before its data exists.

Legend: A = Adarsh, S = Sheetal, C = Claude. "Label" always means a person reads and decides.

## Part 1. Commitments and how each gets closed

| # | Commitment | Source | State on Dec 3 | What is left | Who |
|---|---|---|---|---|---|
| 1 | Leakage vs no-retrieval, all conditions, k sweep | Proposal | Done | Nothing | |
| 2 | Detector precision and recall from hand labels | Proposal | Done on dev (20b) and on test for both models. The two test sheets were labeled by an LLM agent and reviewed by A | Nothing, beyond item 3 | |
| 3 | A second human labeler | Audit | Open. Blank sheet is ready: `results/labels/test_base_gptoss20b_rlow_run1_audit_sheet.csv` | S labels the 100 items; agreement reported | S |
| 4 | Fix: masking | Greg, Plan v2 | Done, with the reading check (CHANGES 9; agent-labeled, reviewed by A) | Nothing | |
| 5 | Fix: instruction | Plan v2 | Done | Nothing | |
| 6 | Fix: style card (F2b) | Plan v2 core | Done: 3 runs x 2 models, test 6, card pass-through check (CHANGES 10) | Nothing | |
| 7 | Fixes scored on leakage, style and genericness together | Plan v2 | Done (CHANGES 18, results sheet 1b): one table with leakage, judge, MAUVE, faithfulness, length and word overlap with the no-retrieval reply, for all four variants on both models | Nothing | |
| 8 | Faithfulness with MiniCheck | Proposal | Done (CHANGES 12). As a carry-over measure it failed validation; faithfulness against the thread is reported | Nothing | |
| 9 | Style: LLM judge checked on about 100 own ratings | Proposal | Done (CHANGES 13). Validated on 100 pairs rated by A, then run on the test set | Nothing | |
| 10 | Style: MAUVE | Proposal | Done (CHANGES 14) | Nothing | |
| 11 | One nucleus-sampling run | Proposal | Done, one per model (CHANGES 11) | Nothing | |
| 12 | Memorization check | Proposal | Done as far as it goes (CHANGES 15, results sheet 8c). The probe failed its own control on both models, so it is not a valid test. It found no email-specific text among 1,684 test emails; every hit was read | State the limit in the report | |
| 13 | Repeat on Panza's "David" emails | Proposal | Data inspected (`report/second_dataset_note.md`). It has no incoming emails, so our task cannot be repeated as is. A reduced repeat in Panza's own format is possible; the data became public after the models' knowledge cutoff | A decides: three-person version, David only, or report why not | A decides, then C builds |
| 14 | Breakdown by entity type, frequency, recipient | Proposal | Done | Nothing | |
| 15 | Leak types counted in a random sample | Proposal | Two passes exist (CHANGES 17): one by an LLM agent, reviewed by A, and one by Claude. They differ in 13 of 71 rows | A decides the 13 rows; counts of record into the results sheet | A |
| 16 | Example replies and error classes | Handout rubric | Shortlist written: `report/examples_shortlist.md` (11 groups, about 20 candidates) | A picks; the authors write the text around them | A |
| 17 | Why 120b carries over more | Handout rubric | Not done | Analysis once 12 is in | C |
| 18 | Hypotheses, surprising outcomes, verdicts | Greg | Done | Nothing | |
| 19 | References verified | Handout | Done for the 9 proposal references, the 5 fix references and the probe reference (`report/references_check.md`). All exist; four small corrections listed | Check the tool and metric references when the report is written | C |
| 20 | Per-user LoRA model | Proposal stretch | Not done | Attempt after 1 to 19 | later |
| 21 | Contrastive decoding or DPO | Plan v2 stretch | Not done | Attempt after 20, one of the two | later |
| 22 | Quoted messages left inside past emails and real replies (MISTAKES 38) | Found Dec 3 | Done (CHANGES 16, results sheet 8b). No verdict changes. The report has to describe the past emails accurately | Nothing, except the wording in the report | |

Items 20 and 21 were written as stretch goals in the proposal and in Plan v2 ("so there is a
result even if the stretch goals slip"). They are attempted last and reported either way.

## Part 2. Order of work

No dates. Adarsh decides when each step happens. This is only the order and what depends on
what. Fixed from outside: the Dec 3 lab is project help, and the report is due Dec 14, 11:59pm,
with no slip days.

Done so far, in the order they were closed: style card runs, sampling runs, MiniCheck, style
judge with its human check, MAUVE, mask reading check, 120b audit, quoted-message check,
memorization probe (ran, but failed its own control), fixes table, reference check.

What is left, in order:

1. Leak typing (item 15) and example replies (item 16), from the labeled sheets.
2. David emails: A decides the form of the repeat (`report/second_dataset_note.md`).
3. Why 120b carries over more (item 17).
4. Stretch items 20 and 21, after everything above is closed.
5. Second full audit of every number, final results sheet.
6. Report, written by A and S.

Can happen at any point: S labels the second-labeler sheet (item 3).

## Part 3. Questions for the Dec 3 lab

1. The handout mentions losing points "on the check-in". Is there a check-in, and when?
2. The proposal cites a dataset-ordering contamination test. It does not apply to single emails.
   Is a prefix-completion probe an acceptable replacement?
3. How should AI use be described, given that code and analysis scripts were written with Claude
   and one labeling pass was produced by an LLM agent and reviewed by an author?

## Part 4. Things that can still go wrong

- Three labeling passes were produced by an LLM agent and reviewed by A (20b test audit, mask
  check, 120b audit). The report has to say so, and that validation is weaker than a blind
  human pass. Item 3 is the only way to get agreement between two people.
- The David data has not been inspected. It could turn out harder than planned or unusable.
  That is reported when it is found, not at the end.
- The memorization probe failed its validity check. The report has no direct test of
  memorization and has to say so; the argument that carried-over items come from retrieval
  rests on the control condition and on masking.
- The Dec 3 lab questions in Part 3 have no recorded answers.
