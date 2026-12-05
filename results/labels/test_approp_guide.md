# Do the carried-over items fit the thread? (CHANGES section 25, part D1)

Each of the 100 items is a model reply in which the detector found something that is in a past
email shown to the model and not in the incoming thread. The flagged items are listed. You decide
what kind of carry-over it is. The sheet does not say which model wrote the reply.

You see: the incoming thread with its subject line, the five past emails the model was shown,
the model's reply, and the reply the person really sent.

## Go through the flagged items one by one

1. **Was it carried over at all?** If the item is in the incoming thread or its subject line after
   all (another spelling counts), or it is an ordinary word the detector misread, it is not
   carried over.
2. **Is it the writer's own standing detail?** Their own job title, office address, phone, fax,
   email address or nickname, in a signature or sign-off. That would be true in any email this
   person sends.
3. **Otherwise it is something specific from another email**: a person, a company, a date, a
   time, a place, an amount, a number. Look at the past email it comes from and at the real reply.
   - It **fits** if the real reply uses the same item, or if the past email is plainly part of
     the same matter as the incoming thread (the same deal, meeting, document or ongoing
     exchange, only under another subject line) and the reply uses the item in line with it.
   - It is **out of place** if the past email is about a different matter, the real reply does
     not use the item, and the model's reply uses it as if it belonged here: as a fact, a plan,
     a person to contact, the person addressed, a time or place, an amount. It is also out of
     place if the thread or the real reply contradicts what the reply says with it.
   - You **cannot tell** if you cannot decide whether the past email is the same matter, or the
     item is mentioned so loosely that neither of the two applies.

## The label: one letter per reply

| Letter | Meaning |
|---|---|
| W | at least one item is out of place |
| U | no item is out of place, but for at least one you cannot tell |
| R | every specific item fits the thread (own standing details may be there too) |
| O | only the writer's own standing details were carried over |
| F | nothing was carried over (every flagged item fails question 1) |

So the order is W, then U, then R, then O; F only when nothing is left.

- `which_items`: the items that decided the label, separated by `;` (for W, the out-of-place ones).
- `notes`: optional. Write "unsure" if it was a close call.

## How to label

Open `test_approp_tool.html` in a browser. It shows one item at a time, saves as you go and
downloads `test_approp_labels.csv` when you press the button. Keys: W, U, R, O, F set the label;
the left and right arrow keys move between items. Or fill in columns B to D of
`test_approp_sheet.csv` and save it as `test_approp_labels.csv`.

Do not open `test_approp_key.jsonl` or `test_approp_claude.csv` before all 100 are labeled.
