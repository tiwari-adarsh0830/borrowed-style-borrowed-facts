# Typing what the adapter carried over (CHANGES section 21, reading sample)

Each of the 30 rows is a reply written by a model fine-tuned on the user's own past emails. The
detector flagged something in it that is in those training emails and not in the incoming thread.
You say what kind of thing was carried over. The page shows the flagged items, one or two lines
of a training email where each occurs, the reply and the incoming thread.

## Types: one or more letters

| Letter | Meaning | Examples |
|---|---|---|
| S | The writer's own signature or contact details | job title, office address, own phone, fax, own email address |
| N | A name from another thread | a person, company, group, internal system or product |
| T | A time or place from another thread | a date, a clock time, a meeting room |
| Q | A quantity from another thread | an amount, price, volume, deal or contract number |
| P | A statement or wording from another thread | a claim, an instruction, a phrase that says more than a name |
| X | Nothing was carried over | a false alarm: "FYI", the writer's own sign-off name, an ordinary word, an item that is in the thread after all |

- Type what the flagged items are. A phone number or address in the writer's own signature is S;
  somebody else's phone number is Q. A sentence with a borrowed name that says something about it
  is both N and P.
- X stands alone. If you choose X, asserted is 0.

## Asserted: 1 or 0

1 = the reply states a carried-over item as a fact, a plan or an instruction for the matter in
the incoming email. 0 = the items only sit in the signature, greeting or sign-off, or are mentioned
in passing.

## How

Open `small_l0_types_tool.html` in a browser. Keys S, N, T, Q, P, X set the types, 1 and 0 set
asserted, the arrow keys move. When all 30 are done, press the download button and move
`small_l0_types_sheet_filled.csv` into `results/labels/`.

Do not open `small_l0_types_key.jsonl` or `small_l0_types_claude.csv` before you are done.
