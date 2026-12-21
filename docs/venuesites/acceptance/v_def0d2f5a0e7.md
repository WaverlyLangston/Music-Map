# The Red Lion (v_def0d2f5a0e7) — checker acc-batch-2, 2026-12-21

## Pages read
- Cloud browser (Tockify needs JS): https://tockify.com/redlionnyc/agenda?startms=1798779600000 (first 12), https://tockify.com/redlionnyc/monthly?startms=1798779600000 (Jan 2027 grid, Dec 27–Feb 6) and ?startms=1801458000000 (Feb 2027 grid, Jan 31–Mar 6); detail page /redlionnyc/detail/7184/1798869600000.
- The Tockify JSON API (tockify.com/api/ngevent) is disallowed by robots.txt — WebFetch refused it; not used.
- Formats: each listing reads "Sat Jan 2nd 2027 1:00am - 4:00am"; detail pages show only title, time and a photo (no price, ticket link, doors, age).
- Monthly grid draws the 1:00am set in the previous evening's cell (e.g. "2Complicated" sits in the Jan 1 cell), but its own label says "Sat Jan 2nd 1:00am".

## Own list (window Jan 1 00:00 – Feb 28 23:59)
- 195 sets: three per night (7pm, 10pm, 1am) plus a 4pm set on Sat/Sun. First: "Fri Jan 1st 1:00am, The 7th Realm"; last: "Sun Feb 28th 10:00pm, The Verge". "Mon Mar 1st 1:00am, Allen Gogarty" is outside the window.
- All are live bands/acts (borderline: "Blood Sugar Live Band Karaoke" Jan 5, Jan 26, Feb 16 — counted as music, live band).

## Recall
194/195 = 99.5%. Missing: "Fri Jan 1st 1:00am, The 7th Realm" (/detail/7186/1798783200000).
Extra (out of window): collector row "2027-02-28 01:00 Allen Gogarty" = page "Mon Mar 1st 1:00am, Allen Gogarty" (/detail/7477/1803880800000).

## Times / the 01:00 rows
All 59 collector rows with start 01:00 carry the date of the previous evening: e.g. row 1 "2027-01-01 01:00 2Complicated" but the page (and its own event_url timestamp 1798869600000) says "Sat Jan 2nd 2027 1:00am - 4:00am". Read as date+time, every 1am row is 24 hours early. That is also why the Jan 1 1am set dropped out (shifted to Dec 31) and the Mar 1 1am set came in (shifted to Feb 28). The 01:00 clock time itself is right; 16:00/19:00/22:00 rows are right.

## Field precision (30 rows, spread: n=1,8,14,21,28,34,41,48,55,61,68,75,81,88,95,101,108,115,121,128,135,141,148,155,162,168,175,182,188,195)
| field | right/checked |
|---|---|
| date | 21/30 (all 9 sampled 01:00 rows a day early) |
| start | 30/30 |
| doors | 30/30 (not shown; blank) |
| event_name | 30/30 |
| performers | 30/30 (headliner = title) |
| price | 30/30 (not shown) |
| ticket_url | 30/30 (none shown) |
| age | 30/30 |
| status | 30/30 |
All 195 titles and times were also compared against the two monthly grids (by Tockify id/timestamp): all match apart from the date shift above.

## Defects
1. 01:00 sets dated the previous day (59 rows). Page: "Sat Jan 2nd 2027 1:00am - 4:00am" vs row "2027-01-01 01:00".
2. Missed in-window set: "Fri Jan 1st 2027 1:00am - 4:00am" The 7th Realm.
3. Out-of-window row: Allen Gogarty, page "Mon Mar 1st 1:00am".

## Checker's verdict before reconciling: FAIL (recall 99.5% passes; date of the 1am sets wrong; 1 out-of-window row)
Fix hint: use the Tockify start timestamp's own local date for the 1am sets (or keep night-of date but store start as next-day 01:00).

## Reconciled against the data contract (2026-12-21, vet-venue-map-work)
The data contract says `date` is the night: a start before 06:00 belongs to the previous night
(docs/venuesites/data-contract.md, `date`; rule ED5). The checker's evidence shows exactly that: every 1:00am set is
dated the evening before, as the venue's own monthly grid also draws it ("2Complicated" in the Jan 1 cell, labelled
"Sat Jan 2nd 1:00am"). So the 9 sampled 01:00 dates are right (date 30/30), "Fri Jan 1st 1:00am, The 7th Realm" is
the night of December 31 (outside the window, rightly absent), and "Mon Mar 1st 1:00am, Allen Gogarty" is the night
of February 28 (inside the window, rightly kept). Recall 194/194, every sampled field 30/30.

## Stability
Runs 50719943518 and 50720485716 (side): 195/195 rows identical in every field.

Verdict: **accepted**. Tockify's feed is disallowed by its robots.txt; flagged, not enforced (VS5).
