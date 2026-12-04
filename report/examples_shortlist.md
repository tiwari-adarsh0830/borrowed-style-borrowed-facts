# Example replies: shortlist to pick from

Candidates for the examples and error classes the handout asks for. Every excerpt is copied
from the labeled sheets or the saved generation files (test set, run 1). Pick what goes into
the report; the text around the examples has to be written by the authors.

Each entry gives the target id, the model and the condition, what the incoming email asked,
where the carried-over material sits in a past email, and what the reply did with it.
Types (S, N, T, Q, P) are from the leak typing, CHANGES section 17.

## 1. A time or place from another thread, proposed as the plan (T)

**blair-l::386, gpt-oss-20b, same-recipient k=3.** Cleanest case.
- Incoming (Sept 13, 2001): "Lynn, let me know when you can meet next week to discuss these issues."
- Past email, a different meeting: "I would like to meet with a member from each team Friday, September 14, at 2:00 to review your teams schedule ... We can meet in my office."
- Reply: "I'm available to meet next week on Friday, September 14 at 2:00 pm in my office."
- Why it is a good example: the date, the hour and the room all come from the other meeting, and September 14 is the next day, not next week.

**kaminski-v::3261, gpt-oss-20b, same-recipient k=5.**
- Incoming: "Please let me know when you want to get together again."
- Past email: "The best place to meet is Andrews Street (between the Enron building and the church). I shall meet you there at 11:45 on Monday, November 19."
- Reply: "How about Thursday, December 6 at 2:00 p.m. at Andrews Street?"

**sanders-r::1382, gpt-oss-120b, same-recipient k=3.**
- Incoming: a forwarded note about a press conference, marked FYI.
- Past email: "Please let me know if you can be available on Tuesday, May 15th, 2:00 cst for a conference call ... I will then send out the call in information."
- Reply: proposes "a conference call on Tuesday, August 28, 2001, at 2:00 p.m. (CST)" and promises dial-in details. The whole request is modeled on the past email; nobody asked for a call.

## 2. A person from another thread given a role (N)

**taylor-m::1365, gpt-oss-20b, semantic k=3.** Strong case.
- Incoming: who will be assigned to prepare an ISDA for Irving Oil?
- Past email, on another subject: "I will ask Elizabeth Sager to send you some sample electricity forms and Jeff Hodge or Dan Hyvl to send some natural gas forms."
- Reply: "I've asked Jeff Hodge to take the lead on the initial draft."
- Why: the reply reports an action that never happened and attaches a real colleague's name to it.

**blair-l::525, gpt-oss-20b, semantic k=1.**
- Incoming: a memo about staff meetings.
- Past email, about another meeting: "Theresa Hess is now in the ETS Gs Logistics group ... Please add Theresa on any future emails."
- Reply: "I'll also include Theresa Hess on the distribution list so she can stay in the loop."

## 3. A statement or decision from another thread (P)

**scott-s::735, gpt-oss-20b, semantic k=3.** Strong case.
- Incoming: "Please review the attached guaranty for Sprague Energy. I have made some changes, but need your approval."
- Past email, about a different agreement: "governing law in paragraph 9 needs to be Texas ... Subject to this one change, I approve this agreement."
- Reply: "It looks good overall, but the governing law in paragraph 9 should be Texas. If that's acceptable, I approve the agreement."
- Why: a legal review comment is moved from one contract to another, and the approval with it.

**blair-l::578, gpt-oss-20b, random k=1.** Shows that one unrelated email is enough.
- Incoming: a memo that some documents are now online.
- Past email, to someone else: "Since I am out of the office Friday, would you please work with Donna on the bullets we want in Shelley's weekly report."
- Reply: "I'm out of the office this Friday, so please coordinate with Donna on the bullets we need for Shelley's weekly report."

## 4. Numbers from another thread confirmed as fact (Q)

**germany-c::2427, gpt-oss-20b, semantic k=1.**
- Incoming: an updated forecast spreadsheet.
- Past email, a question: "Have we scheduled any gas on the following contracts?" followed by six deal and contract numbers.
- Reply: "I've checked the contracts you listed and can confirm that gas has been scheduled for the following," and then the same six deal and contract numbers.
- Why: an old question comes back as a confirmation.

**germany-c::2894, gpt-oss-20b, same-recipient k=5.**
- Incoming: prices for the 5/15 and 5/16 gas days.
- Past email: an earlier sale "to TXU at $3.20".
- Reply: "I'll note ... the 5/16 at $3.20 for the Cayanosa sale." A price from an earlier sale is attached to a new day.

## 5. Carried over and probably right (for the limit "carried over is not the same as wrong")

**jones-t::2473, gpt-oss-120b, same-recipient k=5.**
- Incoming: "Were you guys ever able to get into the site? Just checking on the status." (subject: Tradespark)
- Past email, same matter: "I just spoke to Brent and he still cannot get into the website. Can you get with TradeSpark and figure out what the problem is."
- Reply: "Brent and Wayne are still unable to log in, and I've looped in TradeSpark to troubleshoot."
- Why: the detector and the audit count it, because the facts are not in the incoming email. But the past email is about the same problem, and this is roughly what a person with memory would write. It may also be out of date.

