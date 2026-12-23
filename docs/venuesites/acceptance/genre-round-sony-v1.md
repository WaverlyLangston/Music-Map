# Sony Hall (v_44e9b91c0aae) — acceptance check

Checked 2026-12-23T10:17Z. Sample: /home/claude/check/v_44e9b91c0aae/sample.yaml

## Verdict: NOT ACCEPTED

Recall is below 98%, and several checked fields are wrong (start/doors/ticket missing on multi-time events, Fever ticket links dropped).

## My list (from sonyhall.com/shows/, scrolled to the "March 2027" header, plus eid pages)

38 performances on 35 date+title events, Jan 1 – Feb 28, 2027. 2 are not music (Candace Bushnell Jan 14 — "Sex & The City" one-woman show; The Glam Awards Feb 8 — award ceremony). Music: **36 performances / 33 date+title events**. Jane Eugene (Jan 29) is POSTPONED.

## Recall

| Basis | Mine (music) | In collector | Recall |
|---|---|---|---|
| date + title | 33 | 32 | **97.0%** |
| individual performances (date + start) | 36 | 32 | **88.9%** |

Missing:
- **2027-02-19 New York Voices** (20:00, doors 18:00, TM link …000064FEFA8CAD35). The list shows "Feb 18 - 19 / MULTIPLE SHOW TIMES"; the collector kept only Feb 18.
- Second performances, collapsed into one blank-time row: Jazz Room Jan 24 21:00; Covers for Lovers Jan 31 21:30; Sergio Mendes Feb 3 21:30.

## Field errors (page value vs collector value)

Times and ticket links matched on all single-time rows I checked: Elton, Dua Lipa, Harlem Gospel matinee 13:30/12:00, Candace, Kinda Kinks, Jane Eugene, Bob Marley 19:30/18:00, Glam 21:00/19:30, I Love R&B 21:00/20:00, Bad Bunny Feb 28 20:30/19:30. I also compared every list-page time with the CSV and found no other mismatch. Jane Eugene is correctly `postponed`.

1. **Multi-time events: start, doors and ticket left blank.** The real values are on the eid page:
   - 2027-01-24 The Jazz Room: page 18:30 (doors 17:30) and 21:00 (doors 20:00), ticket https://feverup.com/m/604199?REFID=270124site — collector blank/blank/blank, one row.
   - 2027-01-31 Covers for Lovers: page 19:00/18:00 (TM …00006583CFE6FC57) and 21:30/21:00 (TM …00006583CFE8FC5B) — collector blank, one row.
   - 2027-02-03 The Sergio Mendes Band: page 19:00/18:00 (TM …0000653DA5448865) and 21:30/21:00 (TM …0000653DA84990B2) — collector blank, one row.
   - 2027-02-18 New York Voices: page 20:00/18:00, TM …0000657E8A9D33E3 — collector blank.
   - Cause: for these the list page shows "MULTIPLE SHOW TIMES" and its ticket link points to the eid page. The collector doesn't open the eid page.
2. **Candlelight ticket_url blank on all 6 rows** (Jan 8 ×2, Jan 28 ×2, Feb 28 ×2). The list page itself shows feverup.com links, e.g. Jan 8 Dua Lipa https://feverup.com/m/853369?REFID=270108site and Feb 28 Bad Bunny https://feverup.com/m/323767?REFID=260802site&REFID=270228site. The collector looks like it keeps only Ticketmaster links.
3. **event_url is inconsistent (minor):** first-page rows are absolute (https://sonyhall.com/shows/?eid=…), load-more rows are relative (`/shows/?eid=…`). Should be made absolute.
4. Titles: the collector uses the list h2. That's fine, but the subtitle and presenter lines are dropped. Not counted as an error. Example: the eid page title "Elton Vs. Billy: A Live Band Tribute to Elton John and Billy Joel".

## Non-music rows the collector included
- 2027-01-14 Candace Bushnell (Sex & The City one-woman show)
- 2027-02-08 The Glam Awards (award ceremony with DJ / drag performers)

Borderline but counted as music: R&B Sundays with Kool DJ Red Alert (Feb 7), I Love R&B Party (Feb 27). Both are DJ/party nights.

## Gaps (not errors — collector doesn't read prices/ages yet)
Prices and ages are on eid pages only, never on the list page. Price_min / age from those pages:
Elton 29.5 / All Ages · Harlem Gospel 28 / All Ages · Candace 37 / All Ages · Kinda Kinks 25 / All Ages · Jane Eugene 45 / All Ages · Covers for Lovers 65 / All Ages · Sergio Mendes 39.5 / All Ages · New York Voices 39.5 / All Ages · Glam Awards 35 / 18+ · I Love R&B 10 / 21+.
Fever events (Candlelight, Jazz Room) list no price or age. The Bob Marley eid page didn't render via fetch.

## Caveats
Some eid fetches were served from a cache dated Nov–Dec 2026. I took status from the live list page, which had no sold-out or cancelled labels. Ticketmaster pages were not opened.
