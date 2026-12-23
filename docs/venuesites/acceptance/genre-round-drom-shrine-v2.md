# Acceptance re-check v2 — Drom & Shrine

Re-checked on 2026-12-23 against the v1 lists and samples. These pages were re-opened:
- the Fanoos DICE page
- the Shrine default grid (unchanged since v1)

Samples updated:
- `v_e29c290a6778/sample.yaml`
- `v_c849c26e50fa/sample.yaml`, which now uses the night convention

## Drom (v_e29c290a6778, collector_output_v2.csv): ACCEPTED, pending one owner ruling (Fanoos start)

**Recall:** 25/25 = 100%, with 0 extras.

**Field check:** I re-checked the 12 page-checked rows. Each was compared on night, start, doors, performers (in page order), price_min, free, age and status.
- 11 of 12 match exactly.
- The v1 errors are fixed:
  - Slot labels such as "Performance" and "Show" no longer appear as performers.
  - The start time is now taken from the lineup or artist time.
  - LHR's performers are now just [Janis Siegel].
- Across all 25 rows, price_min, free and status match the list page. The 4 free events have price_min blank and free=True, which is the convention.

**Fanoos (Jan 18) is the one difference:**
- What the page shows: I re-opened the event page and expanded "Read more".
  - The header shows only "Mon, Jan 18, 2027"; there is no time next to the date.
  - "The practical bits" shows only "Doors open 5:30 PM", with no lineup.
  - The description has no time.
  - No 6:00 PM appears anywhere on the rendered page.
  - The same is true of the other checked events: their headers show only the date.
- Under the stated convention ("only Doors open → start = doors"), start should be 17:30.
- The collector has 18:00, taken from DICE's structured startDate. dromnyc.com also lists it at 6:00 PM, so 18:00 is probably the true start.
- **Waverly needs to decide** whether the DICE startDate overrides the doors-only convention.
  - If it does, Drom passes with no errors.
  - If it doesn't, this is the single remaining error.
- The sample marks this row `unsure: [start]`.

**Not collector misses:** dromnyc.com lists public shows that are not on DICE. These are unchanged from v1:
- Mert Firat (Jan 9)
- Brazil Music Club (Jan 14)
- Winter Jazzfest Marathon (Jan 15)
- GRIPIN (Jan 29 and Feb 5)
- Lovesong (Feb 19)
- Evrencan Gündüz (Feb 20)
- Blinding Lights (Feb 20)

## Shrine (v_c849c26e50fa, collector_output_v2.csv): ACCEPTED

**Convention:** rows are now filed by night. Night is the day cell a set is listed in, and sets from 00:00 to 05:59 keep that cell's date with start 00:00. The sample's `date` uses this convention.
- The Dec 31 cell's 12am DJ Alino falls on the night of Dec 31, outside the window, so it is not a miss.

**Page list (independent):** I read it from the rendered calendar in v1, using three views:
- the default grid (Dec 23 to Jan 23)
- Start Date Jan 20 (Jan 20 to Feb 20)
- Start Date Feb 18 (Feb 18 to Mar 20)

I re-opened the default grid in v2 and it is identical. That gives 79 sets on nights Jan 1 to Feb 28: 59 in January and 20 in February.

**Recall:** 79/79 = 100%, with 0 extras.

**Field check:** all 79 rows were compared on night, start, end, exact title and performer, and every one matches. Prices, tickets and ages are blank, which is correct. Specific cases checked by hand:
- **Plain-text entries:** Thomas Milovac, ASL Night, Base10, Keshav, Diplomat, The Dirts.
- **Separator variants:**
  - Secret Handshake (Jan 14 and Feb 18) uses a bare space.
  - Robin Hackett uses a bare space.
  - Keshav and The Dirts use " - ".
- **Odd times:**
  - LIC Groove "10-12am" → 22:00–00:00.
  - Side Step "8-10" → 20:00–22:00.
  - Mad Wednesday's 21:00–03:45.
  - Dj Birane on the night of Jan 2 → 00:00–03:45.
- **February:** all 20 sets are present, Feb 1 to Feb 27.

**Errors:** none.