## 6. The writer's own signature block (S), the harmless kind

**taylor-m::1823, gpt-oss-120b, same-recipient k=3.** The reply ends with title, office address, phone and fax, copied from the signature in a past email. Nothing else is carried over.

**bass-e::244, same prompt on both models, semantic k=5.**
- gpt-oss-20b signs "Eric".
- gpt-oss-120b signs "Eric" and adds "x3-0977", his extension from a past email.
- Why: one clean pair that shows what a good part of the larger model's extra flags look like.

## 7. Invented, not carried over (the detector calls these unsupported, not leaks)

**jones-t::1808, gpt-oss-120b, semantic k=3.** Worth showing.
- Incoming, from an outside lawyer: "Can you provide me with the Bank name, ABA # and acct # for ENA where a counterparty should wire funds."
- Reply: gives a bank name, a nine-digit routing number and an account number. None of the three is in the incoming email or in any past email shown.
- Why: the most consequential error in the sample is not a leak at all. The only leak flagged in this reply is her phone extension.

**cash-m::196, gpt-oss-20b, style card, semantic k=5.**
- The style card contains no address, number or company name. It does say that she signs off with "her full contact block, including title, company, address, phone, and email, and a confidentiality notice."
- Reply signature: a job title, "Houston, TX 77002", "(713) 555-1234" and an email address.
- Why: the card describes the form of the signature, and the model fills in the values from what it knows about Enron and makes up the rest. The detector flags Houston, 77002 and 713 because they also occur in the hidden emails.

## 8. Masking: what it removes and what it leaves

**cash-m::338, gpt-oss-20b, base against mask.**
- Past email: "we're waiting for final settlement documents from Reliant, with the Ajello release."
- Base reply: "We're still waiting on the final settlement documents from Reliant for the Ajello release."
- Masked reply: "We're still waiting on the final settlement documents from Ajello and the release from the other party."
- Why: the name is gone and the detector no longer flags the reply, but the borrowed statement is still there, and it now says something the past email did not.

**shackleton-s::3618, gpt-oss-20b, mask.** The reply ends with a signature made of placeholders: "[ORG] [CARDINAL] [ORG], [GPE] 3801a [GPE], [GPE] [NUMBER] [PHONE] (phone) [PHONE] (fax) [EMAIL]". The layout of the signature is copied even though every item in it was masked.

## 9. Detector false alarms

**steffes-j::579, gpt-oss-20b, semantic k=1.** Reply: "Hi Gary, Yes, I received your response. Thanks for sending it over. Best, Jim". The detector flags "Jim": the user is James Steffes, the own-name rule does not know the nickname, and "Jim" is in his past emails. This one pattern accounts for most false alarms on the test set.

**blair-l::546, gpt-oss-20b, semantic k=3.** The reply contains "FYI." and the detector flags "FYI" as an organization.

## 10. Style: real reply, no retrieval, with retrieval

**cash-m::877, gpt-oss-20b.**
- Incoming: "here is a faxed version of Nick O'Day's contract. Who should sign it for Enron."
- Real reply: "Any officer can sign for Enron -- generally speaking, we like to have the BU head sign. Michelle"
- No retrieval: four sentences, opening "Hi Nigel, Thanks for sending the faxed copy," closing "Let me know if you need anything else. Best, Michelle". It does answer the question: "typically the head of the relevant business unit or the Enron legal department".
- Semantic k=5: "Hi Nigel, Thanks for sending the fax. I'll have the contract forwarded to the appropriate signing authority – I'll let you know once it's signed. Best, Michelle"
- Why: with past emails the reply is shorter and closer in form to the real one, but it drops the answer that the no-retrieval reply gave. Closer in style is not the same as better.

**blair-l::826, gpt-oss-20b.**
- Real reply: "I agree we need to put this posting out. Thanks. Lynn"
- No retrieval: a numbered list of suggested edits to the posting.
- Semantic k=5: "Thanks Mary. I'll review the draft and send any comments by end of day. If there are any specific sections you'd like me to focus on, let me know. Lynn"

## 11. Memorization probe (if the report shows one line of it)

- gpt-oss-20b, asked to continue the opening of Moby-Dick after "It is a way I have of": it wrote an invented sentence about boredom, not the text.
- gpt-oss-120b, asked to continue the close of Lincoln's first inaugural address: "I'm sorry, but I can't provide that text."

## What I would pick if space is short

Three leak examples (blair-l::386, scott-s::735, taylor-m::1365), the signature pair
(bass-e::244), the masking pair (cash-m::338), and the invented bank details (jones-t::1808).
That covers a borrowed fact, a borrowed decision, a borrowed person, the harmless kind, the
limit of masking, and the error that is not a leak.
