# AI sales team

This repo is a Claude Code skill (`/sales`) with four subagents and a small Python engine. There is no server, no
build step and no package to install.

## If the user wants to install or use it

1. Run `./install.sh`. It links `skill/` to `~/.claude/skills/sales` and `agents/*.md` to `~/.claude/agents/`.
2. If it stops because something is in the way, show the user what is there. Don't delete or overwrite it yourself.
3. Tell them to open a new Claude Code session and type `/sales`. It asks for their first business.

The links point into this folder, so it has to stay where it is. After moving it: `./install.sh --remove` in the old
place first, then `./install.sh` in the new one. Update with `git pull`. Windows needs WSL, because the engine uses
Unix file locks.

## If the user wants to do sales work

Use the `sales` skill. Don't follow the playbooks from here by hand.

## Layout

| Path | Purpose |
|---|---|
| `skill/SKILL.md` | Entry point: pick the business, pick the playbook, rules that always apply |
| `skill/playbooks/*.md` | One job each, loaded only when needed |
| `skill/reference/` | Profile template, writing rules, contact rules per country |
| `skill/scripts/sales.py` | Engine: leads, scores, due dates, duplicates, do-not-contact, contact rules |
| `agents/*.md` | Company, people and competitor researchers, and an independent fact checker |
| `businesses/` | The user's private data. Ignored by git |
| `businesses/RULES.md` | Optional: the user's own standing rules, such as which accounts may be used |

## If you change something

- **Never commit anything from `businesses/`**, and never put real companies, people, leads or prices into examples,
  tests or docs. Use invented ones.
- Anything that must be exact belongs in `sales.py`, not in a prompt: scores, dates, duplicates, blocking.
- The engine stays standard library only and runs on Python 3.9, the version in Apple's developer tools.
- Keep the safety rules: nothing is sent, no invented facts, no automated LinkedIn, businesses never mix.
- Research agents get web tools only, no Write and no Bash, because they read untrusted pages.
- Contact rules need an official or chamber source, and `reviewed` gets a new date only after checking them.
- Playbooks: short, plain words, one job. A new one also needs a row in the table in `skill/SKILL.md`.
- Run `python3 -m unittest discover tests`. New engine behaviour needs a test.
- To try things out without touching real data: `SALES_HOME=/some/temp/folder`.
