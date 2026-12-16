# Signals: who is asking for this right now

Goal: find people who publicly say they need what this business sells, while the request is still open.

Two kinds, kept apart:
- **request:** they ask for this service or a recommendation ("Can anyone recommend...", "Wir suchen einen Anbieter für...")
- **hint:** something that often leads to the need: moving office, hiring for the task, complaining about a supplier

## 1. Watch list

Read `signals.md` of the business. If it is missing, write it from the profile and target group:
- **Request phrases**, 6 to 10, as a buyer would write them, in every language of the market. Buyers describe the
  problem, sellers the product: "unsere Büropflanzen gehen ständig ein" finds buyers, "Raumbegrünung" finds competitors
- **Hashtags**, 5 to 8: those the target group uses, not those of the trade
- **Places:** forums, Reddit, industry groups, association boards, request marketplaces, public tender portals
- **Hints** for this offer, and where they show up
- **Last check** per source, and which phrases found something. Drop phrases that find nothing three times

## 2. Search the open web yourself

Use web search for each phrase, with the current year and place. Cover tenders, forums, marketplaces, job ads, local
news (for moves and openings often the best source), and public LinkedIn posts (`allowed_domains: ["linkedin.com"]`).

Expect little from LinkedIn this way: search engines show a small, often old part of it, mostly sellers. Run
`post-date <url>...` on every LinkedIn post; it reads the real date from the link. Drop requests older than 30 days
and hints older than 90.

## 3. Let the user search LinkedIn

This is where the fresh posts are, and only a logged-in person may look. Run
`linkedin-links '"suche" AND "Büropflanzen"' '#officemanagement empfehlung' ...` with the four to six best phrases and
give the user the links. Reddit blocks automated reading too: where it matters for this market, add one or two links of
the form `https://www.reddit.com/search/?q=<phrase>&sort=new`. Ask them to spend five minutes and paste back anything interesting: the post text with its
link ("Copy link to post"), or a screenshot. Say this in one or two sentences, and don't wait for it: bring what you
found yourself first. If a link doesn't open a proper search, give the phrase to type in.

## 4. Sort what was found

For each post: who is asking, for which company, what exactly, where, when, by when, and how they want to be answered.

- **Drop:** sellers advertising, job seekers, agencies collecting offers, old posts, students, the wrong region. Most
  results fall here. Say how many you dropped.
- **Already answered?** Many comments or "found someone, thanks" means it is probably over.
- **Company unknown:** look for the author's employer in public sources. Not certain: ask the user, don't guess.

For the rest: `lead-add` with `--source <post link>`, then
`signal <biz> <lead> --type request|hint --what "<what they wrote, short>" --url <link>` (add `--date` if it isn't a
LinkedIn post), then `score`. Save only the business content of the post, nothing private about the author.

## 5. Answer fast

A request is worth most in the first two days. Offer a draft straight away:

- Answer **where and how they asked**. Normally that is a comment under the post: at most 50 words, useful even if they
  don't buy, open about being the provider, one question or offer. The user posts it.
- A private message or email only if the post invites it. Run `may-contact`; a public question isn't general consent.
- A **hint** isn't an invitation. Use it as the reason in a normal first contact, without sounding like surveillance.

Brief: open requests first (quote, date, link, draft), then hints, then the LinkedIn links. "Nobody is asking right
now" is a valid result. Name the sources you couldn't check. Update the last check in `signals.md`.
