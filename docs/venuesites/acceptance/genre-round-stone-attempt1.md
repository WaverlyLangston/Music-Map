# Acceptance check — The Stone (v_fe70cabdecdf)

**Verdict: NOT ACCEPTED — could not verify (source site down).**
**Recall: not measurable** (no independent page list could be built).

## What happened
- `curl` http://www.thestonenyc.com/calendar.php?month=1 / =2 → DNS resolution failure.
- WebFetch month=1 → robots.txt unreachable.
- Cloud browser: month=1 ×2, month=2 ×2 (last after a 3-minute wait) → every load returned "upstream connect error or disconnect/reset before headers … remote connection failure" (the host's own gateway error page).
- Wayback Machine → blocked in this environment (proxy 403 / browser blocklist).
- Retry budget (1–2 fetches per page) used up; I stopped so I would not hammer the site.

`sample.yaml` was written with empty `nights`/`events` and a note. I did not fill it from the CSV.

## Collector output (33 rows, Jan 6 – Feb 27, 2027): internal red flags only, NOT checked against the pages
These are suspicions to check on re-run. None is a confirmed error.
1. **2027-02-11 DUO**: performer is `Maria Grand` (no accent). The other three María Grand rows (02-10, 02-12, 02-13) have `María Grand`. Probably an accent loss, or the page itself is inconsistent.
2. **2027-01-27 SOLO**: has 3 performers (Ned Rothenberg; Billy Martin; Shahzad Ismaily). A "SOLO" with three players suggests several sets/set names merged into one row, or a wrong title. A possible recall gap: two sets that may be missing as separate performances.
3. **2027-01-12 Phan and the Phantones**: last performer is `Everybody`. Probably a non-name token (e.g. "everybody – vocals") parsed as a person.
4. **2027-01-28 SHORT CUTS**: `Nasheer Waits`. The well-known drummer is Nasheet Waits. Could be a typo on the page or an OCR/parse error.
5. **2027-01-20**: `Ari Peraza-Web` may be truncated (e.g. "-Webb"). `Katie Rohrbraugh` (01-12) spelling is unverified.
6. Start times mix 20:00 (01-13…01-16, 01-21, 02-10) and 20:30. Plausible, but unverified.
7. Every row has one set per night. If the page lists two set times on any night, those performances are missing.
8. Dash handling: 02-05 title `The Marty Ehrlich—Frank Carlberg Duo` keeps an em dash and is well-formed UTF-8. Hyphenated surnames (Foon-Dancoes, Folman-Cohen, Peraza-Web) are intact.
9. status = `scheduled` on all 33 rows. Unverified whether any cancelled/sold-out notes exist.

## Gaps
- `price_min`, `free`, `ticket_url`, `doors`, `age` are empty on all rows. I could not confirm whether the calendar or site shows a general-admission price or ticket link (The Stone has historically posted a flat door price), because the site was unreachable. This needs checking on re-run.
- `event_url` is the month page, not a per-event page (likely the site's only granularity; unverified).


## Retry after collector v3 (this update)
- WebFetch month=1 failed again (robots.txt unreachable). The cloud browser got the same "upstream connect error ... remote connection failure" page for both month=1 and month=2. I stopped there, as instructed.
- **The verdict stays NOT ACCEPTED (unverified). Recall can't be measured.**
- v3 CSV: still 33 rows. The header now has 12 columns (a `price_max` column was added) and all rows parse to 12 fields.
- None of the flagged items changed in v3:
  - 02-11 still has `Maria Grand` with no accent.
  - 01-27 is still `SOLO` with three players.
  - 01-12 still lists `Everybody` as a performer.
  - 01-28 still has `Nasheer Waits`.
  - 01-20 still has `Ari Peraza-Web`.
- There are still no two-set nights in the output. The row count is unchanged, so v3's split into two rows per two-set night either found nothing to split or doesn't apply. I can't tell which without the page.
- Price, ticket links, doors and age are still all empty. I couldn't check whether the site lists any of them.

## Next step
Re-run this check when www.thestonenyc.com responds.
