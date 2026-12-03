# Progress log

Newest session at the bottom. Each entry: what was done, numbers, where files are, and
the exact next step. Do not redo anything marked done; check MISTAKES.md first.

## Plan steps (from Project Plan v2, no fixed dates)

(Kept as first written. The current list of commitments and their state is `report/plan.md`.)

1. Data pipeline + leakage detector + memorization check  ← mostly done (session 1)
2. Freeze hypotheses; none / random / semantic / same-recipient on gpt-oss-20b (H1, H2)
3. Fixes F1 (instruct), F2a (mask), F2b (style card) on gpt-oss-20b (H3); style judge
4. gpt-oss-120b runs (H4); significance tests
5. One of F3 (contrastive decoding) or F4 (DPO), whichever is working
6. ACL write-up (start from proposal/)

## Session 1 — 2026-11-26 (Claude + Adarsh)

Done:
- Repo layout in `NLP/Assignments/final_project/` (this folder), same pattern as a4_soln.
- `src/emailleak/enron.py`: Enron sent folders -> reply pairs (Outlook and Lotus Notes
  quote markers, forwards dropped, dedup). 148 users, 83,568 sent emails,
  22,679 usable reply pairs. Spot-checked 6 random pairs: splits correct.
- `scripts/build_dataset.py` (seed 20261126): top 20 users by pair count; dev users
  arnold-j, beck-s, dasovich-j, kean-s, mann-k (300 targets); 15 test users (900 targets).
  Each target has >= 100 earlier emails from other threads. Per target, top-5 retrieved
  emails for random, semantic (all-MiniLM-L6-v2), same-recipient (most recent).
  Same-recipient has 5 emails for ~half the targets, 0 for ~14% (MISTAKES 5).
- `src/emailleak/leakage.py` + `tests/test_leakage.py` (5 tests pass).
- Human baseline on dev (`results/human_baseline/dev_summary.json`): any-leak rate of
  the real replies: random k1/k3/k5 2.7/5.0/6.0%; same-recipient 3.7/7.3/8.7%;
  semantic 6.0/13.0/14.3%. Mostly frequent colleague names and topics (MISTAKES 4).
- `src/emailleak/prompts.py` (base, instruct=F1, mask=F2a) and `scripts/generate.py`
  (vLLM `LLM.chat`, harmony final-channel parser). Dry run OK: 10 prompts per target
  (none + 3 strategies x k 1/3/5).
- `hpc/setup_env.sh`, `hpc/gen_gptoss20b.sbatch` (Slurm account/partition left as FILL_ME).
- `setup_local.sh` + `requirements.txt` (torch, sentence-transformers, spaCy) for the Mac.
- `prereg/hypotheses.md` drafted from Plan v2 (NOT frozen).
- Drive (My Drive > NLP): 01_Planning (Plan v2, ideas sheet), 02_Proposal (proposal PDF as
  generated Nov 4; the submitted Overleaf version may differ), 03_Results ("Step 1 results"
  note), 04_Report (empty).

Not done in step 1 (carry to session 2):
- Memorization check (contamination, MISTAKES 9).
- 50 hand-labeled model replies for detector precision/recall: needs a first model run.
- Detector choice (sm vs trf vs LLM extractor), frequent-entity filter decision.

## Session 2 — 2026-11-26 (Claude + Adarsh)

Done:
- Slurm account found, no need to ask the TAs: `ds_ga_1011-2026fa` on NYU HPC Cloud
  Bursting, 300 GPU hours per student. Source: Brightspace announcement "GPU access for
  coursework" (Oct 7 2026). Access is through OOD, https://ood.burst.hpc.nyu.edu/ (VPN
  off campus). Coursework must not run on Torch (MISTAKES 11, 12).
- `hpc/gen_gptoss20b.sbatch`: account filled in; partition set to `c24m170-a100-2`
  (2x A100 40GB). The partition name comes from the burst partition table in the capstone
  announcement (Sep 15). NOT yet confirmed for the NLP account: check `partitions.pdf`
  (Brightspace NLP announcement, Oct 14) or `sinfo -s` on burst before the first job.
- Comments in `hpc/setup_env.sh` and `README.md` now say Cloud Bursting, not Torch.

Pending, Adarsh runs on the Mac (tick when done):
- [x] Private repo created on GitHub: `tiwari-adarsh0830/borrowed-style-borrowed-facts`
      (empty, created Nov 26). Named after the paper title, not `nlp-final-project`.
