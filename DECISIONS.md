# Decisions

## Data problems I found and what the app does

| Problem | Example | What the app does |
|---|---|---|
| Same claim written differently | `1895285` and `  001895285`; `437517A` and `437517a` | Trims spaces, uppercases and drops leading zeros. A claim is identified by hospital + claim number. |
| Same claim sent twice | the two above | The newest `created_at` wins. A status an analyst set after that version is kept. |
| Same claim number at two hospitals | `7837256` at H01 and H04 | Treated as two separate claims. |
| Two date formats | `2026-08-24`, `07/21/2026` | Reads both (month/day/year). |
| Money written as text | `$27,118.42` | Removes `$` and commas and stores whole cents. |
| Messy or blank payer names | `SUMMIT BENEFITS GROUP`, blank | Cleans spaces and all-capitals. Blank shows as "Unknown payer". |
| Placeholder or blank received date | `01/01/1900`, `1999-01-01`, blank | Dates before 2000 count as missing. The deadline uses the denial date and is marked "estimated". |
| Repeated payments | `PMT-243161` three times | Counted once, matched on hospital + cleaned reference. |
| Payment with no matching claim | H02 `7837256`, $1,500 | Kept, shown on the dashboard, not counted in totals. The app does not guess the hospital. |
| Denial dated before the service date | `5918666`, `4192503`, `3292609` | Imported as sent. **Not flagged yet.** |
| Status disagrees with the money | `3550469` is "Paid" with no payment | Money comes only from payments, so it stays on the worklist under "Needs checking". |

A bad row is reported with its line number, and the other rows are still imported.

## Business rules

- **Appeal deadline:** 180 days from the day the denial letter was received. It applies to
  "New" and "In Review" claims.
- **Worklist order:** open deadlines first, soonest at the top; then claims with no deadline;
  then missed deadlines, which need checking. Ties go to the most money still owed.
- **Money still owed:** expected amount minus payments received.
- **Paid:** an analyst can mark a claim Paid only when payments cover the expected amount.
  Claims with all the money received leave the worklist.
- **Final denial:** closes the claim. Reopening requires a reason.
- **Corrections:** the old entry is kept and the new one points to it.

## AI

- Any server that speaks the OpenAI Chat Completions API can be used, set by environment variables.
- The patient reference is not sent. Analyst notes are sent, so use a server you trust.
- Rep statements are described as what the rep said, not as fact.
- The first version of the summary claimed an appeal had been submitted, and the report invented
  a payment count. I tightened the instructions.
- Unmatched payments are described by code, not by the AI.
- A dashboard report containing a dollar amount that is not in the data is rejected. This does not
  catch wrong names or wording, so people should still check it.

## Security

- Passwords are stored as hashes. Sign-in tokens last 8 hours.
- Claim, import, dashboard and AI endpoints require sign-in.

## Logging and sign-in protection

- Sign-ins, imports and status changes are logged with the user's id, not patient details.
- Five wrong passwords lock that username for 15 minutes. The count is kept in memory.
- Status names are accepted in any capitals or spacing.

## With more time

- Flag impossible dates and status/money mismatches for review.
- Add roles, HTTPS, and a stored audit log of imports and sign-ins.
- Add better logging, database migrations and paging for large lists.
- Add more tests for the screens and for unusual files.
- Move from SQLite to PostgreSQL.