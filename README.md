# Agentic Sales

**An AI sales team for small businesses, inside Claude Code.** It finds out who to sell to, finds and ranks leads,
researches them, and drafts the first contact, the follow-ups and the proposal. You decide, and you press send.

One install handles **several businesses**, each with its own profile, leads and documents.

```
> /sales

Which business?
  1. Leafwork Office Plants
  2. Northlight Photo Studio
  3. Add a new business
```

## Install

You need [Claude Code](https://code.claude.com/docs), git and Python 3.9 or newer, on macOS or Linux (Windows: use WSL).

```bash
git clone https://github.com/richienod0llar/agentic-sales.git ~/agentic-sales
cd ~/agentic-sales
./install.sh
```

Open a **new** Claude Code session and type `/sales`.

**Or let Claude do it.** Paste this into Claude Code:

> Clone https://github.com/richienod0llar/agentic-sales into ~/agentic-sales, read its CLAUDE.md and install it.

The installer only creates links in `~/.claude`. It overwrites nothing, downloads nothing and needs no API key. Read it
first if you like, it is short.

## First steps

1. **`/sales add a new business`**: give it a website or a few sentences. It reads what's there and asks only what's
   missing, such as prices, your best customers and who said no.
2. **`/sales who should I sell to?`**: ranked target groups and a cheap test for the best one.
3. **`/sales find 15 leads`**: real companies, checked and ranked.
4. **`/sales research <company>`**, then **`/sales write the first contact`**.
5. Tell it what happened: *"called them, they want an email"*. That is how it knows what is due and what works.

## What it can do

| Ask | You get |
|---|---|
| Who should I sell to? | Target groups compared on evidence, one recommendation, and a test that can prove it wrong |
| Compare us with the competition | When you win, when you don't, and the question to ask a prospect |
| Find 15 leads | A lead list with a score, a reason and a source for each company |
| Who is asking for this right now? | Public requests from forums, tenders and news, plus LinkedIn searches for you to open |
| Research this company | Go or no-go, who decides, a reason to call now, open questions |
| Write the first contact | Two versions for a channel you may use: letter, phone, email, LinkedIn or in person |
| What is due today? | Follow-ups across all your businesses |
| Prepare my meeting | One page: goal, people, questions, likely objections, price |
| Write a proposal | A draft with a business case you can check line by line |
| How is it going? | What to do this week, what is stuck, which group and channel get replies |

## How it works

```mermaid
flowchart LR
    U([You: /sales]) --> B{Which business?}
    B --> P[Playbook for the job]
    P --> C[Company<br/>researcher]
    P --> D[People<br/>researcher]
    P --> E[Competitor<br/>researcher]
    C --> F[Fact checker]
    D --> F
    E --> F
    F --> G[Brief and draft]
    G --> H([You decide and send])
    H -. tell it what happened .-> L[(Local lead list)]
    L --> P
```

- **A fact checker opens the sources again.** Claims it can't support are removed or marked as unconfirmed.
- **Scores are calculated by code, not guessed by the model.** Fit 30, need 30, timing 20, budget 20. Confidence is shown
  separately, so you can see whether a score rests on facts or on assumptions.
- **People who publicly ask for your service come first,** as long as the request is less than 30 days old.

## What it won't do

- **Send anything.** No emails, messages, forms or calls.
- **Invent facts.** Missing information stays "not found". It doesn't guess email addresses.
- **Automate LinkedIn.** [LinkedIn doesn't allow it](https://www.linkedin.com/help/linkedin/answer/a1341387), and it could
  cost you your account. You get search links, and paste back the posts worth a look.
- **Ignore contact rules.** Before each draft it checks the rules for the lead's country. Built in: Germany, Austria,
  Switzerland, UK, France and USA, with sources and a review date. For other countries it looks them up first.
- **Contact someone who said no.** Blocked companies can't be added again.

The contact rules are a practical summary and **not legal advice**.

## Your data

Everything is stored as plain files on your computer, in `businesses/`. Git ignores that folder, so your leads don't end
up in a commit. Two things to know:

- What Claude works on is processed by your Claude account, under its terms. Web searches contain company names.
- There is no backup. Include the folder in yours.

| File | Content |
|---|---|
| `businesses/<name>/profile.md` | What it knows about your business. Edit freely |
| `businesses/<name>/leads.csv` | Lead list, opens in Excel or Numbers. Close it there before using `/sales` |
| `businesses/<name>/prospects/` | Research, drafts, meeting briefs and proposals per company |
| `businesses/<name>/signals.md` | Phrases, hashtags and places to watch |
| `businesses/<name>/do-not-contact.csv` | Blocked for good |
| `businesses/RULES.md` | Optional. Your own standing rules for all businesses |

Mail, calendar and cloud drive connectors are off unless you allow them in `RULES.md` and name the account.

## Make it yours

Everything is plain text. Change how a job is done in `skill/playbooks/`, how it writes in `skill/reference/writing.md`,
or add your country to `skill/reference/contact-rules.json`.

```bash
git pull                                # update
./install.sh --remove                   # uninstall, your data stays
python3 -m unittest discover tests      # run the tests
```

**Cost and time:** research uses several agents and web searches, which counts towards your Claude usage. In a test run,
finding four leads, researching one in full and drafting the first contact took about ten minutes.

## Contributing

Issues and pull requests are welcome, above all contact rules for more countries (with an official source). Never include
real leads or customer data.

## Credits and license

Inspired by [ai-sales-team-claude](https://github.com/zubair-trabzada/ai-sales-team-claude) by Zubair Trabzada (MIT). The
text and code here were written new. [MIT License](LICENSE).
