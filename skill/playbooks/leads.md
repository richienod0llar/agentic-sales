# Leads: find, import and rank

Goal: a short list of named companies in the right order. Twenty good ones beat two hundred.

## Find

1. Read `target-groups.md`. If it is missing, ask for the target group in one question or offer `target`.
2. Ask how many, default 15. Search where this group is listed: associations, directories, trade fair exhibitor lists,
   job ads (they show need and timing), local news, awards, maps. Use the local language.
3. **Look for people asking first.** Run `playbooks/signals.md` alongside the list search. Somebody who asks for this
   service today beats any company that only fits the pattern.
4. Open each company's own website before adding it. Check that it exists, is active, is in the right country and fits.
   Skip doubtful ones instead of filling up the number.
5. `lead-add` with `--website --country` (two-letter code) `--city --group --source` (the URL where you found it). The
   engine refuses duplicates and do-not-contact entries; don't work around that. Add a contact only if a business source
   names the person, with `--contact-source`.

## Import

For a list from the user (CSV, Excel, pasted text): show how you map the columns and how many rows there are, then
`lead-add` each one. Ask where the list comes from. Bought lists carry no consent. Report added, duplicate and refused.

## Score

Rate each from 0 to 5, then `c` if a source confirms it, `i` if you infer it, or just `?` if unknown:

| Rating | 5 | 3 | 0 |
|---|---|---|---|
| `--fit` | Matches every sign of the target group | Matches the main ones | Wrong kind of company |
| `--need` | Visible problem the offer solves | Typical for their situation | Problem already solved |
| `--timing` | Asks for it publicly, or a dated trigger in the last 3 months | Some movement | Just bought or frozen |
| `--budget` | Pays for comparable things today | Size suggests it can | Clearly can't |

`score <biz> <lead> --fit 4c --need 3i --timing ? --budget 2i --why "<one factual sentence>"`

Use `?` freely: it counts as neutral and lowers confidence, so the list shows what to research. Don't turn a missing
fact into a low or a high score. `--knockout "<reason>"` for a hard no (wrong country, competitor, on the user's limits
list). How easy somebody is to reach isn't part of the score.

## Brief

Run `leads --top 10`. Leads marked "ASKED FOR THIS" come first, with the quote, date and link. Then show the top five with the one fact that puts each there, how many you dropped and why, and which
lead to start with. The list is `leads.csv`; it opens in Excel. Ask the user to close it there before you change leads.
