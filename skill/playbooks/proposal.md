# Proposal, business case and objections

## Proposal

1. Check the basics: their problem in their words, who decides, rough budget, what was agreed. If nobody talked to them
   yet, say that a proposal is too early and suggest a conversation. Write it anyway if the user insists.
2. Prices, discounts, terms and delivery dates come from the user or the profile. Missing: ask, never estimate.
3. Two or three options only if they differ in scope. Recommend one.
4. Business case: their numbers, or clearly marked assumptions they can replace. Show the calculation, a cautious case
   and the point where it stops paying off. No invented return figures.
5. Save `prospects/<id>/proposal-<date>.md`, two pages at most: their situation and goal, what we propose, what they get
   and when, what we need from them, price and terms, why us (Proof only), how long it is valid, next step.
6. Have `sales-checker` check the facts about the customer. List for the user everything that commits them: price,
   dates, guarantees. They confirm before it goes out. Contract terms and legal wording are for a lawyer.
7. Offer a Word or PDF version, using the docx or pdf skill.

After it is sent: `log`, then `lead-set status=proposal value=<number> currency=<code>`.

## Objections

Find the real reason first: no need, no trust, no money, not now, or not their decision. For each objection:

- **What they say** and what it usually means
- **Question back** that finds out which it is
- **Honest answer** in two sentences, with proof if there is any
- **When they are right:** say so, and what to offer or when to stop

No tricks: no invented urgency, no "what would it take to sign today". Collect real objections in `objections.md` of the
business with the date and what worked. Those beat generated ones; use them first.
