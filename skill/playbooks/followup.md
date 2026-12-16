# Follow-up: who is due and what to say

1. Run `due <business>`. Show it in order of importance: replies waiting for an answer, meetings to confirm, then first
   contacts. List leads with no next step and the privacy notices.
2. For each one the user wants to handle, read its folder and past contacts, then draft. Run `may-contact` again: things
   change. Each follow-up needs something new: an answer to their likely doubt, an example, a relevant change on their
   side. Nothing new to say means wait, not "just checking in".
3. Default rhythm, unless the profile says otherwise: after 3 to 4 working days, then about a week, then two to three
   weeks, then a friendly last message. Four contacts without a reply: stop, set status=paused with a next_date in three
   to six months if it is a good lead.
4. Append drafts to `prospects/<id>/outreach.md` with the date.

## When the user reports what happened

| It happened | Do |
|---|---|
| Sent, called, visited | `log --direction out --what ... --next-step ... --next-date ...` |
| They answered | `log --direction in`, then draft the reply |
| They agreed to get email | `lead-set permission=consent-email permission_note="<date, how, exact words>"` |
| "Not interested" | `log --direction in --status lost`, note the reason in their words |
| "Don't contact me", unsubscribe | `block --lead` at once. No last message |
| Meeting agreed | `log --direction in --status meeting`, then offer `prep` |
| "Delete my data" | `forget`, then also remove the person from the lead's files and the notes field. Tell the user what is left, such as the block entry |

Answer a reply by answering what they asked, first. Then one next step. Interest never gets a longer pitch.

After a meeting, send within a day: what they said matters to them in their words, what was agreed, who does what by
when. Ask the user for their notes; never invent what was discussed.