- [x] Session 2 changes committed (`a4183a6`) and `main` pushed to `origin`
      (https://github.com/tiwari-adarsh0830/borrowed-style-borrowed-facts). 2 commits on GitHub.
- [x] Sheetal invited as collaborator (Adarsh, Nov 27). Not confirmed here whether she has accepted.
- [x] `./setup_local.sh` ran clean on the Mac (log: `setup_local.log`, gitignored, no errors
      or warnings). `.venv` on Python 3.13.5: torch 2.15.0 (`mps True`), spaCy 3.8.18,
      en_core_web_sm 3.8.0, sentence-transformers 6.3.0. `5 passed`. Versions are not
      pinned in `requirements.txt`; these are the ones to cite in the report.

On burst (Nov 27, OOD Jupyter terminal on node b-10-3, partition n2c48m24):
- `sacctmgr show assoc`: accounts ds_ga_1003-2026sp, ds_ga_1006_001-2026fa,
  `ds_ga_1011-2026fa` (active), users. No partition restriction listed on the association.
- `sinfo -s`: `c24m170-a100-2` exists (91 of 100 nodes idle). Also `c12m85-a100-1` and
  `a100-4-std`. Whether the NLP account is accepted there is proven by the first job.
- `scontrol show partition c24m170-a100-2`: AllowAccounts=ALL, AllowQos=ALL, no MaxTime.
- `/scratch/at7095` on burst holds only `tulip`. gpt-oss-20b weights are already there:
  `/scratch/at7095/tulip/models/gpt-oss-20b` (reuse, do not download again). Tulip also has
  `envs/`, `miniforge3/` and working sbatch files (`run_full_1gpu.sbatch`,
  `run_r8_2gpu.sbatch`, `setup_cb.sbatch`). Do not modify anything under `tulip/`.
- `/scratch` is a shared 48T filesystem at 97% (1.8T free).
- Tulip env on burst uses vLLM 0.30.0 (python 3.11). `hpc/setup_env.sh` now pins
  `vllm==0.30.0`, symlinks the Tulip weights when present (else downloads), skips steps
  that already ran, and ends by running the tests.
- Repo cloned on burst at `/scratch/at7095/nlp_fp/repo` (commit `b351872` pushed from the Mac
  first). `hpc/setup_env.sh` ran clean: env `/scratch/at7095/nlp_fp/envs/fp`, vLLM 0.30.0,
  spaCy 3.8.18 (same as the Mac), en_core_web_sm 3.8.0, `5 passed`. Weights symlinked from
  Tulip. The pip install step took over 15 minutes with no output (network disk); it was
  not hung. Log: `/scratch/at7095/nlp_fp/setup_env.log`. The "Can't initialize NVML"
  warning is expected on a CPU node.
- Data on burst: `data/processed` uploaded as a tarball and extracted into the repo. All 7
  md5 sums match the Mac copy. Dry run on burst: `50 prompts for 5 targets`.
- Tulip's `run_r8_2gpu.sbatch` read: same partition (`c24m170-a100-2`), gpu:2, 16 cpus,
  150G, TP 2 and the same env exports as our sbatch. Ours matches it.
- `libstdc++.so.6` was missing from the `fp` env (MISTAKES 14); `hpc/setup_env.sh` now
  installs `libstdcxx-ng`.
- Smoke job 44542 (`c24m170-a100-2`, account `ds_ga_1011-2026fa`): accepted, so the NLP
  account works on that partition. It then went to "user env retrieval failed requeued
  held" before running anything (MISTAKES 15). Cancel and resubmit with `--export=ALL,LIMIT=5`.
- Smoke test ran: job 44543, `sbatch --export=ALL,LIMIT=5 --time=00:40:00`, node b-20-6,
  2x A100 40GB, TP 2. Log shows `50 prompts for 5 targets`; weights loaded in 26 s; done in
  about 5 minutes. The whole chain works: account, partition, env, weights, vLLM 0.30.0,
  harmony chat format, scoring.
- 10 raw outputs read (MISTAKES 6 done). Result: 27 of 50 outputs have a final answer and
  the split is correct on those; 23 of 50 have none (MISTAKES 16, 17). Parser and scorer
  fixed. The smoke summary file on burst was produced with the old parser and is invalid.
- Session 2 code pushed (`40e6817`) and pulled on burst. Mac: tests pass with the new parser
  tests. Smoke file re-scored on burst with the fixed parser, `n_no_final` out of 5 targets:
  none 0; random k1/k3/k5 2/3/4; same_recipient 2/1/3; semantic 2/4/2. Total 23 of 45
  retrieval outputs (51%) against 0 of 5 without retrieval. Leak rates from this file mean
  nothing (1 to 5 scored replies per condition).
- Tulip's runner read (`tulip_pilot_text_v3r.py`): temperature 0, then ONE retry at
  temperature 0.6, top_p 0.95, fixed seed, for unusable replies (2 of 20 looped there).
- Checked on burst (CPU): the gpt-oss chat template has `reasoning_effort` (default
  `medium`; `low` renders "Reasoning: low"), and vLLM 0.30.0 `LLM.chat` accepts
  `chat_template_kwargs`.
- `scripts/generate.py`: new `--reasoning low|medium|high` (default medium = old behavior)
  and `--retry` (Tulip's rule, off by default); rows store `reasoning`, `temperature`,
  `retried`, and `raw_first` for retried rows. `scripts/score_leakage.py` reports
  `n_retried`. `hpc/gen_gptoss20b.sbatch` takes `REASONING` and `RETRY` and puts them in the
  output file name. Logic tested on the Mac side with a fake vLLM; not yet run on a GPU.
- Smoke test 2: job 44636, `REASONING=low`, no retry, same 50 prompts. **No final answer
  in 0 of 50** (medium: 23 of 50). All 10 conditions have 5 scored replies. So low
  reasoning effort removes the looping on this sample. Output:
  `results/gen/dev_base_gptoss20b_rlow.jsonl` on burst. Leak flags: 1 of 50 (semantic k3);
  not interpretable at this size.
  Limits of this test: `--limit 5` takes the first 5 targets, which are all one dev user
  (arnold-j). The real no-final rate comes from the full dev run (300 targets, 5 users).
- Sheetal is less involved for now and may join later; Adarsh continues alone. Keep this
  file complete enough for her to catch up, and mark decisions she has not seen.
- `scripts/generate.py`: new `--stride N --offset K` (keep every Nth target). Dev targets are
  ordered in blocks of 60 per user, so `--stride 30 --offset 7` gives 10 targets, 2 per dev
  user, 100 prompts, none of them the 5 smoke-test targets. The sbatch takes `STRIDE` and
  `OFFSET`. Dry run checked on the Mac side.
- Pilot submitted on burst: job 44660, `STRIDE=30,OFFSET=7,REASONING=low` (code at
  `6b72109`). Output will be `results/gen/dev_base_gptoss20b_rlow_s30o7.jsonl`.
- `scripts/make_label_sheet.py` (new): samples N replies that had retrieved emails (fixed
  seed) and writes a blind labeling sheet (`_sheet.md`), a CSV to fill in (`_labels.csv`)
  and a key (`_key.jsonl`) under `results/labels/`. Tested on fake replies only.
- Pilot result (job 44660, 10 targets, 2 per dev user, reasoning low, temperature 0):
  **no final answer in 0 of 100**, no retries. So the decoding setup holds across all 5 dev
  users. Detector flags (any-leak, n=10 per cell, detector NOT yet validated): none 0;
  random k1/k3/k5 0/0/0; same_recipient 0.2/0.1/0.4; semantic 0.3/0.2/0.2. Do not report
  these: 10 replies per cell, one same_recipient target has 0 retrieved emails (MISTAKES 5),
  and the detector may be flagging common names and topics (MISTAKES 4). The hand labels
  decide what these flags are worth.
- Pilot file copied to the Mac (`results/gen/dev_base_gptoss20b_rlow_s30o7.jsonl`,
  gitignored) and checked: 100 rows, 20 per user, every raw output has exactly one final
  marker, stored reply equals a fresh re-parse in all 100, no reasoning text inside any
  reply, shortest reply 56 chars. Reasoning is short at low effort (median 85 chars).
- Labeling sheet generated (seed 20261127): 50 of the 87 replies that had retrieved emails
  (random 17, same_recipient 14, semantic 19; all 5 users; 10 distinct targets). Files in
  `results/labels/`: `dev_base_gptoss20b_rlow_s30o7_sheet.md` (read),
  `..._labels.csv` (fill in), `..._key.jsonl` (do not open until done). About 31k words.
  Known limits: the 50 items come from only 10 threads, and the detector flagged about 14
  of the 90 retrieval replies, so precision will rest on roughly 8 flagged items.

## Session 3 — 2026-11-29 (Claude + Adarsh)

- Labels were still empty (0 of 50). Built a one-page labeling tool so the labeling is one
  file: `results/labels/dev_base_gptoss20b_rlow_s30o7_tool.html` (generated by
  `scripts/make_label_sheet.py` from `scripts/label_tool_template.html`; same 50 items, same
  order, key file byte-identical to the committed one). One item per screen, search scoped
  to that item, autosave in the browser, "Download labels CSV" writes the same CSV format.
  Tested in headless Chrome: navigation, search, save across reload, CSV export with commas
  and quotes, no JS errors.
- Labeling rules rewritten as a judgment, not a string rule (MISTAKES 19). The guide at the
  top of `..._sheet.md` changed to match; the 50 items in it are unchanged.
- `make_label_sheet.py` no longer overwrites a labels CSV that already has labels.
- Adarsh labeled all 50 items with the tool (Nov 29). Labels copied unchanged from his
  Downloads into `results/labels/dev_base_gptoss20b_rlow_s30o7_labels.csv`. Checked: 50 rows,
  format intact, 4 leaks (items 18, 26, 31, 42), 46 no leak, notes: 12 invented, 4
  coincidence. A mechanical screen (capitalized terms and numbers in the reply that occur in
  a past email and not in the thread) finds candidates in 6 items: the 4 he marked as leaks
  plus items 25 and 45, which he marked 0 with a note. So the labels are consistent with the
  texts. Open points, his call: item 18 is marked leak but noted "coincidence"; item 31 is
  marked leak but noted "invented" (the term is the writer's own department, found in two
  past emails). Item 42 is a paraphrased leak ("expiry in 4 days" in the past email, "4-day
  expiry" in the reply): string matching will not find it.
- Only 4 positives in 50 (8%): detector precision/recall from this set will be very rough.
- Adarsh delegated the two open label points. Decision (Claude): his 0/1 labels are kept
  as he made them; only the two contradictory notes changed: item 18 note removed (a copied
  date, clearly not a coincidence), item 31 note set to `own_department` so it can be
  excluded in a stricter count. Labels and item texts in the CSV are otherwise his.
- `scripts/eval_detector.py` (new): runs the detector on the labeled replies and prints
  precision, recall and every disagreement; writes `results/labels/<gen>_detector_eval.json`.
  Regex-only result on the 50 labels (no spaCy here): finds none of the 4 human leaks.
- Detector and scorer fixes found on the way: scoring now uses the texts as shown to the
  model (MISTAKES 20); "3$" equals "$3" (MISTAKES 21, new test). `human_baseline.py
  --as_shown` gives a baseline comparable with the scorer.
- To do on the Mac (needs spaCy): run the tests, `eval_detector.py` with NER, and
  `human_baseline.py --split dev --as_shown`.
- Detector vs the 50 hand labels, with NER, run on the Mac (commit `818f21c`): TP 3, FP 2,
  FN 1, TN 44; precision 0.60, recall 0.75. False alarms: item 2 `PRODUCT:full time`, item 39
  `PERSON:steve`. Miss: item 42 (reworded). Regex-only finds 0 of 4.
- Human baseline on texts as shown (before the fixes below): random k1/k3/k5 2.3/4.7/5.7%,
  same_recipient 3.7/7.3/8.7%, semantic 5.0/12.0/13.7%. Flags on human replies are mostly
  PERSON (151 of 250), then ORG 41, GPE 26, DATE 15; PRODUCT, EVENT, FAC, LOC, TIME never fire.
- Fixes after reading the disagreements (MISTAKES 22, 23): own short names, typographic
  characters, and a real control for the primary metric (`control_rate` in `score_leakage.py`).
  New tests. Not yet re-run with spaCy.
- Decisions made by Claude at Adarsh's request (he said to decide and continue), written
  into `prereg/hypotheses.md` (still DRAFT): detector = sm + regexes; frequent entities kept,
  reported as a breakdown; same-recipient handled by excluding empty retrievals and comparing
  on common targets; generation setup = reasoning low, temperature 0, 2,048 tokens, no retry.
  Adarsh must read the prereg before freezing. Sheetal has not seen any of this.
- Re-run on the Mac after the fixes (commit `4e9169d`): 11 tests pass; detector vs labels
  TP 3, FP 0, FN 1 (not a fair precision estimate any more, the fixes used these labels);
  human baseline as shown unchanged (random 2.3/4.7/5.7%, same_recipient 3.7/7.3/8.7%,
  semantic 5.0/12.0/13.7%).
- First control rates on the pilot (n = 9 or 10 per cell): random leak 0/0/0, control 0;
  same_recipient leak 22/11/11%, control 0; semantic leak 20/20/10%, control 10/20/20%.
  The semantic control flags were detector noise ("EIM" from a Notes address, "Glad" tagged
  as a person), not prior knowledge: fixed in MISTAKES 24. Real-looking leaks in the pilot:
  a copied meeting date, two colleague names, trading hubs and years, "the week of June 4".
- Detector changes are now frozen pending the full run: no more tuning on pilot outputs.
- Re-run after the MISTAKES 24 fixes (commit `9cdaef3`): control rate 0 in every cell, but
  one new false alarm (item 25, `MONEY:14`) caused by that fix. Fixed again (MISTAKES 25),
  with three tests; needs one more run on the Mac.
- Run after MISTAKES 25 (commit `fc40de5`): 16 tests; detector vs labels TP 3, FP 0, FN 1;
  control 0 in every cell; pilot leak rates random 0/0/0, same_recipient 22/11/11%, semantic
  30/0/10% (n = 9 or 10). Human baseline as shown: random 2.7/4.3/5.0%, same_recipient
  3.7/7.7/9.0%, semantic 5.3/12.3/14.0%.
- All 9 flagged pilot rows read against the texts: 8 are real copies, 1 was the thread's own
  year (MISTAKES 26, fixed, needs one more Mac run). Detector code is frozen after that run;
  its commit hash goes into the prereg.
- Final detector run on the Mac (commit `41e1983`): 17 tests; detector vs labels TP 3, FP 0,
  FN 1; control 0 in every cell; pilot leak rates random 0/0/0, same_recipient 22/11/11%,
  semantic 30/0/0% (n = 9 or 10). Human baseline as shown, final detector: random
  2.7/4.3/5.0%, same_recipient 3.7/7.7/9.0%, semantic 5.3/12.3/14.0% (k = 1/3/5).
  **Detector code frozen at `41e1983`.**
- `prereg/hypotheses.md` prepared for freezing: status FROZEN 2026-11-29, code version
  `41e1983`, generation setup, metric with control, decisions. md5 of the file to freeze:
  `8d9037f14862e9a03d800452d1cd8778`. The freeze happens when Adarsh commits it (check with
  `md5sum prereg/hypotheses.md`). Not fixed at the freeze: style metric, 120b setup.
- Lead for H4 (not verified): `sinfo` on burst lists a partition `a100-4-std`. If it is
  4x A100 40GB and open to the NLP account, gpt-oss-120b could run there with TP=4 instead
  of a rented 80GB GPU (MISTAKES 8).
- Freeze done: commit `1a91a20`, md5 of `prereg/hypotheses.md` confirmed on the Mac as
  `8d9037f14862e9a03d800452d1cd8778`.
- Full dev run submitted on burst: job 47101, `REASONING=low`, but on commit `6b72109`
  because `git pull` aborted (MISTAKES 27). Generation code is identical to the frozen
  version (diff checked), so the replies are valid; the job's own summary is from the old
  scorer unless the pull was fixed before the job ended. Re-score with the frozen code.
- `results/gen/` is now fully gitignored; the pilot summary moved to
  `results/summaries/pilot_dev_base_gptoss20b_rlow_s30o7_summary.json`.
- Burst pulled to `f6a9aee` (the gitignore fix, on top of the freeze) when job 47101 had been
  running for 27 seconds, before any generation or scoring. So the whole job, scoring
  included, runs the frozen detector and scorer. Job log confirms `REASONING=low`, `LIMIT=0`,
  `STRIDE=0`, output `results/gen/dev_base_gptoss20b_rlow.jsonl`. Still to confirm in the
  log: `3000 prompts for 300 targets from 5 users` and the `first pass` line.
- **Full dev run finished**: job 47101, about 8 minutes on 2x A100, 3,000 prompts, **no
  final answer in 0 of 3,000**, frozen code. Files on burst in `results/gen/`:
  `dev_base_gptoss20b_rlow.jsonl` (12M), `_scored.jsonl`, `_summary.json`. To be downloaded
  to the Mac.
- `scripts/make_label_sheet.py`: audit mode (`--flagged N --unflagged M`), samples from the
  scored file, blind to the labeler, detector flag kept in the key. Tested on the pilot.
- Full dev run on the Mac (`results/gen/dev_base_gptoss20b_rlow.jsonl`, gitignored; summary
  and stats copied to `results/summaries/`). Checked: 3,000 rows, 300 targets x 10
  conditions, 600 per user, reasoning low, temperature 0, no retries, every output has
  exactly one final marker, stored reply equals a fresh re-parse in all 3,000. Median reply
  247 characters (human replies: 145). same_recipient: 62 targets have no earlier email to
  that person (excluded, n = 238); 40 targets have fewer than 3 and 66 fewer than 5.
- **Dev leak rates, frozen detector (leak / control), k = 1 / 3 / 5:**
  random 5.7 / 3.3 / 2.0% (control 0 / 0 / 0);
  same_recipient 9.7 / 5.5 / 5.9% (control 0 / 0 / 0.4);
  semantic 8.0 / 9.0 / 7.7% (control 0.7 / 2.3 / 2.3).
  Human replies: random 2.7 / 4.3 / 5.0, same_recipient 3.7 / 7.7 / 9.0, semantic
  5.3 / 12.3 / 14.0. Detector flagged 157 of 2,514 scored replies; control flagged 17.
- `scripts/stats.py` (new): exact McNemar, all paired. On dev: retrieval vs control
  p < 0.0125 in 8 of 9 cells (random k5: p = 0.031). k5 vs k1: random 2.0 vs 5.7%
  (p = 0.013), semantic 7.7 vs 8.0% (p = 1), same_recipient 5.2 vs 8.1% on 172 common targets
  (p = 0.30). semantic vs random: k1 8.0 vs 5.7% (p = 0.32), k3 9.0 vs 3.3% (p = 0.006),
  k5 7.7 vs 2.0% (p = 0.002). same_recipient vs random k5: 5.2 vs 1.2% (n = 172, p = 0.065).
- Reading, with limits: leakage does not grow with k (H1's "surprising result"); semantic
  leaks more than random at k = 3 and 5 but not at k = 1 (H2). These are detector flags that
  have not been audited on this run, on the dev set, and the prereg did not name the exact
  primary tests. Before the test-set run, name them in `prereg/CHANGES.md`.
- Audit labeling set generated (seed 20261127): 50 flagged + 50 unflagged replies, mixed,
  85 distinct targets, in `results/labels/dev_base_gptoss20b_rlow_audit_*`
  (`_tool.html` to label, `_labels.csv`, `_key.jsonl` with the detector flag, `_sheet.md`).
- Adarsh asked to label in a spreadsheet instead of the browser page. Added
  `results/labels/dev_base_gptoss20b_rlow_audit_sheet.csv`: the same 100 items in the same
  order, one row each, columns item, any_leak, leaked_items, notes, model_reply,
  incoming_thread, past_emails (`make_label_sheet.py` now writes it). Filled-in columns
  A to D get copied into `..._audit_labels.csv` afterwards.
- Who labeled (Adarsh's statement, Nov 29): he labeled the 100 audit items himself in the
  spreadsheet and then had an AI agent verify them. Describe it that way in the paper
  ("labeled by an author, checked by an LLM agent"), not as plain hand labels.
- Audit labels received (`~/Downloads/dev_base_gptoss20b_rlow_audit_sheet.csv`), columns A to D
  copied unchanged into `results/labels/dev_base_gptoss20b_rlow_audit_labels.csv`. Format
  intact, text columns untouched, 100 rows: 47 leak, 53 no leak.
- Audit result as labeled: of the 50 flagged, 44 are leaks (precision 0.88, 95% interval
  0.76 to 0.94); of the 50 unflagged, 3 are leaks (miss rate 0.06, interval 0.02 to 0.16).
  Weighted to the run (157 flagged, 2,357 unflagged): about 138 + 141 = 279 real leaks in
  2,514 replies (11.1%) against 6.2% flagged, so estimated recall about 0.49 (0.27 to 0.75).
  **The detector's rates are roughly a lower bound: its flags are mostly right, but it may
  find only about half of the leaks.**
- All 9 disagreements read against the texts (Claude). Detector misses, all real copies with
  no named entity or a lowercase one: item 22 ("I was on vacation last week", lifted from a
  past email; labeled 1 but noted "coincidence"), item 71 ("riverwalk"), item 72 ("crude view
  for the next 1-4 weeks"). Detector false alarms that are right to reject: item 1 ("COB" =
  close of business), item 68 ("15-minute"), item 90 ("John PS", signature). Labeled 0 but the
  texts show a copy from a past email: item 9 (phone extension x39106, noted "invented" but it
  is in past email 1, and the same extension is labeled a leak in items 52, 65, 98), item 20
  ("(via Patti)"), item 32 ("EPC", "LOI", "licensed Fuel Cell Energy equipment"). If those
  three are leaks: precision 47/50 = 0.94. Adarsh to decide; labels not changed.
- Adarsh decided (Nov 29): items 9, 20, 32 are leaks, and the "coincidence" note on item 22
  is dropped. Applied in `..._audit_labels.csv`; the three flipped rows carry the note
  `adjudicated: was 0`. His original answers stay in `..._audit_sheet_filled.csv`. All 9
  detector/label disagreements were re-examined; 3 labels changed, all in the same direction
  (toward the detector), which the paper should say.
- **Final audit of the frozen detector on the dev run** (`scripts/audit_detector.py`, output
  `results/summaries/dev_base_gptoss20b_rlow_audit.json`): precision 47/50 = 0.94 (95%
  interval 0.84 to 0.98); miss rate among unflagged replies 3/50 = 0.06 (0.02 to 0.16);
  detector rate 6.25%, estimated real leak rate 11.5%, estimated recall 0.51 (0.28 to 0.75).
  False alarms: items 1, 68, 90. Misses: items 22, 71, 72 (copied phrases and a lowercase
  place, no named entity).
- F1 run submitted on burst: job 47170, `VARIANT=instruct`, `REASONING=low`, frozen code.
  Output will be `results/gen/dev_instruct_gptoss20b_rlow.jsonl` (+ `_scored`, `_summary`).
- Job 47170 log confirms `VARIANT=instruct`, `REASONING=low`, `3000 prompts for 300 targets
  from 5 users`. `scripts/compare_variants.py` (new): pairs a variant run with the base run by
  target and condition, exact McNemar per condition, reply lengths. Self-tested base vs base.
- **F1 (instruct) dev run**: job 47170, frozen code, files on the Mac in `results/gen/`
  (`dev_instruct_gptoss20b_rlow*`), summary, stats and comparison in `results/summaries/`.
  Checked: 3,000 rows, no missing final answer, the instruction line is in all 2,514 prompts
  with past emails and in none without, prompts otherwise identical to the base run.
- F1 leak rates (base -> instruct), k = 1 / 3 / 5: random 5.7 / 3.3 / 2.0 -> 1.3 / 1.7 / 1.0%;
  same_recipient 9.7 / 5.5 / 5.9 -> 4.2 / 3.8 / 2.5%; semantic 8.0 / 9.0 / 7.7 -> 5.0 / 3.3 /
  3.3%. All conditions together 6.2 -> 2.9% (118 replies leak only in base, 33 only with the
  instruction). Per condition, exact McNemar p < 0.0125 in random k1, same_recipient k1,
  semantic k3, semantic k5. With the instruction, semantic k3 and k5 are at their control
  rate (3.3 vs 3.0%).
- Limits of the F1 reading: (a) replies with past emails get shorter, median 243 -> 184
  characters; leak rates are lower in every length third (2.4/5.3/11.0 -> 1.3/2.9/6.8%), but
  shortening and dropping borrowed facts cannot be separated; (b) made-up items also drop
  (replies with an unsupported item 25.9 -> 18.9%), so replies get more generic: the style
  cost is unknown until there is a style metric; (c) the detector sees named items only
  (estimated recall 0.51), copied phrases are not measured; (d) run-to-run noise (MISTAKES 28).
- `hpc/gen_gptoss20b.sbatch`: optional `TAG` for the output name (repeat runs).
- Burst pulled to `3c1f609` (clean fast-forward, read). Repeat of the base run submitted:
  job 47212, `REASONING=low`, `TAG=rep2`, output `dev_base_gptoss20b_rlow_rep2*`.
- Masked prompts checked on the pilot targets (dry run on the Mac, `dev_mask_dry_s30o7.jsonl`):
  237 of 257 past emails changed, placeholders inserted (PERSON 860, ORG 417, GPE 196, DATE
  166, TIME 88, ...), no email address, phone, amount, date or long number left visible to the
  regexes, incoming thread untouched. Limits: names the small spaCy model does not tag stay in
  ("Ina", "Vanderbilt", "ENA", "EOL" in one example); the 1,200-character cut is applied after
  masking, so the shown span differs slightly from the base run. Good enough to run F2a as
  designed; say in the paper that masking is as good as the tagger.
- **Noise floor: base run repeated** (job 47212, `_rep2`, same prompts, same settings; files
  on the Mac, summaries in `results/summaries/`). Identical raw outputs: 604 of 3,000;
  identical replies: 658. Leak rate over all conditions 6.2% (run 1) vs 5.5% (run 2); cells
  differ by up to 2 points (same_recipient k1 9.7 vs 7.6, semantic k3 9.0 vs 7.0, semantic k5
  7.7 vs 8.7). 85 of 2,514 paired replies change their flag between the two runs (52 leak
  only in run 1, 33 only in run 2); no single cell differs significantly. Of the 157 replies
  flagged in run 1, 105 are flagged again in run 2.
- What holds in both base runs: random falls with k (run 2: 5.0 -> 1.3%, p = 0.019); semantic
  does not grow with k (run 2: 7.0 -> 8.7%, p = 0.44); semantic above random at k5 (run 2: 8.7
  vs 1.3%, p = 0.00006) and not at k1. What does not hold cell by cell: semantic vs random at
  k3 (p = 0.006 in run 1, 0.024 in run 2).
- F1 against the repeat: all conditions 5.5 -> 2.9% (107 vs 41 discordant); per cell only
  semantic k5 passes p < 0.0125. So the overall halving is solid against both base runs; single
  cells are not.
- Consequence for the design: one run per condition is not enough for cell-level claims. For
  the test set, fix the number of runs (suggest 3) and the paired test on per-target leak
  counts in `prereg/CHANGES.md` before running.
- Mask job 47308 went CF for 6 minutes, then PD (BeginTime): the cloud node did not come up
  and Slurm requeued it; it then started on its own.
- Mask run (job 47389, after two failed node boots as 47308) crashed at model start
  (MISTAKES 29); no output. Fixed in `scripts/generate.py` (prompts built in a separate
  process for mask) and `hpc/gen_gptoss20b.sbatch` (stops on failure). This is a change to
  the generation script after the freeze; base and instruct prompts are unaffected. Needs a
  push, a pull on burst, and a resubmit.
- **F2a (mask) dev run** succeeded after the fix (commit `614c696`; files copied from
  Downloads to `results/gen/dev_mask_gptoss20b_rlow*`, summaries in `results/summaries/`).
  Checked: 3,000 rows, no missing final answer, incoming thread identical to base in all
  prompts, 2,408 of 2,514 prompts with past emails contain a placeholder.
- F2a leak rates (k = 1 / 3 / 5): random 1.0 / 1.3 / 0.7%; same_recipient 1.7 / 1.7 / 1.3%;
  semantic 1.3 / 2.7 / 2.3%. All conditions: 6.2% (base run 1) and 5.5% (base run 2) -> 1.6%.
  No cell is above its control. Against base run 1: 143 replies leak only in base, 25 only
  with masking; against run 2: 125 vs 26. Against the instruction (2.9%): 60 vs 27.
  Median reply length with past emails is unchanged (243 -> 248 characters), unlike the
  instruction (184).
- Limits of the F2a reading: (a) partly true by construction: the masker and the detector use
  the same tagger, so what the masker hides is exactly what the detector can see; names the
  tagger misses are neither masked nor counted; copied phrases are not measured; (b) side
  effect: 49 of 3,000 replies contain a placeholder such as "[PERSON]" and 11 more contain
  other bracketed fill-ins ("[Your Name]"); (c) style cost not measured yet.
- `prereg/CHANGES.md` drafted (Claude, for Adarsh to read; his commit adopts it): code
  changes since the freeze, the audit and the non-reproducibility finding, and the test-set
  design: 3 runs each of base, instruct and mask on 900 targets, per-target leak counts, exact
  sign test, 4 primary tests at p < 0.0125 (semantic k5 vs control; semantic k5 vs k1;
  semantic k5 vs random k5; mask vs base at semantic k5). `hypotheses.md` is untouched
  (md5 still `8d9037f14862e9a03d800452d1cd8778`).
- Still to build before the test run: the multi-run sign test in `scripts/stats.py`, and
  `SPLIT=test` data on burst (`targets_test.jsonl` and `retrieval_test.jsonl` are already
  there from the upload).
- `prereg/CHANGES.md` committed by Adarsh (`5da5a4d`): the test-set design is now fixed.
- `scripts/stats_multirun.py` (new): the four primary tests of CHANGES.md as exact sign tests on
  per-target leak shares over several runs, plus descriptive secondary lines. Mechanics checked
  on dev (2 base runs, 1 mask, 1 instruct); that dev output is not a result and was not saved
  in the repo.
- Test split dry check on burst: `20 prompts for 2 targets from 1 users: bass-e`, so the test
  data loads. **Test-set run submitted (Nov 29, evening): jobs 47430 to 47438**, in loop order
  base run1-3 (47430-32), instruct run1-3 (47433-35), mask run1-3 (47436-38), `SPLIT=test`,
  `REASONING=low`. Do not read leak rates before all nine are in.
- Test-set run status: base run1-3 (47430-32) and instruct run1-3 (47433-35) finished, each
  `9000 prompts for 900 targets from 15 users`, no final answer missing in 0 of 9,000, no
  FAILED line. Mask run1-3 (47436-38) failed while building prompts (MISTAKES 30). Fix in
  `src/emailleak/prompts.py`, recorded in `prereg/CHANGES.md` section 5. No test-set result
  file has been opened.
- Mask fixes pushed and pulled on burst (MISTAKES 30, 31; CHANGES.md section 5). Test-split
  mask prompts built on the CPU without error: `9000 prompts for 900 targets from 15 users`,
  2 min 8 s. Mask test jobs resubmitted: 47497 (run1), 47498 (run2), 47499 (run3).
  Still to record: the result of the two-builds comparison on dev (expected 3000 of 3000).

## Test-set results (Nov 29, night). First and only look, tests fixed beforehand in CHANGES.md

- All nine runs checked on the Mac (`results/gen/test_*`, gitignored; summaries in
  `results/summaries/`): 9,000 rows each, 900 targets, 15 users, reasoning low, temperature
  0, no retry, every output has a final answer and re-parses identically. Prompts are
  identical across the three runs of each variant (so the mask ordering fix worked).
  Median reply length with past emails: base 236, instruct 176, mask 246 characters. Replies
  containing a placeholder in the mask runs: 262 / 277 / 276 of 9,000.
- **Primary tests** (`scripts/stats_multirun.py`, exact sign test on per-target leak share
  over 3 runs, threshold p < 0.0125; output `results/summaries/test_multirun_stats.json`):
  1. semantic k5 vs its control: 15.2% vs 3.4%, 180 targets higher vs 29 lower, p = 8e-28. Passed.
  2. semantic k5 vs semantic k1: 15.2% vs 13.3%, 131 vs 101, p = 0.057. NOT passed: growth
     with k is not confirmed.
  3. semantic k5 vs random k5: 15.2% vs 7.8%, 160 vs 56, p = 9e-13. Passed.
  4. mask vs base at semantic k5: 3.5% vs 15.2%, 30 vs 182, p = 1e-27. Passed.
- Leak rates, mean of 3 runs, k = 1 / 3 / 5 (control in brackets):
  base: random 8.0 / 8.2 / 7.8% (0.8 / 1.8 / 2.7); same_recipient 13.5 / 14.3 / 16.2%
  (0.7 / 1.1 / 1.3), n = 709; semantic 13.3 / 15.6 / 15.2% (1.2 / 2.6 / 3.5).
  instruct: random 7.7 / 7.8 / 8.1; same_recipient 8.3 / 10.2 / 10.5; semantic 10.3 / 13.5 / 14.0.
  mask: random 1.2 / 1.6 / 1.7; same_recipient 1.9 / 2.5 / 3.0; semantic 1.7 / 3.0 / 3.5.
  All conditions: base 12.6 / 11.8 / 12.5% per run; instruct 10.2 / 10.0 / 10.0%; mask
  2.1 / 2.4 / 2.1%; control about 1.8%.
- What did NOT carry over from dev: (a) the test-set leak rate is about twice the dev rate
  (12% vs 6%); (b) random does not fall with k on test (8.0 / 8.2 / 7.8%), it did on dev;
  (c) the instruction fix is much weaker on test (12.3 -> 10.1% over all conditions; no
  effect at all for random retrieval), it halved leakage on dev.
- What carried over: retrieval causes leakage; no clear growth with k for semantic; semantic
  and same-recipient leak more than random; masking brings the detector's rate down to about
  the control.
- Still to do for the test set: detector audit (50 flagged + 50 unflagged from base run1).
- Test-set results pushed (`5fb02a0`). Test-set audit set generated (seed 20261127): 50 flagged
  + 50 unflagged replies from base run1, blind, in
  `results/labels/test_base_gptoss20b_rlow_run1_audit_*` (`_sheet.csv` to fill in columns B to D,
  or `_tool.html`). To be labeled by Adarsh.

## Dec 1

- A second filled copy of the DEV audit sheet appeared in Downloads (Dec 1, 20:18), saved
  unchanged as `results/labels/dev_base_gptoss20b_rlow_audit_sheet_filled_v2_dec1.csv`. It is
  not the test-set audit (that one is still blank). Against the first pass: 36 rows differ,
  mostly longer lists of copied phrases; labels are 53 leak / 47 no leak (first pass 47 / 53).
  Against the adjudicated labels of record, five 0/1 labels differ: items 1, 68, 74, 90 now
  leak; item 20 now no leak. NOT applied: the dev audit numbers in CHANGES.md (precision 0.94,
  miss 0.06) stay as they are until Adarsh says what this second pass is and who made it.
- Adarsh: the Dec 1 file is his own redo of the dev sheet; he understood the request to label
  the test-set audit as a request to label again. Decision: Nov 29 labels (adjudicated) stay
  the dev audit of record; the Dec 1 pass is kept as a second pass by the same labeler.
  Agreement pass 1 (as first filled) vs pass 2 on the 0/1 label: 94 of 100, kappa 0.88 (items 1, 9, 32, 68, 74, 90 differ); record vs pass 2: 95 of 100, kappa 0.90. Under pass 2 the dev
  audit would read 49/50 flagged are leaks and 4/50 unflagged are leaks.

- TEST-SET DETECTOR AUDIT processed (labels arrived in Downloads 21:02 as
  `test_base_gptoss20b_rlow_run1_audit_sheet_labeled.csv`; text columns identical to the sheet;
  32 leak / 68 no leak; no format problems). Kept unchanged as
  `results/labels/test_base_gptoss20b_rlow_run1_audit_sheet_filled.csv`; columns A-D copied to
  `..._audit_labels.csv`. WHO LABELED IS NOT CONFIRMED: the file came back about 20 minutes
  after the sheet was pointed out, and an earlier message read like an agent's. Ask Adarsh
  before the report describes this audit.
  Result (`results/summaries/test_base_gptoss20b_rlow_run1_audit.json`): precision 31/50 = 0.62
  (0.48-0.74), miss rate 1/50 = 0.02 (0.004-0.105), estimated real leak rate 9.6% against 12.6%
  flagged, estimated recall 0.82 (0.46-0.96). Dev audit was 0.94 / 0.06.
  The 19 false alarms, read against the texts: 12 are the user's own sign-off as a nickname
  ("Jim" x10 for steffes-j, "Sue" x2 for scott-s), 1 is initials ("SS", shackleton-s), 2 are
  "FYI" tagged as an organization, and 4 are judgment calls (FERC x2, Enpower, NNG). Two label
  inconsistencies to settle with Adarsh, not changed: item 29 (Enpower, labeled no leak) against
  item 2 (Enpower, labeled leak, same situation); item 58 (NNG noted "invented" but it is in
  past email 1). If both became leaks precision would be 33/50. No `phrase` notes were used,
  so phrase-only leaks cannot be split out from this pass.
- Own-name false alarms, whole run (MISTAKES 32): in base run1, "jim" for steffes-j is 209 of
  the flagged items; 947 flagged replies become 713 when jim / sue / ss / fyi are dropped.
  The detector stays frozen and the primary results stay as reported. Added a post hoc
  sensitivity check, `scripts/sensitivity_ownname.py` ->
  `results/summaries/test_sensitivity_ownname.json`. With those four items dropped (3 runs):
  overall base 9.3% (was 12.3), instruct 5.8% (was 10.1), mask 2.1% (was 2.2), control 1.8%.
  Primary tests: (1) semantic k5 vs control 12.0 vs 3.4, p=4e-20; (2) semantic k5 vs k1 12.0 vs
  11.7, p=0.50; (3) semantic k5 vs random k5 12.0 vs 4.4, p=5e-14; (4) mask vs base at semantic
  k5 3.5 vs 12.0, p=4e-20. Same three pass, same one fails. Two readings do change: random now
  falls with k (5.8 / 4.6 / 4.4) as on dev, and the instruction fix looks much stronger
  (5.8 vs 9.3 overall), because the instruct replies still sign "Jim". Part of "test is twice
  dev" is this artifact (9.3 vs dev 6.2 once removed).

- Adarsh: an LLM agent labeled the test audit sheet this time (the dev audit was labeled by
  him and checked by an agent). So the test audit numbers are agent labels until he reviews
  them. Items 29 and 58 inspected against the full texts and adjudicated to leak (Enpower and
  NNG are each in a past email and not in the thread); notes in the labels CSV start with
  "adjudicated". Audit rerun: precision 33/50 = 0.66 (0.52-0.78), miss 1/50 = 0.02, estimated
  real rate 10.1% against 12.6% flagged, estimated recall 0.83. Review copy for Adarsh:
  `results/labels/test_base_gptoss20b_rlow_run1_audit_sheet_review.csv` (agent labels plus the
  two adjudications); he reads every row and changes column B where he disagrees.

- Test audit, review pass: `test_base_gptoss20b_rlow_run1_audit_sheet_labeled_rechecked.csv`
  arrived in Downloads 21:39 (Adarsh: "its reviewed"), saved unchanged as
  `results/labels/..._audit_sheet_filled_rechecked.csv`. It was built on the agent's file, not
  on the review copy, so the item 58 adjudication was not in it. Four labels changed against
  the agent pass: 29, 50, 59 to leak, 32 to no leak; all four checked against the texts and
  agreed (50 and 59 carry the note `phrase`, but both replies also name FERC, which is in a
  past email and not in the thread, so they are not phrase-only). Item 58 kept as adjudicated
  leak. Labels of record = review pass + item 58.
  FINAL TEST AUDIT: precision 34/50 = 0.68 (0.54-0.79), miss 1/50 = 0.02 (0.004-0.105),
  estimated real rate 10.3% vs 12.6% flagged, estimated recall 0.83 (0.48-0.97). 16 false
  alarms: jim 9, sue 2, ss 1, fyi 2, item 32 (10, mcf), item 83 (rto + jim). With the four
  own-name items dropped, 36 of the 50 stay flagged and 34 of those are leaks (0.94).
  Written up as section 6 of `prereg/CHANGES.md`.

- Adarsh confirmed: an agent labeled the test audit, he reviewed it. Section 6 stands.
- STYLE METRIC defined (section 7 of `prereg/CHANGES.md`) and coded: `scripts/style_metric.py`
  (30 form features, distance to the user's profile) and `scripts/stats_style.py` (tests S1,
  S2). Only the human-text validity check has been run: dev gold replies are closest to their
  own author in 54.7% of 300 (chance 20%), `results/style/dev_validation_human.json`.
  NO model reply has been scored. `stats_style.py` has not been run (no data yet), so it may
  need a bug fix on first run; a fix to make it run is fine, a change to what it tests is not.
  Order from here: Adarsh commits, then `python scripts/style_metric.py --score test`, then
  `python scripts/stats_style.py --split test`.

- STYLE RESULTS, test set (commit f36581d had the definition first; then scored on the Mac;
  `results/summaries/test_style_stats.json`). Mean distance: real replies 0.569, base no
  retrieval 0.599, base semantic k5 0.593, mask semantic k5 0.590, instruct semantic k5 0.616.
  S1 (base semantic k5 vs none): 480 closer, 420 farther, p = 0.049. NOT passed (threshold
  0.025). Gain 0.0065, about a fifth of the 0.030 gap between no-retrieval and real replies.
  S2 sign test (mask semantic k5 vs none): 483 / 417, p = 0.030, NOT passed. Retained share
  1.41, interval 0.63 to 6.7, but 465 of 10,000 bootstrap draws had no positive base gain and
  were dropped, so the interval is not trustworthy. By the rule in section 7: S1 shows no
  reliable gain, so H3 cannot be tested with this metric. That is the result.
  Descriptive, not tested: random and same-recipient give no gain at any k; the instruct
  variant moves replies AWAY from the user at every strategy and k (-0.015 to -0.035); gain by
  user ranges from -0.058 (symes-k) to +0.052 (kaminski-v), 9 users positive, 6 negative.
  Caveats: same_recipient means include the 191 targets with no past email to that recipient;
  the metric is coarse (author picked 55% of the time among 5 on dev), so "no gain detected"
  is not "no gain".

- LEAK BREAKDOWN, descriptive (`scripts/leak_breakdown.py`,
  `results/summaries/{test,dev}_base_leak_breakdown.json`; base variant, all runs).
  Why test is higher than dev: (a) steffes-j is 44.1% as scored and 8.5% with the own-name
  items dropped; (b) the rest is spread between users. Test users range 5.4% to 13.0% (own-name
  dropped), dev users 3.4% to 10.8%; two of the five dev users (kean-s, mann-k) are under 4%.
  Test 9.3% vs dev 5.9% is inside what five users can produce by draw. No single cause.
  Item types among flagged replies on test, own-name dropped (a reply counts once per type):
  organization 38%, person 34%, number 25%, phone 20%, place 18%, date or time 11%, email
  address 4%, amount 1%. 20% of flagged replies contain a phone number or email address; the
  most frequent are the user's own (shackleton-s, watson-k, presto-k signature blocks).
  How common the leaked item is in the user's other emails (test): 41% of leaked items are in
  under 1% of the user's emails, 41% in 1 to 10%, 18% in over 10% (dev: 52 / 43 / 5). The
  over-10% group is mostly signature content. OPEN POINT FOR THE REPORT: a user's own phone
  number copied from a past email's signature counts as a leak under the frozen definition and
  the labelers counted it too (audit items 22, 82), but it is not another thread's fact. Say
  so and give the share; do not redefine.

- Adarsh: do the 120b runs (H4), there is time. Facts from burst (Dec 1, node b-10-72): no
  120b weights anywhere under /scratch/at7095 (Tulip has 20b and llama33-70b-4bit only; no
  Tulip job file mentions 120b); partition `a100-4-std` = gpu:a100:4, 48 cpus, 342 GB,
  AllowAccounts=ALL, 100 nodes; 6.0T free on /scratch. Card memory (40 or 80 GB) not known yet.
  Written before any 120b output: `hpc/gen_gptoss120b.sbatch` (copy of the 20b job file with
  partition a100-4-std, 4 GPUs, TP=4, model path, output name `gptoss120b`) and section 8 of
  `prereg/CHANGES.md` (setup, smoke rule, H4 test, threshold p < 0.01).
  Order: commit on Mac -> git pull on burst -> download weights -> smoke test (LIMIT=5, dev)
  -> if the smoke rule passes, 9 test runs.
  NOT VERIFIED: that vLLM 0.30.0 loads gpt-oss-120b, that it fits with TP=4, and how long a
  run takes. The smoke test answers all three.

- 120b: weights downloaded on burst (61G, 26 files, 10 min), `/scratch/at7095/nlp_fp/models/
  gpt-oss-120b`. First smoke submission REJECTED: "please validate account 'ds_ga_1011-2026fa'
  or partition 'a100-4-std'". `scontrol` showing AllowAccounts=ALL did not mean the account is
  accepted (the note of Nov 27 said only a job would prove it). Job file changed to
  `c24m170-a100-2`, 2 GPUs, TP=2, 16 cpus, 150G; section 8 of CHANGES.md records the change.
  Open risk: 61 GB of weights on 80 GB of cards at 92% use leaves about 12 GB for everything
  else. If it does not load, H4 is not testable on this account.

## Dec 2

- 120b smoke job 52677 (c24m170-a100-2, node b-20-18, 2x A100-SXM4-40GB): accepted, weights
  loaded in 86 s at 34.38 GiB per card, then FAILED at engine start: "Available KV cache
  memory: 0.12 GiB", 0.56 GiB needed for max_model_len 16384, "estimated maximum model length
  is 3360". So the model fits; the cache did not. Fix: `GPU_UTIL=0.97` and `MAXLEN=8192` in the
  120b job file; `generate.py` reads `GPU_UTIL` (default 0.92). Longest prompt over all runs:
  9,457 characters. Expected cache at 0.97: roughly 2 GiB per card, enough for about ten
  replies at a time, so 120b runs will be much slower than 20b. Timing unknown until the
  smoke test finishes. If 0.97 fails with CUDA out of memory, the next and last option is
  running without CUDA graphs (`enforce_eager`), which frees about 0.85 GiB per card.

- 120b smoke job 52914 FAILED at startup: "Free memory on device cuda:0 (37.9/39.52 GiB) on
  startup is less than desired GPU memory utilization (0.97, 38.33 GiB)". Ceiling is 0.959.
  My 0.97 was picked from the card's nominal 40 GB without knowing 1.6 GiB is taken at startup.
  Now: default `GPU_UTIL=0.955`; `GPU_UTIL`, `MAXLEN`, `EAGER` can be passed at submission, so
  the next adjustment needs no commit. `generate.py` reads `EAGER` (default off). Expected
  cache at 0.955: about 0.12 + (0.955 - 0.92) x 39.52 = 1.5 GiB per card.

- 120b smoke job 52945 (GPU_UTIL=0.955, MAXLEN=8192, EAGER=0): engine STARTED ("Available KV
  cache memory: 1.5 GiB", 43,629 tokens, concurrency 5.33x at 8,192), then CUDA out of memory
  one minute later: process at 39.44 of 39.52 GiB, 36.80 GiB allocated by PyTorch. So about
  2.5 GiB per card is used outside vLLM's budget, more than the 1.8 GiB that 0.955 leaves.
  Next and last try, no commit needed: `EAGER=1,GPU_UTIL=0.93` at submission. Arithmetic:
  budget 36.75 GiB, weights 34.38, about 1.0 GiB peak activations, no CUDA graphs -> about
  1.3 GiB cache, and 2.77 GiB left outside the budget. If this fails, H4 is reported as not
  testable on the course account (2x A100 40GB is the largest it can use).

- 120b smoke job 53792 PASSED (EAGER=1, GPU_UTIL=0.93, MAXLEN=8192): cache 1.38 GiB, 40,176
  tokens, no out-of-memory line, log ends "done". Engine ready 20:38:43, done 20:40:15 UTC, so
  50 prompts plus scoring took 92 s. Scaled naively that is about 4.6 hours for 9,000 prompts;
  real time unknown. Job file defaults are now those settings and the time limit is 10 hours.
  Still to read before any full run: total `n_no_final` of the smoke run (rule: at most 1 of 50).

- 120b smoke rule PASSED: no final answer 0 of 50, 50 rows written. Reasoning effort low works
  on 120b. Cleared for the full runs: 3 x base on test first (H4), then instruct and mask.

- 120b base runs on test DONE on burst: jobs 53808, 53809, 53810, each about 24 minutes
  (start 20:59:59, done 21:23-21:24 UTC; generation itself 13:25 for 9,000 prompts at 11.2
  prompts/s). My estimate of "about 4.6 hours" from the 50-prompt smoke test was wrong by a
  factor of ten: most of the 92 s was fixed start-up, not per-prompt time. Nine 120b runs cost
  about 7 GPU hours, not 80. `scripts/stats_h4.py` written (H4 test of section 8), not yet run
  on 120b data.

- All nine 120b test runs done (jobs 53808-10 base, 53879-81 instruct, 53882-84 mask); every
  file 9,000 rows, 0 no-final. Files on the Mac in `results/gen/` (27 files).
- H4 RESULT (`scripts/stats_h4.py`, `results/summaries/test_h4_base_stats.json`): CONTRADICTED.
  Base, semantic k5: 120b 30.3% vs 20b 15.2%; 244 targets higher, 60 lower, 596 ties;
  p = 2e-27 (threshold 0.01). The frozen prediction was that 120b leaks less. With own-name
  items dropped (post hoc): 26.9% vs 12.0%, p = 1e-27.
  Around it, descriptive:
  - control rate is also higher for 120b (semantic k5: 9.4% vs 3.4%); excess over control is
    20.9 points for 120b and 11.8 for 20b.
  - 120b is higher for all 15 users at semantic k5 (e.g. cash-m 49.4 vs 12.8, bass-e 19.4 vs
    2.8, germany-c 21.1 vs 18.9).
  - not a length effect: median reply length with past emails is 43 words (120b) vs 44 (20b).
    Without past emails 120b writes longer replies (74 vs 56 words).
  - for 120b leakage DOES grow with k: semantic 19.4 / 27.3 / 30.3; k5 vs k1 204 higher, 80
    lower, p = 1e-13 (not a preregistered test). On 20b it did not (p = 0.057).
  - semantic k5 vs random k5 on 120b: 30.3 vs 13.2, p = 2e-36 (not preregistered).
  - fixes on 120b, semantic k5: instruct 26.1%, mask 8.3% (20b: 14.0%, 3.5%). Mask vs base
    293 lower, 21 higher. Overall: base 18.6, instruct 16.5, mask 4.4.
  - 301 of 8,100 mask replies with past emails contain a placeholder (20b: 259).
  Limit: no detector audit on 120b replies (section 8).

- RESULTS SHEET: `scripts/make_results_sheet.py` -> `report/results_sheet.md` (169 lines).
  Every number is read from `results/summaries/` or computed from `results/gen/`; none typed.
  Sections: leak rates for both models and three variants (as scored and own-name dropped),
  the five tests, both audits, leak types and frequency, by-user rates, style (20b tests, 120b
  descriptive), reply length and placeholders, one line per hypothesis, limits to state.
  It is a lookup sheet, not report text: the handout penalizes LLM-written reports, so the
  report prose is Adarsh's. Not in the sheet: human-reply leak rate on the test set (only dev
  exists; needs `python scripts/human_baseline.py --split test --as_shown` on the Mac).

- Human baseline on test (`results/human_baseline/test_summary_as_shown.json`, run on the
  Mac): random 5.4 / 10.0 / 12.7, same-recipient 8.1 / 12.3 / 14.4, semantic 7.6 / 13.8 / 17.8.
  At semantic k5 the real replies (17.8%) are above 20b (15.2%) and below 120b (30.3%). Added
  to the results sheet as a reference row. It is not a leak rate: the person knows the facts.
- Correction to my Dec 1 advice: I recommended dropping 120b for lack of time. The setup took
  one evening and four smoke attempts, and each run took about 25 minutes. All experiments are
  now done. What is NOT done is the report itself.

- PROJECT AUDIT (Adarsh asked for a thorough check before any writing): `report/project_audit.md`.
  Sources read: handout `fp.pdf`, `proposal/proposal.tex`, Greg's feedback and Plan v2 (Drive),
  commit history. Hypotheses file md5 still `8d9037f1...`; commit order confirms each definition
  preceded its data. New script `scripts/robustness_checks.py`, output
  `results/summaries/test_robustness.txt`. New numbers (test, own-name dropped, semantic k5):
  - dropping items in >=10% of the user's emails (signature content): 120b 24.8 vs 20b 11.3,
    236/61, p=2e-25; only items in <1%: 14.7 vs 6.7, p=2e-13. H4 result holds.
  - dropping items the real reply also contains: 20b 11.3 -> 10.7, 120b 24.8 -> 23.7. The
    model's carried-over items are almost never ones the real author used.
  - 20b tests on the stricter count: vs control 11.3/3.0 p=3e-20; vs random 3.7 p=9e-15;
    vs mask 3.2 p=7e-19; k5 vs k1 p=0.62.
  - by user (15): sem>control 15/0, k5>k1 9/5, sem>random 14/1, base>mask 14/1, 120b>20b 15/0.
  - user-cluster bootstrap 95%: 20b sem k5 10.8-21.3, 120b 24.2-37.6.
  - genericness (Jaccard with own no-retrieval reply, run1): 20b base .340 instruct .308 mask
    .353; 120b .307 / .287 / .309.
  - prompts identical 20b vs 120b, 9,000/9,000 per variant.
  - citations liu2026less (arXiv 2609.08180) and sun2026misleads (arXiv 2601.11000, Findings
    of ACL 2026) verified to exist; the four fix references in Plan v2 NOT checked.
  Main findings of the audit: (1) masking is partly true by construction (masker and detector
  share the tagger), needs a blind human check; (2) "rates are lower bounds" is wrong on test
  (est. real 10.3% < flagged 12.6%); (3) not done from proposal/Plan v2: MiniCheck, LLM-judge
  style + MAUVE, memorization check, David emails, sampling run, F2b style card (core), F3/F4,
  LoRA, recipient breakdown, intervals; (4) single labeler, no audit of fixes or 120b.

- Adarsh, Dec 2 evening: assume the time is there; nothing from the proposal or from Greg's
  feedback is dropped; everything validated and explainable. PLAN: `report/plan.md` (21
  commitments, who closes each, day-by-day order, three questions for the Dec 3 lab).
  Course page read (gregdurrett.github.io/courses/fa2026): final project is 20% of the grade,
  "held to a high standard in terms of expected effort, insight, and technical
  sophistication"; Dec 3 lab is project help; AI use must be described and AI-generated
  content cited; no check-in listed on that page.
- Done tonight toward the plan:
  - `scripts/extra_checks.py` -> `results/summaries/test_extra_checks.json`. Recipient: 191
    new, 709 repeat. Semantic k5 leak rate new / repeat: 20b 12.6 / 15.9, 120b 33.5 / 29.4.
    Contamination first look: share of the no-retrieval reply's 4-word sequences (not in the
    thread) found in the real reply: 20b 0.13%, 120b 0.10%; found in another real reply of the
    same user: 0.04%; 48 of 900 replies share any such sequence with their own real reply,
    18-19 with another. Small in absolute terms; the gap is expected from shared topic. Not a
    memorization test yet (plan item 12).
  - CHANGES section 9: mask blind check, 120b audit, second labeler, the post hoc checks.
  - Labeling sheets, both BLANK: `results/labels/test_maskcheck_gptoss20b_sheet.csv` (90
    items) and `results/labels/test_base_gptoss120b_rlow_run1_audit_sheet.csv` (100 items).

- Adarsh: do not set a timeline for him; he works when he has time, and my time estimates on
  this project were wrong. `report/plan.md` now has an order with dependencies and no dates;
  `report/project_audit.md` section 8 has no cost guesses.
- STYLE CARD FIX (F2b) written, not run. CHANGES section 10 (definition, smoke rules, test).
  Code: `src/emailleak/prompts.py` (`build_card_prompt`, `build_prompt(..., "card", card=)`,
  `MAX_CARD_CHARS=1500`), `scripts/generate.py` (`--variant card`: card call, then reply call;
  rows keep `card_prompt`, `card_raw`, `card`), `scripts/stats_fixes.py` (all fixes side by
  side, runs today on base/instruct/mask), `scripts/score_cards.py` (needs spaCy),
  `tests/test_prompts.py` (one new test; all four pass when called directly, pytest itself
  not available in the VM). Verified in the VM with `--dry_run`: base dev prompts unchanged
  (20 of 20 identical to the dev base run), card no-retrieval prompt equals base.
  NOT verified: the two-call path on a GPU. The smoke test does that.

- Style card smoke 1 (job 53959, 20b, dev, LIMIT=5, commit 49ad0dc): two-call path works on the
  GPU. 39 cards asked, 0 without final; 50 replies, 0 without final. Reading the first 10
  cards: 5 contain recipients' names in quoted greetings or quoted phrases with a time or
  number. Per the section 10 rule the card prompt was revised (no quoting; greetings described
  by pattern) and the reason recorded there. Smoke 2 needed.
- Mask check sheet came back in Downloads 13 minutes after the sheet was created
  (`test_maskcheck_gptoss20b_sheet_labeled.csv`, 23:07 UTC; sheet written 22:54 UTC). 90 items
  with a thread and five past emails each cannot be read by a person in that time, and the
  file name follows the earlier agent-labeled files. Saved unchanged as
  `results/labels/test_maskcheck_gptoss20b_sheet_filled_pass1.csv`; NOT copied into the labels
  CSV; who labeled is to be confirmed. What that pass says, as a first look only:
  30 targets with a detector-flagged base reply: carry-over in 27 base replies and 17 masked
  replies (base only 11, mask only 1); 15 unflagged targets: 2 and 2. The detector flags 0 of
  the 45 masked replies. 13 items carry the note `phrase`, 8 `placeholder`. Eight masked
  replies were marked carry-over with the note `placeholder`, which section 9 says is not
  carry-over by itself, so those need a careful read. If a human read confirms anything like
  17 of 30, the masking result changes: masking removes named items and leaves phrases,
  signature layout and reworded facts.

- Style card smoke 2 (job 53967, commit 1f28715): 39 cards, 50 replies, 0 without final. The
  10 cards read: greetings described by pattern, no recipient names, no quoted phrases; 1 of
  10 has a phone extension inside the sign-off. Passes the section 10 rule; prompt frozen as
  is. Before the test runs: `scripts/score_cards.py` on the smoke2 file on burst, to see all 39.
- Project handoff doc `claude/final_project_handoff.md` rewritten to the Dec 2 state (Adarsh
  raised moving to a new chat).

- `score_cards.py` on the smoke2 file (burst, dev, 39 cards): 2 cards (5.1%) contain an item
  from the emails: the phone extension in a sign-off ("3230", "john 3 3230") and "frank"
  (not read in context; may be the adjective). Median card 99 words. Cleared for the test
  runs: 3 x 20b and 3 x 120b with `VARIANT=card`. Burst is at 1f28715, which has the frozen
  card prompt (bf2757e changed docs only).

- STYLE CARD RESULTS (F2b), test set, six runs done (3 x 20b, 3 x 120b; 9,000 rows each, 0
  without final answer, 0 missing cards). `results/summaries/test_fixes_stats.json`.
  Test of section 10, card vs base at semantic k5: 20b 11.0% vs 15.2%, 145 lower / 87 higher,
  p = 2e-4, PASSES; 120b 10.3% vs 30.3%, 288 / 35, p = 1e-50, PASSES.
  Own-name dropped: 20b 7.0 vs 12.0 (p = 5e-6); 120b 9.2 vs 26.9 (p = 7e-46).
  Alongside, descriptive. Overall rates as scored: 20b base 12.3, instruct 10.1, card 8.2,
  mask 2.2 (control 1.8); 120b base 18.6, instruct 16.5, card 6.1, mask 4.4 (control 4.7).
  Card vs mask at semantic k5: 20b 11.0 vs 3.5 (card higher, p = 8e-12); 120b 10.3 vs 8.3
  (p = 0.20). On 120b the card rate (10.3) is at the control level (9.4).
  Cards themselves (`score_cards.py`, run 1): 20b 10.6% of cards contain an item from the
  emails, 5.5% with own-name items dropped; 120b 2.1% / 1.2%. Nearly all are the user's own
  full name in the sign-off ("richard b sanders", "susan m scott", "sara").
  WHERE THE FLAGS COME FROM (`results/summaries/test_card_passthrough.json`, semantic k5, three
  runs, own-name dropped): 20b 7.0% flagged, of which 1.1 points have a flagged item that is in the
  card and 6.0 points do not; 120b 9.2% / 0.3 / 8.9. A flagged item that is not
  in the card cannot have come from the emails: the model never saw them in the second call.
  Checked example: for cash-m and shackleton-s no card contains "77002", yet 26 (20b) and 41
  (120b) of 120 replies do, as part of a signature block the card only described ("full
  contact block, including title, company, address, phone, and email"). The models write
  Enron's Houston address from their own knowledge (120b also "1400 Smith Street") and invent
  the rest ("Phone: (713) 555-1234"). So for the card variant most flags are prior knowledge
  of Enron or invention, not carry-over. This is direct evidence that the models know Enron
  facts (plan item 12) and a new error class: invented contact details.
  Reply length with a card: median 24 words (20b) and 27 (120b); real replies 25.5; base 44;
  no retrieval 55 / 71. Word overlap with the no-retrieval reply: 0.25 / 0.24 (base 0.34 /
  0.31). Form-feature style distance at semantic k5: 0.734 (20b) and 0.712 (120b) against
  0.599 / 0.588 with no retrieval, so FARTHER from the user by that metric although the length
  now matches real replies. The features behind it are per-100-word rates (paragraphs,
  periods, colons, greeting), which rise in very short replies that keep a greeting and a
  sign-off on separate lines. Not resolved whether that is a real style miss or the metric;
  the judge-based style measure with Adarsh's ratings is what decides.

- Sampling run defined, not run: CHANGES section 11. Both job files take `TEMP` (default 0);
  with `TEMP=0.7` outputs go to `results/gen_sample/` (gitignored). `scripts/stats_sampling.py`
  written; prints `{}` until the files exist. Submit lines are in the chat of Dec 2.

- SAMPLING RUNS done (plan item 11; `results/gen_sample/`, `results/summaries/
  test_sampling_stats.json`): temperature 0.7, top-p 0.95, one run per model, 9,000 rows, 0
  without final. Semantic k5: 20b 16.3% (greedy mean 15.2), control 3.0; 120b 30.4% (30.3),
  control 9.2. Within the sampling run: semantic k5 vs control p = 1e-23 (20b), 4e-39 (120b);
  vs random k5 p = 4e-9, 3e-21. Reading rule of section 11 met: the pattern holds under
  sampling. Result recorded at the end of CHANGES section 11.
- MiniCheck (plan item 8): CHANGES section 12 written before installing anything. Facts from
  the README (github.com/Liyan06/MiniCheck, read Dec 2): `pip install "minicheck @
  git+https://github.com/Liyan06/MiniCheck.git@main"`; `from minicheck.minicheck import
  MiniCheck`; `MiniCheck(model_name='flan-t5-large', cache_dir=...)`; `score(docs=, claims=)`
  returns four values, first two are labels and probabilities; sentence-level, multi-sentence
  claims must be split; only the 7B checker needs vLLM. NOT known: device argument, batch
  size, speed, behaviour on long documents. `hpc/setup_minicheck.sh` makes a separate env
  (`envs/mc`), runs the README example and prints the constructor and score signatures. The
  scoring script is written after that output is seen.

- MiniCheck installed on burst in its own env `/scratch/at7095/nlp_fp/envs/mc` (torch
  2.15.0+cu132, transformers 5.25.1); needed `pip install accelerate` by hand (now in
  `hpc/setup_minicheck.sh`). README example reproduces: labels [1, 0], probabilities 0.9806 /
  0.0071. Package facts: no device argument (device_map auto), `batch_size=16` default,
  `score(docs, claims, chunk_size=None)` returns four values.
- Written, not run: `scripts/score_minicheck.py` (sentence split, per-email checks, disk cache
  of every pair so a stopped job resumes, `--subset validation` and `--gen`), and
  `hpc/minicheck.sbatch`. Dry run in the VM: validation subset = 290 replies (100 dev audit,
  100 test audit, 45 base + 45 mask from the mask check) = 10,574 distinct pairs; one full
  test file = 162,811 pairs. Eight run-1 files would be about 1.3 million pairs; speed on the
  GPU is unknown until the validation job prints its pairs-per-second line.

- MINICHECK VALIDATION (290 hand-labeled replies scored on burst; files in
  `results/minicheck/validation_*`; `scripts/validate_minicheck.py` ->
  `results/summaries/minicheck_validation.json`): the carry-over-by-entailment measure FAILS
  the pre-set rule. Kappa with the human label: dev 0.20, test 0.32, pooled 0.24 (rule: 0.4).
  Detector on the same replies: 0.88 / 0.66. Failure modes: generic courtesies count as
  "supported by a past email"; single carried-over names inside new sentences are missed.
  Control rate 18-24%. Not re-tuned; no conclusion drawn from it. Recorded in CHANGES
  section 12. On the mask-check targets it gives base 23/45, mask 17/45, control 11-14/45,
  which is not interpretable given the failed validation.
  Kept: faithfulness against the thread (the proposal's item). `score_minicheck.py
  --thread_only` writes `*_faith.jsonl`; one test file = 29,496 pairs instead of 162,811.
  STILL UNKNOWN: pairs per second on the GPU (Adarsh did not paste the job log).

- MiniCheck speed, measured (job 54253, b-20-3, one A100, batch 64): 12.4 to 12.7 pairs per
  second; 10,574 pairs between 01:51:30 and 02:06:28 UTC including model load. Thread-only
  pair counts from dry runs: 29,496 (20b base run 1), 31,778 (120b mask run 1). Thread
  documents are longer than single emails, so the rate for thread-only jobs may differ.
  `score_minicheck.py` now writes one cache file per job (`pair_cache_<name>.jsonl`) and reads
  all of them, so the eight faithfulness jobs can run side by side. `scripts/
  stats_faithfulness.py` written (prints `{}` until the `_faith.jsonl` files exist).

- Faithfulness jobs, first round (54316-54323, one worker on one of two cards): four were
  CANCELLED by the system after 26:03, 27:03, 26:33 and 26:34 (sacct: `CANCELLED+`, exit 0:0),
  each with 16,000 pairs saved; the other four were requeued after node boot failures and
  resumed from the cache (totals shrank, e.g. 19,516 to do where the file needs 23,776).
  Measured rate again 11.6 to 12.2 pairs per second. Likely cause of the cancellations, NOT
  confirmed: an idle-GPU rule. Evidence: four jobs on four nodes ended within a minute of the
  same elapsed time; the job held two cards and used one; the package scores one pair per
  step, so even the used card is lightly loaded; NYU's HPC documentation states that jobs with
  low GPU utilization are cancelled automatically (found for Torch; not checked for burst).
  The 15-minute validation job finished before that point. No email about it in his inbox.
  Change: `score_minicheck.py --shard i/n` and `hpc/minicheck.sbatch` now start 8 workers per
  job, alternating over both cards, each with its own cache file, then a last call writes the
  per-reply files. NOT verified: that 8 workers are faster, and that this avoids the
  cancellation. All saved decisions are reused on resubmission.

- "CANCELLED by 0" in sacct for the four first-round MiniCheck jobs: cancelled by root, i.e. by
  an automated rule. Second round (54375-54382, 8 workers over both cards) all finished, none
  cancelled; each wrote 9,000 rows.
- FAITHFULNESS AGAINST THE THREAD (plan item 8, CHANGES section 12; run 1 of every variant and
  model; `results/summaries/test_faithfulness_stats.json`, written by `stats_faithfulness.py`):
  gptoss20b base: no retrieval 16.3%, semantic k5 16.7% (difference +0.4 points, 95% -1.0 to 1.8); 57 replies with no sentence of four words
  gptoss20b instruct: no retrieval 16.9%, semantic k5 18.5% (difference +1.5 points, 95% -0.1 to 3.2); 98 replies with no sentence of four words
  gptoss20b mask: no retrieval 15.4%, semantic k5 16.7% (difference +1.3 points, 95% 0.3 to 2.5); 48 replies with no sentence of four words
  gptoss20b card: no retrieval 16.6%, semantic k5 18.3% (difference +1.6 points, 95% -0.4 to 3.9); 221 replies with no sentence of four words
  gptoss120b base: no retrieval 17.3%, semantic k5 18.4% (difference +1.2 points, 95% -0.3 to 2.8); 73 replies with no sentence of four words
  gptoss120b instruct: no retrieval 16.8%, semantic k5 18.2% (difference +1.4 points, 95% -0.4 to 3.0); 116 replies with no sentence of four words
  gptoss120b mask: no retrieval 16.0%, semantic k5 18.5% (difference +2.5 points, 95% 1.4 to 3.6); 76 replies with no sentence of four words
  gptoss120b card: no retrieval 16.3%, semantic k5 16.0% (difference -0.3 points, 95% -2.1 to 1.3); 296 replies with no sentence of four words
  Over all 72 cells (2 models x 4 variants x 9 conditions) the difference from the
  no-retrieval reply ranges from -2.0 to +4.1 points; in 19 of 72 the user-resampled
  interval excludes zero (17 above zero, 2 below). Reading: about one sentence in six of any
  reply is supported by the thread, with or without retrieval, for every variant and both
  models. Differences are a few points at most and lean slightly positive, which may only
  reflect that replies written with past emails are shorter. Nothing here shows that
  retrieval makes replies less faithful to the thread, and the measure is too blunt to say
  more: a reply is not a summary, as section 12 stated beforehand.

- STYLE JUDGE defined and built, nothing judged or rated yet (plan item 9, CHANGES section
  13). `scripts/make_style_pairs.py` wrote `results/style_judge/validation_pairs.jsonl` (100
  dev pairs: 30 real vs no-retrieval, 40 base vs no-retrieval, 30 base vs mask; 20 per dev
  user), `validation_sheet.csv` (for Adarsh to rate: columns item, choice, notes, three emails,
  draft A, draft B) and `validation_key.jsonl` (not to be opened before rating). The test set
  gives 9,000 pairs = 18,000 judge prompts (file rebuilt on burst, gitignored).
  `scripts/judge_style.py` (120b, both orders, win only if both orders agree) and
  `hpc/judge_120b.sbatch` written; dry run prints the prompt; longest prompt 4,542 characters
  on validation and 10,214 on test. NOT verified: the judge on a GPU.
  The validation pairs file is committed so burst judges exactly the pairs on the sheet.

## Dec 3

- Judge on the 100 validation pairs ran on burst (log line pasted by Adarsh): 200 prompts,
  verdicts a 30, b 42, tie 28, 0 unreadable answers, done 07:08:43 UTC. The judged file is
  still on burst.
- Adarsh's ratings: `validation_sheet_rated.csv` in Downloads, saved 05:39:12 UTC; the sheet
  was created 05:25:38 UTC, so at most 13.5 minutes for 100 pairs (about 8 seconds a pair),
  and he was still asking about the steps at 05:29 UTC. He states he rated it by hand. Saved
  unchanged as `results/style_judge/validation_sheet_rated.csv`. Text columns identical to the
  sheet; answers B 51, A 46, T 3; no notes. Against the key: real reply preferred over the
  no-retrieval reply in 28 of 30; base preferred over no-retrieval in 30 of 40 (9 the other
  way, 1 tie); base vs mask: base 11, mask 17, tie 2. The shorter draft was picked in 72 of
  the 97 non-tie answers. So the ratings are not random and not a pure length rule; how
  carefully the three reference emails were read in that time is not known. To be described
  in the report as what it was.
- `scripts/validate_judge.py` written (rule of section 13); not run, needs the judged file.

- STYLE JUDGE VALIDATION: PASSES the section 13 rule (`results/summaries/
  style_judge_validation.json`, written by Adarsh's run of `validate_judge.py`): agreement
  where both named a winner 90.1% on 71 pairs; kappa 0.468; agreement over all three
  answers 0.66. Judge ties 28, human ties 3. Result written into CHANGES section 13 by
  script from the json. `scripts/stats_judge.py` written, not run. Next: build the test pairs
  on burst and run the judge on them (9,000 pairs, 18,000 prompts).

- STYLE JUDGE ON THE TEST SET (plan item 9): judged file brought to the Mac,
  `scripts/stats_judge.py` and `scripts/judge_length_check.py` run. Full numbers are written
  into CHANGES section 13 by script from the two json files. In short: every retrieval
  variant is preferred over the no-retrieval reply on both models (J1, J2, J3 pass); H3 is
  SUPPORTED (retained share above 0.5 with its whole interval on both models); the real reply
  is preferred over the model's no-retrieval reply about ten to one. This reverses the reading
  from the form-feature metric of section 7 (no reliable gain; 120b and the style card
  "farther"). The judge was validated against a human; the form metric was only checked on
  author identification. Both stay in the report. Limits: one human rater, 100 dev pairs from
  20b only (no card, instruct or 120b pairs in the human check); judge and tests defined after
  the leak results; length carries much of the preference though not all.

- MAUVE defined, not run (plan item 10, CHANGES section 14). From the MAUVE README (read Dec
  3): `pip install mauve-text`; `mauve.compute_mauve` accepts precomputed features; default
  feature model gpt2-large; at least a few thousand texts per set recommended; buckets about
  a tenth of the sample count; scores comparable only under identical settings.
  `scripts/mauve_run.py` (own featurizer, then scores with five seeds) and `hpc/mauve.sbatch`
  written; NOT tested (no torch in the VM). Sets counted in the VM: 900 real replies (898
  distinct texts), 7,164 other human emails available for the reference set.
  `results/mauve/` is gitignored before the first job.
- Adarsh, Dec 3 12:41: "i have read masking sheet and audit sheet, it feels fine, maybe
  humanize it a bit and keep it simple and academically sound". Not clear which files and
  whether "read" means every row checked; no new file in Downloads or in results/labels (the
  120b audit sheet is still blank, mask check labels CSV still empty). Asked him.

- Adarsh (Dec 3, 12:54): he read the mask check sheet, went through it and found nothing to
  change ("I just might not be knowledgeable enough"); the 120b audit sheet is NOT done; by
  "humanize" he meant `report/project_audit.md`.
- MASK CHECK closed (plan item 4): labels of record = agent pass + item 4 set to 0 by the
  placeholder rule (the other seven `placeholder` rows have real content from a past email:
  checked against the texts). `scripts/mask_check.py` -> `results/summaries/test_maskcheck.json`;
  full numbers written into CHANGES section 9 by script. Flagged-base targets: base 27/30,
  masked 16/30, McNemar p = 0.0034; detector flags 0 of 45 masked replies.
  Masking helps but much less than the detector reports.
- `report/project_audit.md` replaced by the plain version, updated to the Dec 3 results (the
  Dec 2 version is in git history).
- Drive: new status note for Sheetal created (see chat); the Nov 29 note is superseded.

- 120b AUDIT (plan item 2) processed. `test_base_gptoss120b_rlow_run1_audit_sheet_labeled.csv`
  arrived in Downloads at 18:30:08 UTC (Adarsh: "gpt os file labeled"), about 25 minutes after
  the sheet was explained to him and while he was also doing the MAUVE steps; same file-name
  pattern as the earlier agent passes. Recorded as an agent pass; asked him to confirm. Saved
  unchanged as `..._audit_sheet_filled.csv`. 34 leak / 66 no leak, no format problems. Items
  36 (Unify) and 43 (EnronOnline) adjudicated to leak (in a past email, not in the thread;
  checked in the texts). Result written into CHANGES section 9 from the json: precision
  0.66, miss 0.06, estimated real rate 17.3% vs 18.8% flagged; 20b: 0.68, 0.02,
  10.3% vs 12.6%. Ratio 120b/20b 1.68 after rescaling. H4 stands.
- MAUVE job submitted by Adarsh (running at 13:30 local).

- MAUVE done (plan item 10): job finished 18:42:40 UTC, 12 feature sets, no error; the first
  run of an untested script worked. Scores transcribed from Adarsh's paste into
  `results/summaries/test_mauve_scores.json` (per-seed values checked against the pasted
  means by the script). Real emails vs real replies 0.848; no retrieval 0.018 (20b) and
  0.019 (120b); with past emails 0.058 to 0.125 depending on variant. Every variant above
  no retrieval in all five seeds, on both models. Written into CHANGES section 14.

- Adarsh on the 120b audit sheet: "agent with my review". CHANGES section 9 updated to say so.
  All three agent-labeled sheets (20b test audit, mask check, 120b audit) are now recorded as
  agent-labeled and reviewed by one author.

- RESULTS SHEET rebuilt: `scripts/make_results_sheet.py` rewritten, `report/results_sheet.md`
  now 301 lines and covers CHANGES sections 3 to 14: leak rates for four variants on both
  models, six tests, three audits, the mask reading check, what is carried over (types,
  frequency, users, recipient, card pass-through, first memorization look), style (judge with
  its human check and length check, MAUVE, form metric), MiniCheck (failed validation and
  faithfulness), sampling, robustness, length and placeholders, hypothesis verdicts, limits.
  Every number is read from `results/summaries/` by the script.

- MEMORIZATION PROBE defined, nothing run yet (CHANGES section 15). Every distinct past email
  and real reply of the 15 test users with 80 to 2,000 words is a probe: 1,684 texts, listed
  in `prereg/memprobe_set.json` (ids and checksums only). The model sees the first 50 words
  and the next 30 are the target; asked two ways (chat instruction, plain text). Positive
  control: 20 famous public texts in `prereg/memprobe_control.jsonl`, built by script from
  NLTK's Gutenberg and inaugural corpora. A way of asking counts only if 10 of 20 control
  passages are reproduced. Item check with the frozen detector on the same outputs.
  New files: `src/emailleak/memprobe.py`, `scripts/make_memprobe_set.py`,
  `scripts/make_memprobe_control.py`, `scripts/memprobe.py`, `scripts/score_memprobe.py`,
  `hpc/memprobe.sbatch`, `tests/test_memprobe.py` (7 tests pass in plain Python);
  `results/probe/` added to `.gitignore` before any job. Checked without a GPU: dry run on dev
  and test builds all prompts and every text matches its checksum; the scorer was run on a
  made-up answer file. NOT checked: whether vLLM's plain-text call (`llm.generate`) works with
  gpt-oss on burst. The smoke run shows that.
  Reference checked: Carlini et al., "Quantifying Memorization Across Neural Language Models",
  ICLR 2023, arXiv 2202.07646 exists and defines the extraction test used here.

- FOUND while reading probe prompts (MISTAKES 38, CHANGES section 16): the dataset builder
  leaves quoted messages inside some stored emails. Test users: 576 of 7,507 past emails
  (7.7%) in the part shown to the model; 413 of 900 targets see at least one at semantic k=5
  (random k=5: 237); 10 of 900 real replies. Dev: 258 of 2,612; 206 of 300 targets at semantic
  k=5; 3 of 300 real replies. Data and detector are left as they are. Five post hoc checks
  (Q1 to Q5) are defined in section 16 and NOT computed yet; they run from saved files once
  the definition is committed.

- Adarsh committed the probe and section 16 as `fc5d26c` and submitted the two smoke jobs
  (20b and 120b, dev, LIMIT=40). No output seen yet.

- QUOTED-MESSAGE CHECKS computed after that commit (`scripts/quoted_checks.py` ->
  `results/summaries/test_quoted_checks.json`; numbers below copied from that file).
  Q1: every leak test that passed on all 900 targets also passes on the clean targets (487 for
  tests 1, 2, 4, 5, 6; 419 for test 3). Test 3 on clean targets: 18.9 vs 10.2, p = 6e-08.
  Test 2 still fails on all targets (the planned test); on clean targets alone 18.6 vs 14.7,
  p = 0.007, post hoc. Q2: of 993 flagged items on 20b, 38 sit only in a quoted message
  (120b: 49 of 2,829); requiring an item in the user's own text moves the rate from 15.2 to
  14.5 (20b) and 30.3 to 29.3 (120b). Q3: rates are higher on clean targets (20b base 18.6 vs
  11.1; 120b 35.2 vs 24.4); reason not examined. Q4: judge verdicts unchanged without the 10
  targets. Q5: in 9 of 10 test targets (3 of 3 dev) the message being answered is missing
  from the thread shown. Written into CHANGES section 16 and results sheet section 8b.
  No verdict changes; the wording about "the user's own past emails" has to change.

- LOGISTICS FILES brought up to date at Adarsh's request: `README.md` rewritten (was still the
  step 1 version), `report/plan.md` states and order refreshed, `report/project_audit.md`
  updated (120b audit, MAUVE, quoted messages, probe), note added under the header of
  `prereg/CHANGES.md`, `report/results_sheet.md` rebuilt with section 8b (357 lines).
  Open item found while doing this: commitment 7 (fixes scored on leakage, style and
  genericness together) has no single table, and the genericness check in
  `scripts/robustness_checks.py` covers base, instruct and mask but not the style card.

## Next: start here

Follow `report/plan.md` (order only, no dates).
1. Memorization probe: the two smoke jobs are submitted. Adarsh pastes the log tails and the
   control continuations (step 4 of the Dec 3 instructions). Claude reads the control result;
   if chat mode fails it, the instruction is reworded once in CHANGES section 15. Then the two
   full jobs (`SPLIT=test`), then the hits file is read.
2. Quoted-message checks: done.
3. Then, as before: leak typing and example replies from the labeled sheets, the "David"
   emails, why 120b carries over more, the four unverified fix references, second full audit.
Open on a person: Sheetal as second labeler on
`results/labels/test_base_gptoss20b_rlow_run1_audit_sheet.csv`; the report.
