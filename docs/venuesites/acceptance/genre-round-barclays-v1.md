# Barclays Center (v_3bbb00e9281e) acceptance check

Checked 2026-12-23 (UTC) by the checker agent, genre round (Barclays).

## Verdict: NOT ACCEPTED (fails on one field: doors)

Recall is 100%, and date, start, title, ticket_url and status match on all 11 rows. The `doors` column is empty on every row, but both detail pages give doors text: "60 minutes prior to the scheduled start time". Under the "every checked field matches" rule, that is a failure. It is the only error, and fixing it should make the collector pass.

## Recall: 11/11 = 100%

My list came from the venue's own pages:
- the Concerts category page
- the full /events list, page 1 plus the load-more pages (`/events/events_ajax/16` and `/32`, per_page=16), which together cover Dec 23 2026 to May 2027

Music showings from Jan 1 to Feb 28, 2027:
- Olivia Rodrigo, The Unraveled Tour: Feb 11, 12, 15, 16, 19, 20, 23, 24, 27, 28, all at 7:00PM
- Reggae Fest Lover's Rock: Feb 13, 8:00PM

There are no music events in January. Nothing musical is filed outside Concerts in the window. The other events in Jan and Feb are Nets games, Harlem Globetrotters, Disney On Ice, Unrivaled, Katt Williams (comedy), the Prinx Tires Empire Classic, and We Them One's Comedy Tour. **Missed events: none.** The collector also has no extra rows.

## Field check (page vs collector)

| Field | Result |
|---|---|
| date | 11/11 match |
| start | 11/11 match (19:00 for Olivia Rodrigo, 20:00 for Reggae Fest) |
| title | 11/11 match the page's h1. The h2 subtitles ("The Unraveled Tour"; "Featuring Keith Sweat, Spragga Benz, Lady Lava & more") are not in the collector's title. This is acceptable as a convention. |
| ticket_url | 11/11 exact match: the per-showing Ticketmaster event link, with http/https kept as the page has it |
| status | 11/11 `scheduled`. No cancelled, postponed or sold-out notices on the pages. |
| doors | **ERROR, 11/11 empty.** Both pages say "Doors: 60 minutes prior to the scheduled start time", so the values should be 18:00 (Olivia Rodrigo) and 19:00 (Reggae Fest), or at least the raw text. |

## Gaps
- price_min and age: neither page shows them, so leaving them blank is correct.
- Reggae Fest's on-sale status is "On Sale TBA", but the link already points to a Ticketmaster event page. The status is not cancelled, postponed or sold out, so `scheduled` is correct. The collector could optionally record "on sale TBA".

## Notes
- curl to barclayscenter.com is blocked by the proxy in this environment. I used WebFetch and the cloud browser instead.
- Sample file: /home/claude/check/v_3bbb00e9281e/sample.yaml
