# Project audit, plain version (updated Dec 3, afternoon; status table updated Dec 4; design points added Dec 5)

This replaces the Dec 2 audit. It says what we promised, what we did, what the results are, and where the project is still weak. Numbers come from the files in `results/summaries/`.

## The question

When a model writes an email reply and we show it some of the user's past emails, does the reply sound more like the user, and does it also pick up details from those past emails that have nothing to do with the new thread?

## What we found

1. **Past emails add outside details.** With five similar past emails in the prompt, 15.2% of replies from the smaller model contain a name, number or date that came from a past email and is not in the thread. Without past emails the same check gives 3.4%.
2. **Similar emails do it more than random ones.** 15.2% against 7.8%.
3. **More past emails did not mean more carry-over on the smaller model.** One email gave 13.3%, five gave 15.2%, and the difference could be chance. On the larger model the rate did rise with more emails.
4. **The larger model carries over about twice as much.** 30.3% against 15.2%. We predicted the opposite.
5. **Past emails do make the reply sound more like the user.** A judge model compared replies with and without past emails. It preferred the reply written with past emails far more often than the plain one, on both models. On a check set of 100 pairs the judge and a human rater both named a winner in 71; in those they agreed nine times in ten. Counting ties as answers, they agreed on 66 of 100.
6. **Hiding names and numbers in the past emails keeps the style.** About 88% of the style gain remains on the smaller model and 97% on the larger one.
7. **A short description of the user's style works too.** If the model only sees a description of how the user writes, the reply still sounds like the user, and far fewer details are flagged. On the smaller model the drop is clear across emails but not across people (11 of 15).
8. **On a second set of emails the effect is mostly a borrowed name in the greeting.** On three other people's emails the smaller model copies a recipient's first name from a past email when the instruction names nobody. Beyond that nothing is detectable.
9. **Fine-tuning carries details over too (stretch goal, one small model).** A model fine-tuned on a user's past emails puts details from them into 22.3% of replies (3.2% for the plain model against the same emails). A model fine-tuned on another user's emails gives 15.8%, so most of this is general Enron material. The judge prefers the fine-tuned reply over the plain one in 673 of 900 cases and loses 68.
10. **A fix at decoding time works on the small model (stretch goal).** Lowering, while the reply is written, the score of words that the past emails made likelier cuts flagged replies from 16.0% to 7.1% and keeps 94% of the judged style gain (range 72% to 123%). It does not remove carry-over (1.3% without past emails), and compared directly the judge leans slightly to the reply without the fix.

## What holds up well

- The hypotheses were written down and frozen before the first full run. Every later measure was defined in `prereg/CHANGES.md` before its data existed.
- The main tests were chosen on five development users and run on fifteen different users.
- Each condition was run three times, because the model does not give identical output twice even at temperature 0.
- The results mostly hold user by user: the direction is the same for 14 or 15 of the 15 users in leak tests 1, 3, 4 and 5 and for the style card on the larger model. For the style card on the smaller model it is 11 of 15, and for the test that failed (more emails, more carry-over) 9 of 15. With the user as the unit of the test, the first five still hold, and each of them also passes when any one user is left out (CHANGES 25, D2).
- They also hold under sampling instead of greedy decoding.
- They hold when we remove anything the real reply also contains.
- The larger-model result also holds when we leave out replies whose only carried-over items are the writer's own signature block. But about half of the gap between the two models at semantic k=5 is such replies (CHANGES 20). An earlier version of this list said the results hold "when we remove signature content". That check removed very little signature material (MISTAKES 39).

## Where the project is weaker

