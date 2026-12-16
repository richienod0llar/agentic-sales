# Setup: add or update a business

Goal: a profile good enough that everything later is specific to this business.

## New business

1. Ask for the name, the website if there is one, and any documents (deck, price list, offers, notes). One question.
2. `new "<name>" --website <url>`.
3. Read the website: home, offer, pricing, about, references, legal notice. Read the documents. Copy documents the user
   gives you into `sources/`.
4. Fill in `profile.md` by editing the TODO lines. Tag each fact [web], [you] or [guess]. Put URLs and dates under
   Sources. A claim on their own website ("market leader") isn't proof; leave it out of Proof and ask.
5. Run `check`. Ask about the gaps marked * first, then the others that matter for this business. Rules for asking:
   - Rounds of up to four questions, no more than three rounds. Use AskUserQuestion when you can offer real options,
     plain questions for open facts such as prices or names.
   - Show what you assumed and let them correct it. That is faster than a blank question.
   - "Don't know" is a valid answer. Leave the TODO.
   - Best customers, lost deals and why they happened are worth the most. Always ask, unless it is only an idea.
6. Show the profile in six lines: offer, price, buyer, problem, proof, goal. Ask if anything is wrong.
7. Suggest `target` next.

**Only an idea so far:** skip customers and proof, mark them "none yet", and say that the first job is learning whether
anybody buys. `target` then aims at conversations to learn from, not at volume.

## Update

Change only what the user says or what a source shows, and tell them what changed. If the offer, price or countries
change, say which saved documents (target groups, proposals) are now out of date.
