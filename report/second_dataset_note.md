# The second email dataset: what Panza's data contains and what is possible

The proposal promised "a repeat on Panza's public David emails" as a control for memorization.
This note says what that data is. Nothing has been run and nothing is decided.

## What the data is

Source: the Panza repository, `github.com/IST-DASLab/PanzaMail`, folder `data/` (commit
`cca13ad`, March 28, 2025). The paper says the data is released for research use. Three files:

| File | Emails | Fields | Median length |
|---|---|---|---|
| `david_anonymous_clean.jsonl` | 166 | email text, subject | 25 words |
| `isabel_anonymous_clean.jsonl` | 210 | email text, subject | 42 words |
| `marcus_anonymous_clean.jsonl` | 150 | email text, subject, date | 30 words |

- Each row is one email the person sent. Names are anonymized.
- 133 of the 166 David subjects start with "Re:" or "Fw:", so most are replies.
- There is no incoming email, no recipient field, and for David and Isabel no date.

## Why it is still worth doing

- David was added to the public repository on June 24, 2024; Isabel and Marcus on February 10,
  2025. OpenAI gives gpt-oss a knowledge cutoff of June 1, 2024. All three sets became public
  after that date, and before that they were private mail. So the models very likely never saw
  them. That is the control the memorization probe could not give us.
- If past emails are carried over on this data too, memory of the emails cannot be the reason.

## What cannot be repeated

Our task on Enron is: here is the incoming thread, write the reply. Without the incoming
email that task does not exist here. Same-recipient retrieval is impossible (no recipients),
and "earlier emails only" is impossible for David and Isabel (no dates).

## What can be done: Panza's own task

Panza does not use incoming emails either. For each real email it has a model write a
one-line instruction ("write an email to Jin asking whether he is in the office this week"),
and the task is: instruction in, email out, with or without retrieved past emails.

A reduced repeat in that format:

1. Instructions: gpt-oss-120b writes one instruction per email, with Panza's prompt for this
   step. The instruction plays the role our incoming thread plays on Enron.
2. Pool: for each email, the same person's other emails, leaving out any with the same subject
   so the retrieved emails are from other threads.
3. Conditions: no retrieval; random and semantic retrieval at k = 1, 3, 5. Base prompt only.
4. Leak: an item in the output that is in a retrieved email and not in the instruction or the
   subject. Control as on Enron: the no-retrieval output scored against the same emails.
5. Tests: the three that carry the claim. Semantic k=5 against its control, semantic against
   random at k=5, and 120b against 20b.

Size: 526 emails over three people, 7 prompts each, about 3,700 prompts per run. Three runs
per model as on Enron.

## What it would cost

- One short job for the instructions, then six small generation jobs, then scoring.
- The retrieval lists need the embedding model, so that step runs on your Mac.
- The detector was built on Enron. On new data its precision is unknown, so a small audit of
  flagged outputs is needed before the numbers mean much. That is another labeling pass.

## Limits to state if it is run

- Three people, anonymized names, short emails. Small.
- The instruction is written by a model that has read the target email, so it carries the
  email's facts into the prompt. Items in the instruction do not count as leaks, by definition.
- The pool includes emails written after the target (no dates for two people). Unrealistic for
  a product, harmless for the question "does the model carry things over".
- It is Panza's task, not ours. It tests whether the main effect appears on unseen data. It
  does not replicate the Enron numbers.

## Decision needed

Run it in this form, run it on David alone (166 emails, as the proposal literally says), or
report that the data has no incoming emails and explain why the repeat was reduced or dropped.
My recommendation is the three-person version: David alone is one user and 166 emails.