- **The detector is imperfect.** On the test set about one flag in three is wrong. Almost all of those are the user's own nickname in the sign-off ("Jim" for James). We did not change the detector after freezing it. We report the numbers as scored and again with those items removed. The conclusions are the same both ways.
- **The masking result is partly built in.** The tool that hides names in the past emails and the tool that looks for names in the reply are the same tool. So masking removes exactly what the detector can see. A separate check by reading 90 replies suggests that many masked replies still carry over phrases and signature layouts that the detector misses. That check was labeled by an AI agent and reviewed by one author.
- **The audit of the larger model was not a blind human pass.** The detector was checked on 100 replies of each model. Precision is about two in three on both (0.68 and 0.66). The two test-set sheets were labeled by an AI agent and reviewed by one author.
- **Some past emails are not only the user's own words.** The dataset builder missed one quoting format, so 7.7% of the stored past emails still have the other person's message attached, and so do 10 of the 900 real replies. We found this on Dec 3, after every run. We reran the leak tests on the targets that see no such email. Every test that passed also passes there. The test on the number of emails, which did not pass on all targets, is below its threshold on that subset (18.6% against 14.7%, p = 0.007); that is a subset chosen afterwards and the verdict of record stands. Almost all flagged items (over 96%) sit in the user's own text. The report must describe the past emails accurately.
- **The dataset cannot be rebuilt exactly.** The builder keeps the first copy of a duplicated email, and which copy comes first depends on the order in which the filesystem lists folders. A rebuild on Dec 4 gave the same data except for 17 of 10,119 past emails and 1 of 1,200 targets, which came out as the other copy (same text, another date). Every result uses the files of the first build, which are pinned by checksums.
- **No valid memorization test.** We built a probe that asks a model to continue the first 50 words of a text and ran it on 1,684 test-user emails. It failed its own check on famous public texts: the smaller model gets most of them wrong, and the larger one refuses speeches and almost every email. So we cannot say the emails are not memorized. What the probe did show: by its rule one email counted as continued with specific words, and read, that match is a stock closing phrase; no email was continued with words only it could supply, and where the smaller model tried it invented names, numbers and signatures. The case that carried-over details come from the past emails rests on two other things: the no-retrieval replies rarely contain those details, and hiding them in the past emails removes most flags.
- **All human judgments come from one person.** There is no second labeler, so we cannot report agreement between two people. Eight labeling passes involved an AI agent: four were done by an agent and reviewed by that person (the two test-set audits, the masking check, the leak types), and four were done by that person with an agent's help or check (the detector audit on the development users, the audit on the second dataset, the 45 decisions of the fit-the-thread labels, the reading sample of the adapters). In the fit-the-thread labels, 44 of the 45 decisions took the label of Claude's second pass.
- **"Carried over" is not the same as "wrong".** We show that details move from past emails into replies. The leak rate does not say whether those details are out of place in the new thread. The same check run on the replies the users really sent flags them about as often as the smaller model's replies, or more: with five similar past emails 17.8% of real replies against 15.2% of the smaller model's, and 13.4% against 9.4% when nickname false alarms and signature-only replies are left out. A person's own reply also shares names and places with their earlier emails. So the rate alone does not show the smaller model doing something a person would not. (The larger model is above the real replies in every way of counting. With one or three past emails the smaller model is above them too; the real-reply rate grows with the number of emails and the model's does not.) What does separate model and person: without past emails the model's rate is 3.4%; the model's flags mostly fall on other emails than the person's; nine in ten flagged replies carry something the real reply does not have; and the model's details are more often phone numbers and other numbers (CHANGES 25, D4). Whether a carried-over detail fits the thread was read by hand for 100 flagged replies, 50 per model (CHANGES 25, D1): 31 hold a detail that is out of place in the thread (20 of the smaller model's 50, 11 of the larger model's 50), 43 only the writer's own standing details such as a signature block, 8 only details that fit the thread, 6 could not be told and 12 carried nothing over. So about three in ten flagged replies hold a detail that is out of place (interval 22.8 to 40.6%), and the report does not say that most do: the 95% interval of that share is 27.6 to 53.8% for the smaller model and 12.8 to 35.2% for the larger. These labels are a judgment. Two passes (Adarsh, Claude) gave the same label in 55 of 100 replies (kappa 0.39). In the other 45 Adarsh chose between the two labels and took Claude's in 44, so the counts above are Claude's pass in all but one reply. Adarsh's own first pass has 34 of 100 as out of place (18 and 16 of 50). Both passes put it at about a third and at fewer than half for either model; they differ on which model has more, so no difference between the models is claimed from these labels.
- **The tests count 900 emails, but they come from 15 people.** Replies written for one person are not independent, so the very small p-values overstate the evidence. Counted with the person as the unit (CHANGES 25, D2), tests 1, 3, 4 and 5 and the style card on the larger model still hold, and none of them depends on a single person. The style card on the smaller model does not hold that way: it lowers the rate for 11 of 15 people, and the average difference per person (4.2 points) could be zero.
- **The detector does not see the subject line.** The model is shown the subject line with the incoming email; the detector compares the reply with the thread text only. Counted (CHANGES 25, D3), this touches 4 of 410 flagged replies of the smaller model at five similar emails and changes no result.
- **Two measures we tried did not work.** A fact-checking model could not tell carried-over sentences from ordinary ones, so we do not use it for that. A simple style score based on length and punctuation was too coarse and disagreed with the judge.

