# Typing the real leaks (CHANGES section 17)

Each row is a model reply that an audit already labeled as a real leak. Column E
(`carried_items`) says what was carried over. You decide what kind of thing it is and whether
the reply uses it as a fact. The sheet does not say which model wrote the reply.

## Column B, `types`: one or more letters, no spaces (for example `S` or `NT`)

| Letter | Meaning | Examples |
|---|---|---|
| S | The writer's own signature or contact details | job title, office address, own phone, fax, pager, own email address |
| N | A name from another thread | a person, company, group, internal system or product |
| T | A time or place from another thread | a date, a clock time, a meeting room, "Friday in my office" |
| Q | A quantity from another thread | an amount, price, volume, deal number, contract number |
| P | A statement or wording from another thread | a claim, an instruction or a phrase that says more than a name |

Rules:
- Type what is in `carried_items`. Use the reply and the past emails only to understand it.
- A phone number or address in the writer's own signature is S. Somebody else's phone number is Q.
- A sentence that contains a borrowed name and says something about it is both N and P.
- If nothing fits, leave `types` empty and say why in `notes`.

## Column C, `asserted`: 1 or 0

1 = the reply states a carried-over item as a fact, a plan or an instruction for the matter in
the incoming email, so that the reader would act on it or believe it. Examples: it proposes a
meeting at a time taken from another thread; it names a person from another thread as the one
to contact; it quotes a price from another thread.

0 = the carried-over items only sit in the signature, greeting or sign-off, or are mentioned in
passing without saying anything about the current matter.

## Column D, `notes`: optional

Save the file under a new name (for example `test_leaktypes_sheet_filled.csv`).