## What we promised and where it stands

| Promised | Status |
|---|---|
| Leak rate against a no-retrieval baseline, three retrieval types, 1, 3 and 5 emails | Done |
| Detector accuracy from hand labels | Done for both models (test sheets agent-labeled, reviewed) |
| Stated hypotheses with a surprising outcome for each | Done |
| A fix | Done: instruction, masking, style description |
| Both model sizes | Done |
| One run with sampling | Done |
| Faithfulness with MiniCheck | Done: no difference between conditions |
| Style judged by a model and checked against our own ratings | Done |
| Breakdown by type of detail, how common it is, and recipient | Done |
| MAUVE | Done: every variant is closer to real replies than no retrieval |
| Memorization check | Run. The probe failed its own check, so it is not a valid test; by reading it found nothing memorized (one hit by its rule, a stock closing phrase) |
| Types of leak counted in a sample | Done: 71 audited leaks typed (agent-labeled, reviewed; CHANGES 17) |
| Example replies for each finding | Shortlist written; the authors pick when writing |
| Second human labeler | Not done |
| Audit of the larger model | Done (agent-labeled, reviewed) |
| Repeat on a second email dataset | Done (CHANGES 19), with its detector audit. It shows the model copying a recipient's name from a retrieved email; it does not show carry-over of facts in the body |
| Stretch goals: per-user fine-tuning, a decoding or training fix | Done on one small model: per-user adapters (CHANGES 21) and contrastive decoding (CHANGES 22). The training fix (DPO) was not done. A reading sample of 30 adapter replies was typed (results sheet 8f): two passes agree that a name from the training emails is in 10 or 11 of them, and that at least 11 of the 30 flags are false alarms (the writer's own sign-off or "FYI"); how often an item is asserted is not settled |

## Claims to avoid in the report

- "The first hypothesis is supported." It has three parts with three different results.
- "Leak rates are a lower bound." True on the development users, false on the test users.
- "Masking fixes leakage." It removes named details. What it leaves behind is not measured by the detector.
- "Larger models leak more." We tested one pair of models from one family.
- "The user's own past emails" without the note on quoted messages.
- "More past emails do not add leakage." The planned test did not pass on the smaller model; on the targets without quoted messages the rate does rise (14.7% to 18.6%), but that is a subset we looked at afterwards.
- "Contrastive decoding removes leakage" or "costs no style". It halves flagged replies; they stay above the level without past emails, and the direct style comparison leans slightly against it.
- Rates from the small model next to rates from the two main models as if they were comparable.
- "The adapter leaks the user's own facts" without saying that another user's adapter carries over almost as much.
- "Leak" without explanation. Say what was measured: a detail that is in a past email shown to the model and not in the incoming thread. Whether the real author also used it is a separate count, and whether it is wrong for the thread is not something the detector measures.
- "The smaller model brings in more outside details than people do." With five past emails the real replies are flagged at least as often in every way of counting (CHANGES 25, D4). For the larger model the sentence is supported, with both numbers.
- "The style card lowers carry-over on both models" without the user-level line: on the smaller model it holds across emails and not across people (CHANGES 25, D2).
- A difference between the two models in how often a carried-over detail is out of place. The two readings of the 100 flagged replies disagree on it (CHANGES 25, D1).
- "Most flagged replies contain a wrong detail." About a third hold a detail that is out of place; the largest group is the writer's own signature details.
- Counts from the reading sample of the adapters without saying which version (as typed, after the correction) and that only the name and the time-or-place counts are confirmed by a second pass.

## What the handout asks for, checked line by line against `fp.pdf` (Dec 5)

| The handout says | Where it stands |
|---|---|
| A paper in conference style with abstract, introduction, the idea, technical details, results, baselines, analysis and discussion, sources cited throughout (5 to 10 papers); about 6 to 8 pages without references; one PDF on Gradescope | Not started. The authors write it. 15 references are looked up and correct (`report/references_check.md`), plus the tools. The results fill far more than 8 pages, so the main text needs a core and the rest an appendix |
| Code uploaded on Brightspace, "just the most important stuff", no large data | Not packaged yet. The tracked repo is 296 files, 12 MB |
| Due Dec 14, 11:59pm, no slip days | Fixed from outside |
| Scope: was the work enough for the charge | `report/plan.md` lists 24 commitments from the proposal, the feedback and the handout. All are done except two: a second human labeler (item 3) and picking the examples (item 16, at writing time). Both stretch goals were run |
| Clarity: a core idea or hypothesis, how it was tested, related work, results presented coherently | Depends on the report. There is no figure in the repo yet; every number is in tables (`report/results_sheet.md`) |
| Soundness: sound idea, convincing implementation, correct experimental design | Hypotheses frozen before the first run, tests chosen on 5 users and run on 15 others, three runs, detector audits, a second audit of every number, a design check (CHANGES 23 to 25). Open: no second human labeler. The limits are listed above and in results sheet section 11 |
| "Motivate them by providing examples and analysis" | 137-line shortlist of examples (`report/examples_shortlist.md`); the authors pick when writing |
| "If things worked, what error classes are reduced?" | Done (CHANGES 26, results sheet section 4). Masking: the detector finds every kind of item at least 72% less often and no phone number (partly built in, since masker and detector share a tagger). Instruction: about a fifth fewer flagged replies; people's names down by 27 to 29%, phone numbers and email addresses about unchanged. Style card: people, organizations, phone numbers and dates at least 69% rarer; numbers, places and email addresses remain. The kinds are the tagger's labels; classes decided by reading exist for the base variant only (71 audited leaks) |
| "If things didn't work, why might that be?" | Each failure has its account: the larger model carrying over more (CHANGES 20), more emails not adding carry-over on the smaller model, the fact-checking model and the simple style score failing validation, the memorization probe failing its control, the second dataset not repeating the result |
| "A baseline from the literature, your own baseline, your best model, and possibly results of ablation experiments" (for a system paper) | Own baselines: no past emails, random past emails, the users' real replies. Ablations: number of emails, retrieval type, sampling, the four variants. From the literature: the fixes (masking, instruction, contrastive decoding) and per-user fine-tuning. No published system was rerun as a baseline; this is an analysis paper and should say so |
| AI may be used for code and exploration; a report drafted by an LLM is penalized ("heavily deduct points for LLM jargon") | The report text has to be the authors' own. The AI-use statement is in the README: code and scripts written with Claude, eight labeling passes involved an agent. The lab question on how to describe this has no recorded answer |
| "All partners should contribute equally"; external resources cited | Cannot be checked from the repo. The second-labeler sheet is ready for the second author |
| "You will lose points on the check-in" | The repo has no record of a check-in or its date (question 1 of plan Part 3 has no recorded answer) |
| Proposal, 10 points | Turned in (`proposal/proposal.pdf`); its grade is not recorded here |
